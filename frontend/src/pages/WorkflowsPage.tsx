import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Grid,
  Chip,
  Skeleton,
} from '@mui/material';
import { Add, PlayArrow } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import WorkflowBuilder from '../components/WorkflowBuilder';
import { workflowApi } from '../services/api';
import type { Workflow } from '../types';

export default function WorkflowsPage() {
  const navigate = useNavigate();
  const { data, isLoading } = useQuery({
    queryKey: ['workflows'],
    queryFn: () => workflowApi.list().then((r) => r.data),
  });

  const workflows = (data?.items || []) as Workflow[];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 4 }}>
        <Box>
          <Typography variant="h4" fontWeight={700}>Workflows</Typography>
          <Typography color="text.secondary">Build and manage AI automation workflows</Typography>
        </Box>
        <Button variant="contained" startIcon={<Add />} onClick={() => navigate('/workflows/builder')}>
          New Workflow
        </Button>
      </Box>

      {isLoading ? (
        <Grid container spacing={3}>
          {[1, 2, 3].map((i) => (
            <Grid item xs={12} md={4} key={i}><Skeleton variant="rounded" height={160} /></Grid>
          ))}
        </Grid>
      ) : workflows.length === 0 ? (
        <Card sx={{ textAlign: 'center', py: 8 }}>
          <Typography variant="h6" gutterBottom>No workflows yet</Typography>
          <Typography color="text.secondary" mb={3}>
            Create your first AI automation workflow with the visual builder
          </Typography>
          <Button variant="contained" startIcon={<Add />} onClick={() => navigate('/workflows/builder')}>
            Create Workflow
          </Button>
        </Card>
      ) : (
        <Grid container spacing={3}>
          {workflows.map((wf) => (
            <Grid item xs={12} md={4} key={wf.id}>
              <Card sx={{ cursor: 'pointer', '&:hover': { borderColor: 'primary.main' } }}
                onClick={() => navigate(`/workflows/builder/${wf.id}`)}>
                <CardContent>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
                    <Typography variant="h6" fontWeight={600}>{wf.name}</Typography>
                    <Chip label={wf.status} size="small" color={wf.status === 'active' ? 'success' : 'default'} />
                  </Box>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 2, minHeight: 40 }}>
                    {wf.description || 'No description'}
                  </Typography>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <Typography variant="caption" color="text.secondary">v{wf.version}</Typography>
                    <Button size="small" startIcon={<PlayArrow />} onClick={(e) => {
                      e.stopPropagation();
                      workflowApi.execute({ workflow_id: wf.id });
                    }}>
                      Run
                    </Button>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}
    </Box>
  );
}

export function WorkflowBuilderPage() {
  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Workflow Builder</Typography>
      <WorkflowBuilder />
    </Box>
  );
}
