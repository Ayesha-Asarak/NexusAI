"""Qdrant vector database client."""

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from core.config import get_settings

settings = get_settings()

qdrant_client: AsyncQdrantClient | None = None


async def get_qdrant() -> AsyncQdrantClient:
    global qdrant_client
    if qdrant_client is None:
        qdrant_client = AsyncQdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            api_key=settings.qdrant_api_key,
        )
    return qdrant_client


async def close_qdrant() -> None:
    global qdrant_client
    if qdrant_client:
        await qdrant_client.close()
        qdrant_client = None


async def ensure_collection(collection_name: str, vector_size: int | None = None) -> None:
    client = await get_qdrant()
    size = vector_size or settings.embedding_dimension

    collections = await client.get_collections()
    existing = {c.name for c in collections.collections}

    if collection_name not in existing:
        await client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=size, distance=Distance.COSINE),
        )


async def upsert_vectors(
    collection_name: str,
    points: list[PointStruct],
) -> None:
    client = await get_qdrant()
    await client.upsert(collection_name=collection_name, points=points)


async def search_vectors(
    collection_name: str,
    query_vector: list[float],
    limit: int = 10,
    filter_conditions: dict[str, str] | None = None,
) -> list[dict]:
    client = await get_qdrant()

    qdrant_filter = None
    if filter_conditions:
        qdrant_filter = Filter(
            must=[
                FieldCondition(key=k, match=MatchValue(value=v))
                for k, v in filter_conditions.items()
            ]
        )

    results = await client.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=limit,
        query_filter=qdrant_filter,
    )

    return [
        {
            "id": str(hit.id),
            "score": hit.score,
            "payload": hit.payload,
        }
        for hit in results
    ]
