import { Container, Typography, Paper, Box } from '@mui/material';

export default function TrucksPage() {
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Фуры
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Управление транспортными средствами
        </Typography>
      </Box>

      <Paper sx={{ p: 3 }}>
        <Typography variant="body1">
          Страница в разработке. Здесь будет список фур с возможностью создания и редактирования.
        </Typography>
      </Paper>
    </Container>
  );
}