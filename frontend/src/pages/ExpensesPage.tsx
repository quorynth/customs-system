import { Container, Typography, Paper, Box } from '@mui/material';

export default function ExpensesPage() {
  return (
    <Container maxWidth="lg">
      <Box sx={{ mb: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          Затраты
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Учёт расходов по декларациям
        </Typography>
      </Box>

      <Paper sx={{ p: 3 }}>
        <Typography variant="body1">
          Страница в разработке. Здесь будет учёт затрат.
        </Typography>
      </Paper>
    </Container>
  );
}