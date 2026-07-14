import { useState } from 'react';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Container,
  Typography,
  Grid,
  Card,
  CardContent,
  Stack,
  Chip,
} from '@mui/material';
import { motion } from 'framer-motion';
import {
  AutoAwesome,
  AccountTree,
  Storage,
  Security,
  Speed,
  Groups,
} from '@mui/icons-material';

const features = [
  {
    icon: <Groups />,
    title: 'Multi-Agent Orchestration',
    description: '14 specialized AI agents collaborate autonomously to solve complex business tasks.',
  },
  {
    icon: <Storage />,
    title: 'Enterprise RAG Engine',
    description: 'Hybrid search with semantic, keyword, and cross-encoder re-ranking across all document types.',
  },
  {
    icon: <AccountTree />,
    title: 'Visual Workflow Builder',
    description: 'Drag-and-drop automation with agents, conditions, loops, webhooks, and human approval.',
  },
  {
    icon: <AutoAwesome />,
    title: 'Multi-Provider LLM',
    description: 'OpenAI, Anthropic, Gemini, DeepSeek, Groq, Mistral — switch providers without code changes.',
  },
  {
    icon: <Security />,
    title: 'Enterprise Security',
    description: 'JWT, OAuth, RBAC, rate limiting, audit logs, and encryption at every layer.',
  },
  {
    icon: <Speed />,
    title: 'Full Observability',
    description: 'Token tracking, cost analytics, agent traces, Prometheus metrics, and Grafana dashboards.',
  },
];

export default function LandingPage() {
  const navigate = useNavigate();

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: '#0a0a0f', color: '#f1f5f9' }}>
      <Container maxWidth="lg">
        <Box sx={{ py: 3, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Stack direction="row" alignItems="center" spacing={1.5}>
            <Box
              sx={{
                width: 40,
                height: 40,
                borderRadius: 2,
                background: 'linear-gradient(135deg, #6366f1, #22d3ee)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 700,
                fontSize: 20,
              }}
            >
              N
            </Box>
            <Typography variant="h6" fontWeight={700}>NexusAI</Typography>
          </Stack>
          <Stack direction="row" spacing={2}>
            <Button color="inherit" component={RouterLink} to="/login">Sign In</Button>
            <Button
              variant="contained"
              onClick={() => navigate('/register')}
              sx={{ background: 'linear-gradient(135deg, #6366f1, #818cf8)' }}
            >
              Get Started
            </Button>
          </Stack>
        </Box>

        <Box sx={{ py: { xs: 8, md: 12 }, textAlign: 'center' }}>
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <Chip
              label="Enterprise AI Operating System"
              sx={{ mb: 3, bgcolor: 'rgba(99,102,241,0.15)', color: '#818cf8', border: '1px solid rgba(99,102,241,0.3)' }}
            />
            <Typography
              variant="h1"
              sx={{
                fontSize: { xs: '2.5rem', md: '4rem' },
                fontWeight: 800,
                lineHeight: 1.1,
                mb: 3,
                background: 'linear-gradient(135deg, #f1f5f9 0%, #94a3b8 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
              }}
            >
              Autonomous AI Agents
              <br />
              for Enterprise
            </Typography>
            <Typography variant="h5" color="#94a3b8" sx={{ maxWidth: 600, mx: 'auto', mb: 5, fontWeight: 400 }}>
              Build, deploy, and monitor multi-agent AI workflows. Not a chatbot — an AI operating system for your business.
            </Typography>
            <Stack direction="row" spacing={2} justifyContent="center">
              <Button
                variant="contained"
                size="large"
                onClick={() => navigate('/register')}
                sx={{ px: 4, py: 1.5, background: 'linear-gradient(135deg, #6366f1, #818cf8)', fontSize: '1.1rem' }}
              >
                Start Building Free
              </Button>
              <Button
                variant="outlined"
                size="large"
                onClick={() => navigate('/login')}
                sx={{ px: 4, py: 1.5, borderColor: 'rgba(255,255,255,0.2)', color: '#f1f5f9', fontSize: '1.1rem' }}
              >
                View Demo
              </Button>
            </Stack>
          </motion.div>
        </Box>

        <Grid container spacing={3} sx={{ pb: 10 }}>
          {features.map((feature, i) => (
            <Grid item xs={12} md={4} key={feature.title}>
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
              >
                <Card sx={{ bgcolor: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.08)', height: '100%' }}>
                  <CardContent sx={{ p: 3 }}>
                    <Box sx={{ color: '#6366f1', mb: 2 }}>{feature.icon}</Box>
                    <Typography variant="h6" fontWeight={600} gutterBottom>{feature.title}</Typography>
                    <Typography color="#94a3b8">{feature.description}</Typography>
                  </CardContent>
                </Card>
              </motion.div>
            </Grid>
          ))}
        </Grid>
      </Container>
    </Box>
  );
}
