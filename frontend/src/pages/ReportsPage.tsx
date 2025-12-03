import { Container, Typography, Paper, Box } from '@mui/material';

export default function ReportsPage() {
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Отчёты
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Генерация отчётов в Excel и PDF
        </Typography>
      </Box>

      <Paper sx={{ p: 3 }}>
        <Typography variant="body1">
          Страница в разработке. Здесь будет генерация отчётов.
        </Typography>
      </Paper>
    </Container>
  );
}