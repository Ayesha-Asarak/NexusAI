import { Box, Typography, Card, CardContent, Switch, FormControlLabel, Divider, Stack } from '@mui/material';
import { useThemeStore } from '../store';

export default function SettingsPage() {
  const { mode, toggleMode } = useThemeStore();

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>Settings</Typography>
      <Typography color="text.secondary" mb={4}>Configure your platform preferences</Typography>

      <Card sx={{ maxWidth: 600 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>Appearance</Typography>
          <FormControlLabel
            control={<Switch checked={mode === 'dark'} onChange={toggleMode} />}
            label="Dark Mode"
          />

          <Divider sx={{ my: 3 }} />

          <Typography variant="h6" gutterBottom>LLM Configuration</Typography>
          <Stack spacing={1}>
            <Typography variant="body2" color="text.secondary">Default Provider: OpenAI</Typography>
            <Typography variant="body2" color="text.secondary">Default Model: gpt-4o</Typography>
            <Typography variant="body2" color="text.secondary">Embedding Model: text-embedding-3-small</Typography>
          </Stack>

          <Divider sx={{ my: 3 }} />

          <Typography variant="h6" gutterBottom>Notifications</Typography>
          <FormControlLabel control={<Switch defaultChecked />} label="Execution completion alerts" />
          <FormControlLabel control={<Switch defaultChecked />} label="Error notifications" />
        </CardContent>
      </Card>
    </Box>
  );
}
