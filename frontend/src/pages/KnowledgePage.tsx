import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Grid,
  TextField,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItemButton,
  ListItemText,
  Chip,
  IconButton,
  Stack,
  Skeleton,
} from '@mui/material';
import { Add, Upload, Search, Description } from '@mui/icons-material';
import { knowledgeApi } from '../services/api';
import type { KnowledgeBase, Document, RAGQueryResponse } from '../types';
import ReactMarkdown from 'react-markdown';

export default function KnowledgePage() {
  const [createOpen, setCreateOpen] = useState(false);
  const [selectedKb, setSelectedKb] = useState<KnowledgeBase | null>(null);
  const [query, setQuery] = useState('');
  const [queryResult, setQueryResult] = useState<RAGQueryResponse | null>(null);
  const [newKb, setNewKb] = useState({ name: '', description: '' });
  const queryClient = useQueryClient();

  const { data: bases, isLoading } = useQuery({
    queryKey: ['knowledge-bases'],
    queryFn: () => knowledgeApi.listBases().then((r) => r.data),
  });

  const { data: documents } = useQuery({
    queryKey: ['documents', selectedKb?.id],
    queryFn: () => selectedKb ? knowledgeApi.listDocuments(selectedKb.id).then((r) => r.data) : null,
    enabled: !!selectedKb,
  });

  const createMutation = useMutation({
    mutationFn: (data: unknown) => knowledgeApi.createBase(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledge-bases'] });
      setCreateOpen(false);
    },
  });

  const uploadMutation = useMutation({
    mutationFn: ({ kbId, file }: { kbId: string; file: File }) =>
      knowledgeApi.uploadDocument(kbId, file),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['documents'] }),
  });

  const handleQuery = async () => {
    if (!selectedKb || !query) return;
    const { data } = await knowledgeApi.query({
      query,
      knowledge_base_id: selectedKb.id,
    });
    setQueryResult(data);
  };

  const kbList = (bases?.items || []) as KnowledgeBase[];
  const docList = (documents?.items || []) as Document[];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 4 }}>
        <Box>
          <Typography variant="h4" fontWeight={700}>Knowledge Base</Typography>
          <Typography color="text.secondary">Upload documents and query with RAG</Typography>
        </Box>
        <Button variant="contained" startIcon={<Add />} onClick={() => setCreateOpen(true)}>
          New Knowledge Base
        </Button>
      </Box>

      <Grid container spacing={3}>
        <Grid item xs={12} md={4}>
          <Typography variant="h6" gutterBottom>Collections</Typography>
          {isLoading ? (
            <Skeleton variant="rounded" height={200} />
          ) : (
            <List>
              {kbList.map((kb) => (
                <ListItemButton
                  key={kb.id}
                  selected={selectedKb?.id === kb.id}
                  onClick={() => setSelectedKb(kb)}
                  sx={{ borderRadius: 2, mb: 1, bgcolor: 'background.paper' }}
                >
                  <ListItemText
                    primary={kb.name}
                    secondary={`${kb.document_count} docs · ${kb.chunk_count} chunks`}
                  />
                </ListItemButton>
              ))}
            </List>
          )}
        </Grid>

        <Grid item xs={12} md={8}>
          {selectedKb ? (
            <>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
                <Typography variant="h6">{selectedKb.name}</Typography>
                <Button component="label" startIcon={<Upload />} size="small">
                  Upload
                  <input
                    type="file"
                    hidden
                    accept=".pdf,.docx,.csv,.xlsx,.pptx,.txt,.md,.png,.jpg"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) uploadMutation.mutate({ kbId: selectedKb.id, file });
                    }}
                  />
                </Button>
              </Box>

              <Grid container spacing={2} sx={{ mb: 3 }}>
                {docList.map((doc) => (
                  <Grid item xs={12} sm={6} key={doc.id}>
                    <Card variant="outlined">
                      <CardContent sx={{ display: 'flex', alignItems: 'center', gap: 2, py: 1.5 }}>
                        <Description color="primary" />
                        <Box sx={{ flex: 1, minWidth: 0 }}>
                          <Typography variant="body2" noWrap>{doc.original_filename}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {(doc.file_size / 1024).toFixed(1)} KB · {doc.chunk_count} chunks
                          </Typography>
                        </Box>
                        <Chip label={doc.status} size="small" color={doc.status === 'indexed' ? 'success' : 'default'} />
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>

              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>Query Knowledge Base</Typography>
                  <Stack direction="row" spacing={2} mb={2}>
                    <TextField
                      fullWidth
                      placeholder="Ask a question..."
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
                    />
                    <Button variant="contained" startIcon={<Search />} onClick={handleQuery}>
                      Search
                    </Button>
                  </Stack>
                  {queryResult && (
                    <Box>
                      <Typography variant="subtitle2" gutterBottom>Answer</Typography>
                      <Box sx={{ mb: 2 }}><ReactMarkdown>{queryResult.answer}</ReactMarkdown></Box>
                      {queryResult.sources.length > 0 && (
                        <>
                          <Typography variant="subtitle2" gutterBottom>Sources</Typography>
                          {queryResult.sources.map((s, i) => (
                            <Chip key={i} label={`${s.filename} (${(s.score * 100).toFixed(0)}%)`} size="small" sx={{ mr: 1, mb: 1 }} />
                          ))}
                        </>
                      )}
                    </Box>
                  )}
                </CardContent>
              </Card>
            </>
          ) : (
            <Card sx={{ textAlign: 'center', py: 8 }}>
              <Typography color="text.secondary">Select a knowledge base to view documents</Typography>
            </Card>
          )}
        </Grid>
      </Grid>

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Knowledge Base</DialogTitle>
        <DialogContent>
          <Stack spacing={2} mt={1}>
            <TextField
              label="Name"
              fullWidth
              value={newKb.name}
              onChange={(e) => setNewKb({ ...newKb, name: e.target.value })}
            />
            <TextField
              label="Description"
              fullWidth
              multiline
              rows={3}
              value={newKb.description}
              onChange={(e) => setNewKb({ ...newKb, description: e.target.value })}
            />
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => createMutation.mutate(newKb)}>Create</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
