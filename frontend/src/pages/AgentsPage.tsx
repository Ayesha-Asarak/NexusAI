import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Grid,
  TextField,
  Button,
  Chip,
  Stack,
  Paper,
  CircularProgress,
  Tabs,
  Tab,
} from '@mui/material';
import { PlayArrow, SmartToy } from '@mui/icons-material';
import ReactMarkdown from 'react-markdown';
import { agentApi } from '../services/api';
import type { AgentConfig, AgentTaskResponse } from '../types';

const AGENT_COLORS: Record<string, string> = {
  planner: '#6366f1',
  supervisor: '#8b5cf6',
  research: '#22d3ee',
  rag: '#10b981',
  sql: '#f59e0b',
  data_analyst: '#ec4899',
  python: '#14b8a6',
  web_search: '#3b82f6',
  email: '#ef4444',
  report: '#a855f7',
  documentation: '#64748b',
  qa: '#10b981',
  security: '#ef4444',
  code_reviewer: '#f97316',
};

export default function AgentsPage() {
  const [task, setTask] = useState('');
  const [result, setResult] = useState<AgentTaskResponse | null>(null);
  const [tab, setTab] = useState(0);

  const { data: configs } = useQuery({
    queryKey: ['agent-configs'],
    queryFn: () => agentApi.listConfigs().then((r) => r.data),
  });

  const executeMutation = useMutation({
    mutationFn: (taskText: string) => agentApi.execute({ task: taskText }),
    onSuccess: (response) => setResult(response.data),
  });

  const agentList = (configs?.items || []) as AgentConfig[];

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Agents</Typography>
      <Typography color="text.secondary" mb={4}>
        Execute multi-agent tasks with autonomous collaboration
      </Typography>

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Execute Task" />
        <Tab label="Agent Configurations" />
      </Tabs>

      {tab === 0 && (
        <Grid container spacing={3}>
          <Grid item xs={12} md={5}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>Multi-Agent Task</Typography>
                <TextField
                  fullWidth
                  multiline
                  rows={6}
                  placeholder="Describe your task... e.g., 'Research market trends for AI platforms, analyze the data, and generate a report'"
                  value={task}
                  onChange={(e) => setTask(e.target.value)}
                  sx={{ mb: 2 }}
                />
                <Button
                  variant="contained"
                  fullWidth
                  startIcon={executeMutation.isPending ? <CircularProgress size={20} /> : <PlayArrow />}
                  onClick={() => executeMutation.mutate(task)}
                  disabled={!task || executeMutation.isPending}
                >
                  {executeMutation.isPending ? 'Agents Working...' : 'Execute with Multi-Agent System'}
                </Button>
              </CardContent>
            </Card>

            <Box sx={{ mt: 3 }}>
              <Typography variant="subtitle2" color="text.secondary" gutterBottom>
                Available Agents
              </Typography>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                {Object.entries(AGENT_COLORS).map(([type, color]) => (
                  <Chip
                    key={type}
                    label={type.replace('_', ' ')}
                    size="small"
                    sx={{ bgcolor: `${color}20`, color, borderColor: color }}
                    variant="outlined"
                  />
                ))}
              </Box>
            </Box>
          </Grid>

          <Grid item xs={12} md={7}>
            {result ? (
              <Stack spacing={2}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>Result</Typography>
                    <Paper variant="outlined" sx={{ p: 2, maxHeight: 400, overflow: 'auto' }}>
                      <ReactMarkdown>{result.result}</ReactMarkdown>
                    </Paper>
                  </CardContent>
                </Card>

                <Card>
                  <CardContent>
                    <Typography variant="subtitle2" gutterBottom>
                      Agents Used ({result.agents_used.length})
                    </Typography>
                    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                      {result.agents_used.map((agent) => (
                        <Chip
                          key={agent}
                          label={agent}
                          size="small"
                          sx={{
                            bgcolor: `${AGENT_COLORS[agent] || '#6366f1'}20`,
                            color: AGENT_COLORS[agent] || '#6366f1',
                          }}
                        />
                      ))}
                    </Box>
                    <Typography variant="caption" color="text.secondary" sx={{ mt: 2, display: 'block' }}>
                      Tokens: {result.tokens_used.toLocaleString()}
                    </Typography>
                  </CardContent>
                </Card>

                {result.trace.length > 0 && (
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2" gutterBottom>Execution Trace</Typography>
                      {result.trace.map((step, i) => (
                        <Paper key={i} variant="outlined" sx={{ p: 1.5, mb: 1 }}>
                          <Typography variant="body2" fontWeight={500}>
                            {(step as Record<string, string>).agent || 'unknown'}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            Status: {(step as Record<string, string>).status || 'completed'}
                            {(step as Record<string, number>).duration_ms &&
                              ` · ${(step as Record<string, number>).duration_ms}ms`}
                          </Typography>
                        </Paper>
                      ))}
                    </CardContent>
                  </Card>
                )}
              </Stack>
            ) : (
              <Card sx={{ textAlign: 'center', py: 8 }}>
                <SmartToy sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
                <Typography color="text.secondary">
                  Enter a task to see multi-agent collaboration in action
                </Typography>
              </Card>
            )}
          </Grid>
        </Grid>
      )}

      {tab === 1 && (
        <Grid container spacing={3}>
          {agentList.map((config) => (
            <Grid item xs={12} md={4} key={config.id}>
              <Card>
                <CardContent>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                    <SmartToy sx={{ color: AGENT_COLORS[config.agent_type] || '#6366f1' }} />
                    <Typography variant="h6" fontWeight={600}>{config.name}</Typography>
                  </Box>
                  <Chip label={config.agent_type} size="small" sx={{ mb: 1 }} />
                  <Typography variant="body2" color="text.secondary">
                    {config.description || 'No description'}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                    {config.llm_provider} / {config.llm_model}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </Box>
  );
}
