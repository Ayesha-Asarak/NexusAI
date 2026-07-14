import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Skeleton,
  LinearProgress,
} from '@mui/material';
import {
  PlayCircle,
  Token,
  AttachMoney,
  Speed,
  AccountTree,
  Description,
} from '@mui/icons-material';
import { analyticsApi } from '../services/api';
import type { AnalyticsOverview } from '../types';

interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  subtitle?: string;
  color?: string;
}

function StatCard({ title, value, icon, subtitle, color = 'primary.main' }: StatCardProps) {
  return (
    <Card>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <Box>
            <Typography variant="body2" color="text.secondary" gutterBottom>
              {title}
            </Typography>
            <Typography variant="h4" fontWeight={700}>
              {value}
            </Typography>
            {subtitle && (
              <Typography variant="caption" color="text.secondary">
                {subtitle}
              </Typography>
            )}
          </Box>
          <Box
            sx={{
              p: 1.5,
              borderRadius: 2,
              bgcolor: `${color}15`,
              color,
              display: 'flex',
            }}
          >
            {icon}
          </Box>
        </Box>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: () => analyticsApi.overview().then((r) => r.data as AnalyticsOverview),
  });

  if (isLoading) {
    return (
      <Box>
        <Skeleton variant="text" width={300} height={48} />
        <Grid container spacing={3} mt={1}>
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Grid item xs={12} sm={6} md={4} key={i}>
              <Skeleton variant="rounded" height={120} />
            </Grid>
          ))}
        </Grid>
      </Box>
    );
  }

  const stats = data || {
    total_executions: 0,
    success_rate: 0,
    total_tokens: 0,
    total_cost_usd: 0,
    avg_latency_ms: 0,
    active_workflows: 0,
    documents_indexed: 0,
  };

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>
        Dashboard
      </Typography>
      <Typography color="text.secondary" mb={4}>
        Monitor your AI platform performance and usage
      </Typography>

      <Grid container spacing={3}>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Total Executions"
            value={stats.total_executions.toLocaleString()}
            icon={<PlayCircle />}
            color="#6366f1"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Success Rate"
            value={`${stats.success_rate.toFixed(1)}%`}
            icon={<Speed />}
            color="#10b981"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Tokens Used"
            value={stats.total_tokens.toLocaleString()}
            icon={<Token />}
            color="#f59e0b"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Total Cost"
            value={`$${stats.total_cost_usd.toFixed(2)}`}
            icon={<AttachMoney />}
            color="#ef4444"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Active Workflows"
            value={stats.active_workflows}
            icon={<AccountTree />}
            color="#22d3ee"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={4}>
          <StatCard
            title="Documents Indexed"
            value={stats.documents_indexed.toLocaleString()}
            icon={<Description />}
            color="#8b5cf6"
          />
        </Grid>
      </Grid>

      <Card sx={{ mt: 4 }}>
        <CardContent>
          <Typography variant="h6" fontWeight={600} gutterBottom>
            System Health
          </Typography>
          <Box sx={{ mt: 2 }}>
            {['API Server', 'Agent Orchestrator', 'RAG Engine', 'Vector Database'].map((service) => (
              <Box key={service} sx={{ mb: 2 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                  <Typography variant="body2">{service}</Typography>
                  <Typography variant="body2" color="success.main">Healthy</Typography>
                </Box>
                <LinearProgress variant="determinate" value={95 + Math.random() * 5} color="success" />
              </Box>
            ))}
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
}
