import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { useEffect } from 'react';
import { createAppTheme } from './theme';
import { useThemeStore, useAuthStore } from './store';
import { authApi } from './services/api';
import DashboardLayout, { ProtectedRoute } from './layouts/DashboardLayout';
import LandingPage from './pages/LandingPage';
import LoginPage, { RegisterPage } from './pages/AuthPages';
import DashboardPage from './pages/DashboardPage';
import WorkflowsPage, { WorkflowBuilderPage } from './pages/WorkflowsPage';
import KnowledgePage from './pages/KnowledgePage';
import AgentsPage from './pages/AgentsPage';
import ExecutionsPage from './pages/ExecutionsPage';
import AnalyticsPage from './pages/AnalyticsPage';
import MarketplacePage from './pages/MarketplacePage';
import SettingsPage from './pages/SettingsPage';
import AdminPage from './pages/AdminPage';

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30000 } },
});

function AppRoutes() {
  const { mode } = useThemeStore();
  const { setUser, isAuthenticated } = useAuthStore();
  const theme = createAppTheme(mode);

  useEffect(() => {
    if (isAuthenticated) {
      authApi.me()
        .then((r) => setUser(r.data))
        .catch(() => setUser(null));
    }
  }, [isAuthenticated, setUser]);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/workflows" element={<WorkflowsPage />} />
          <Route path="/workflows/builder" element={<WorkflowBuilderPage />} />
          <Route path="/workflows/builder/:id" element={<WorkflowBuilderPage />} />
          <Route path="/knowledge" element={<KnowledgePage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/executions" element={<ExecutionsPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/marketplace" element={<MarketplacePage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ThemeProvider>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
