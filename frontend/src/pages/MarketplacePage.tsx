import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Typography,
  Card,
  Grid,
  Button,
  Chip,
} from '@mui/material';
import { Download, SmartToy } from '@mui/icons-material';
import { agentApi } from '../services/api';
import type { AgentConfig } from '../types';

export default function MarketplacePage() {
  const { data } = useQuery({
    queryKey: ['marketplace'],
    queryFn: () => agentApi.marketplace().then((r) => r.data),
  });

  const agents = (data?.items || []) as AgentConfig[];

  const defaultAgents = [
    { name: 'Invoice Processor', type: 'rag', desc: 'Extract and validate invoice data from PDFs' },
    { name: 'SQL Analyst', type: 'sql', desc: 'Natural language to SQL with result explanation' },
    { name: 'Report Generator', type: 'report', desc: 'Generate executive reports from data' },
    { name: 'Code Reviewer', type: 'code_reviewer', desc: 'Automated code quality and security review' },
    { name: 'Research Assistant', type: 'research', desc: 'Deep research with source citations' },
    { name: 'Email Composer', type: 'email', desc: 'Professional email drafting and sending' },
  ];

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Agent Marketplace</Typography>
      <Typography color="text.secondary" mb={4}>
        Pre-built agent templates for common business tasks
      </Typography>

      <Grid container spacing={3}>
        {defaultAgents.map((agent) => (
          <Grid item xs={12} sm={6} md={4} key={agent.name}>
            <Card sx={{ height: '100%' }}>
              <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1 }}>
                <SmartToy color="primary" />
                <Typography variant="h6" fontWeight={600}>{agent.name}</Typography>
              </Box>
              <Box sx={{ px: 2, pb: 1 }}>
                <Chip label={agent.type} size="small" sx={{ mb: 1 }} />
                <Typography variant="body2" color="text.secondary">{agent.desc}</Typography>
              </Box>
              <Box sx={{ p: 2 }}>
                <Button startIcon={<Download />} size="small" variant="outlined" fullWidth>
                  Install Agent
                </Button>
              </Box>
            </Card>
          </Grid>
        ))}

        {agents.map((agent) => (
          <Grid item xs={12} sm={6} md={4} key={agent.id}>
            <Card>
              <Box sx={{ p: 2 }}>
                <Typography variant="h6">{agent.name}</Typography>
                <Chip label={agent.agent_type} size="small" sx={{ my: 1 }} />
                <Typography variant="body2" color="text.secondary">{agent.description}</Typography>
              </Box>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  );
}
