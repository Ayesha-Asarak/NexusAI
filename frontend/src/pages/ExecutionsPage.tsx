import { useQuery } from '@tanstack/react-query';
import {
  Box,
  Typography,
  Card,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Skeleton,
} from '@mui/material';
import { workflowApi } from '../services/api';
import type { Execution } from '../types';

const statusColors: Record<string, 'success' | 'error' | 'warning' | 'info' | 'default'> = {
  completed: 'success',
  failed: 'error',
  running: 'info',
  pending: 'warning',
  waiting_approval: 'warning',
  cancelled: 'default',
};

export default function ExecutionsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['executions'],
    queryFn: () => workflowApi.executions().then((r) => r.data),
  });

  const executions = (data?.items || []) as Execution[];

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Executions</Typography>
      <Typography color="text.secondary" mb={4}>Monitor workflow and agent execution history</Typography>

      <Card>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>ID</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Started</TableCell>
                <TableCell>Duration</TableCell>
                <TableCell>Tokens</TableCell>
                <TableCell>Cost</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {isLoading ? (
                [1, 2, 3].map((i) => (
                  <TableRow key={i}>
                    {[1, 2, 3, 4, 5, 6].map((j) => (
                      <TableCell key={j}><Skeleton /></TableCell>
                    ))}
                  </TableRow>
                ))
              ) : executions.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} align="center" sx={{ py: 4 }}>
                    <Typography color="text.secondary">No executions yet</Typography>
                  </TableCell>
                </TableRow>
              ) : (
                executions.map((exec) => (
                  <TableRow key={exec.id} hover>
                    <TableCell>{exec.id.slice(0, 8)}...</TableCell>
                    <TableCell>
                      <Chip label={exec.status} size="small" color={statusColors[exec.status] || 'default'} />
                    </TableCell>
                    <TableCell>{exec.started_at ? new Date(exec.started_at).toLocaleString() : '-'}</TableCell>
                    <TableCell>{exec.duration_ms ? `${exec.duration_ms}ms` : '-'}</TableCell>
                    <TableCell>{exec.tokens_used.toLocaleString()}</TableCell>
                    <TableCell>{exec.cost_usd ? `$${exec.cost_usd.toFixed(4)}` : '-'}</TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>
    </Box>
  );
}
