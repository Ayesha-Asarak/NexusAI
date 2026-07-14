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
  Tabs,
  Tab,
} from '@mui/material';
import { useState } from 'react';
import { adminApi } from '../services/api';
import type { User } from '../types';

export default function AdminPage() {
  const [tab, setTab] = useState(0);

  const { data: users } = useQuery({
    queryKey: ['admin-users'],
    queryFn: () => adminApi.users().then((r) => r.data),
    enabled: tab === 0,
  });

  const { data: logs } = useQuery({
    queryKey: ['admin-logs'],
    queryFn: () => adminApi.auditLogs().then((r) => r.data),
    enabled: tab === 1,
  });

  const userList = (users?.items || []) as User[];

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Admin Panel</Typography>
      <Typography color="text.secondary" mb={4}>Manage users, organizations, and system settings</Typography>

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 3 }}>
        <Tab label="Users" />
        <Tab label="Audit Logs" />
        <Tab label="Billing" />
        <Tab label="Monitoring" />
      </Tabs>

      {tab === 0 && (
        <Card>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Name</TableCell>
                  <TableCell>Email</TableCell>
                  <TableCell>Role</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Created</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {userList.map((user) => (
                  <TableRow key={user.id}>
                    <TableCell>{user.full_name}</TableCell>
                    <TableCell>{user.email}</TableCell>
                    <TableCell>{user.role}</TableCell>
                    <TableCell>{user.is_active ? 'Active' : 'Inactive'}</TableCell>
                    <TableCell>{new Date(user.created_at).toLocaleDateString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Card>
      )}

      {tab === 1 && (
        <Card>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Action</TableCell>
                  <TableCell>Resource</TableCell>
                  <TableCell>Resource ID</TableCell>
                  <TableCell>Timestamp</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {(logs?.items || []).map((log: Record<string, string>) => (
                  <TableRow key={log.id}>
                    <TableCell>{log.action}</TableCell>
                    <TableCell>{log.resource_type}</TableCell>
                    <TableCell>{log.resource_id || '-'}</TableCell>
                    <TableCell>{new Date(log.created_at).toLocaleString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Card>
      )}

      {tab === 2 && (
        <Card sx={{ p: 4, textAlign: 'center' }}>
          <Typography color="text.secondary">Billing management coming soon</Typography>
        </Card>
      )}

      {tab === 3 && (
        <Card sx={{ p: 4, textAlign: 'center' }}>
          <Typography color="text.secondary">
            System monitoring available at Grafana (localhost:3000) and Prometheus (localhost:9090)
          </Typography>
        </Card>
      )}
    </Box>
  );
}
