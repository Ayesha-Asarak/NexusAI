import { useQuery } from '@tanstack/react-query';
import { Box, Typography, Card, CardContent, Grid, Skeleton } from '@mui/material';
import { analyticsApi } from '../services/api';
import type { AnalyticsOverview } from '../types';

export default function AnalyticsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['analytics-overview'],
    queryFn: () => analyticsApi.overview().then((r) => r.data as AnalyticsOverview),
  });

  const { data: daily } = useQuery({
    queryKey: ['analytics-daily'],
    queryFn: () => analyticsApi.daily(30).then((r) => r.data),
  });

  if (isLoading) return <Skeleton variant="rounded" height={400} />;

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
      <Typography variant="h4" fontWeight={700} gutterBottom>Analytics</Typography>
      <Typography color="text.secondary" mb={4}>AI usage, cost analysis, and performance metrics</Typography>

      <Grid container spacing={3} mb={4}>
        {[
          { label: 'Total Executions', value: stats.total_executions },
          { label: 'Success Rate', value: `${stats.success_rate.toFixed(1)}%` },
          { label: 'Total Tokens', value: stats.total_tokens.toLocaleString() },
          { label: 'Total Cost', value: `$${stats.total_cost_usd.toFixed(2)}` },
          { label: 'Avg Latency', value: `${stats.avg_latency_ms.toFixed(0)}ms` },
          { label: 'Documents', value: stats.documents_indexed },
        ].map((item) => (
          <Grid item xs={12} sm={6} md={4} key={item.label}>
            <Card>
              <CardContent>
                <Typography variant="body2" color="text.secondary">{item.label}</Typography>
                <Typography variant="h4" fontWeight={700}>{item.value}</Typography>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Card>
        <CardContent>
          <Typography variant="h6" gutterBottom>Daily Metrics (30 days)</Typography>
          {daily && daily.length > 0 ? (
            <Box sx={{ overflowX: 'auto' }}>
              <Grid container spacing={1}>
                {daily.map((d: { date: string; executions: number; tokens: number; cost: number }) => (
                  <Grid item xs={12} sm={6} md={3} key={d.date}>
                    <Card variant="outlined">
                      <CardContent sx={{ py: 1.5 }}>
                        <Typography variant="caption" color="text.secondary">{d.date}</Typography>
                        <Typography variant="body2">{d.executions} executions</Typography>
                        <Typography variant="caption">{d.tokens.toLocaleString()} tokens · ${d.cost.toFixed(2)}</Typography>
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </Box>
          ) : (
            <Typography color="text.secondary">No daily metrics available yet</Typography>
          )}
        </CardContent>
      </Card>
    </Box>
  );
}
