import { Container, Typography, Paper, Box } from '@mui/material';

export default function DeclarationsPage() {
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Декларации
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Управление таможенными декларациями
        </Typography>
      </Box>

      <Paper sx={{ p: 3 }}>
        <Typography variant="body1">
          Страница в разработке. Здесь будет список деклараций.
        </Typography>
      </Paper>
    </Container>
  );
}