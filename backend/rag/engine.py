"""Hybrid RAG search with semantic, keyword, and cross-encoder re-ranking."""

import uuid
from dataclasses import dataclass

from qdrant_client.http.models import PointStruct
from rank_bm25 import BM25Okapi
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.logging import get_logger
from database.qdrant import ensure_collection, search_vectors, upsert_vectors
from models.knowledge import Document, DocumentChunk, DocumentStatus, KnowledgeBase
from rag.extractor import DocumentExtractor, TextChunker
from services.llm_service import LLMMessage, LLMService

logger = get_logger(__name__)


@dataclass
class SearchResult:
    content: str
    score: float
    document_id: str
    chunk_index: int
    metadata: dict
    source: str


class RAGEngine:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()
        self.llm = LLMService()
        self.extractor = DocumentExtractor()
        self.chunker = TextChunker(
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )

    async def ingest_document(self, document: Document, kb: KnowledgeBase) -> int:
        document.status = DocumentStatus.PROCESSING
        await self.db.flush()

        try:
            text = await self.extractor.extract(document.file_path, document.file_type)
            metadata = {
                "document_id": str(document.id),
                "filename": document.original_filename,
                "file_type": document.file_type,
                **(document.metadata_ or {}),
            }
            chunks = self.chunker.chunk(text, metadata)

            if not chunks:
                document.status = DocumentStatus.FAILED
                document.error_message = "No content extracted"
                return 0

            await ensure_collection(kb.collection_name)

            texts = [c["content"] for c in chunks]
            embeddings = await self.llm.embed(texts)

            points: list[PointStruct] = []
            db_chunks: list[DocumentChunk] = []

            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
                vector_id = str(uuid.uuid4())
                chunk_obj = DocumentChunk(
                    document_id=document.id,
                    content=chunk["content"],
                    chunk_index=chunk["chunk_index"],
                    token_count=len(chunk["content"].split()),
                    vector_id=vector_id,
                    metadata_=chunk["metadata"],
                )
                db_chunks.append(chunk_obj)

                points.append(
                    PointStruct(
                        id=vector_id,
                        vector=embedding,
                        payload={
                            "content": chunk["content"],
                            "document_id": str(document.id),
                            "chunk_index": chunk["chunk_index"],
                            "filename": document.original_filename,
                            **chunk["metadata"],
                        },
                    )
                )

            self.db.add_all(db_chunks)
            await upsert_vectors(kb.collection_name, points)

            document.status = DocumentStatus.INDEXED
            document.chunk_count = len(chunks)
            kb.document_count += 1
            kb.chunk_count += len(chunks)

            logger.info(
                "document_indexed",
                document_id=str(document.id),
                chunks=len(chunks),
            )
            return len(chunks)

        except Exception as exc:
            document.status = DocumentStatus.FAILED
            document.error_message = str(exc)
            logger.error("document_indexing_failed", error=str(exc))
            raise

    async def hybrid_search(
        self,
        query: str,
        collection_name: str,
        top_k: int | None = None,
        use_reranking: bool = True,
        filter_conditions: dict[str, str] | None = None,
    ) -> list[SearchResult]:
        top_k = top_k or self.settings.search_top_k
        query_embedding = (await self.llm.embed([query]))[0]

        semantic_results = await search_vectors(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=top_k,
            filter_conditions=filter_conditions,
        )

        keyword_results = await self._keyword_search(query, collection_name, top_k)

        merged = self._merge_results(semantic_results, keyword_results)

        if use_reranking and merged:
            merged = await self._rerank(query, merged)

        return merged[: self.settings.rerank_top_k]

    async def _keyword_search(
        self, query: str, collection_name: str, top_k: int
    ) -> list[SearchResult]:
        result = await self.db.execute(
            select(DocumentChunk)
            .join(Document)
            .join(KnowledgeBase)
            .where(KnowledgeBase.collection_name == collection_name)
            .limit(500)
        )
        chunks = list(result.scalars().all())
        if not chunks:
            return []

        tokenized_corpus = [c.content.lower().split() for c in chunks]
        bm25 = BM25Okapi(tokenized_corpus)
        scores = bm25.get_scores(query.lower().split())

        ranked = sorted(
            zip(chunks, scores, strict=True),
            key=lambda x: x[1],
            reverse=True,
        )[:top_k]

        return [
            SearchResult(
                content=chunk.content,
                score=float(score),
                document_id=str(chunk.document_id),
                chunk_index=chunk.chunk_index,
                metadata=chunk.metadata_ or {},
                source="keyword",
            )
            for chunk, score in ranked
            if score > 0
        ]

    def _merge_results(
        self,
        semantic: list[dict],
        keyword: list[SearchResult],
    ) -> list[SearchResult]:
        seen: dict[str, SearchResult] = {}

        for item in semantic:
            content = item["payload"].get("content", "")
            key = content[:100]
            if key not in seen:
                seen[key] = SearchResult(
                    content=content,
                    score=item["score"] * 0.7,
                    document_id=item["payload"].get("document_id", ""),
                    chunk_index=item["payload"].get("chunk_index", 0),
                    metadata=item["payload"],
                    source="semantic",
                )

        for item in keyword:
            key = item.content[:100]
            if key in seen:
                seen[key].score += item.score * 0.3
                seen[key].source = "hybrid"
            else:
                item.score *= 0.3
                seen[key] = item

        return sorted(seen.values(), key=lambda x: x.score, reverse=True)

    async def _rerank(self, query: str, results: list[SearchResult]) -> list[SearchResult]:
        try:
            from sentence_transformers import CrossEncoder

            model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
            pairs = [(query, r.content) for r in results]
            scores = model.predict(pairs)

            for result, score in zip(results, scores, strict=True):
                result.score = float(score)

            return sorted(results, key=lambda x: x.score, reverse=True)
        except Exception as exc:
            logger.warning("reranking_failed", error=str(exc))
            return results

    async def query(
        self,
        query: str,
        knowledge_base_id: uuid.UUID,
        top_k: int = 5,
        use_reranking: bool = True,
    ) -> dict:
        kb = await self.db.get(KnowledgeBase, knowledge_base_id)
        if not kb:
            raise ValueError("Knowledge base not found")

        results = await self.hybrid_search(
            query=query,
            collection_name=kb.collection_name,
            top_k=top_k,
            use_reranking=use_reranking,
        )

        context = "\n\n---\n\n".join(
            f"[Source: {r.metadata.get('filename', 'unknown')}]\n{r.content}"
            for r in results
        )

        messages = [
            LLMMessage(
                role="system",
                content=(
                    "You are a knowledge assistant. Answer based on the provided context. "
                    "Cite sources when referencing information. If the context doesn't contain "
                    "the answer, say so clearly."
                ),
            ),
            LLMMessage(
                role="user",
                content=f"Context:\n{context}\n\nQuestion: {query}",
            ),
        ]

        response = await self.llm.complete(messages)

        sources = [
            {
                "filename": r.metadata.get("filename"),
                "document_id": r.document_id,
                "chunk_index": r.chunk_index,
                "score": r.score,
                "excerpt": r.content[:200],
            }
            for r in results
        ]

        return {
            "answer": response.content,
            "sources": sources,
            "tokens_used": response.total_tokens,
        }
