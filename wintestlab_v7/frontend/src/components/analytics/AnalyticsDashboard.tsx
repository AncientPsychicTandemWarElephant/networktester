import React, { useState, useEffect } from 'react';
import { Box, Grid, Paper, Typography, Card, CardContent, Chip } from '@mui/material';
import { TrendingUp, Warning, SmartToy, Assessment, Security } from '@mui/icons-material';
import { AnalyticsMetrics } from '../../types/analytics';
import { analyticsApi } from '../../services/analyticsApi';

const AnalyticsDashboard: React.FC = () => {
  const [metrics, setMetrics] = useState<AnalyticsMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadMetrics = async () => {
      try {
        const data = await analyticsApi.getMetrics();
        setMetrics(data);
      } catch (err) {
        console.error('Failed to load metrics:', err);
      } finally {
        setLoading(false);
      }
    };

    loadMetrics();
  }, []);

  const MetricCard: React.FC<{
    title: string;
    value: string | number;
    icon: React.ReactNode;
    color: string;
  }> = ({ title, value, icon, color }) => (
    <Card elevation={2}>
      <CardContent>
        <Box display="flex" alignItems="center" justifyContent="space-between">
          <Box>
            <Typography variant="body2" color="text.secondary" gutterBottom>
              {title}
            </Typography>
            <Typography variant="h4" component="div" style={{ color }}>
              {value}
            </Typography>
          </Box>
          <Box style={{ color }}>{icon}</Box>
        </Box>
      </CardContent>
    </Card>
  );

  if (loading) return <div>Loading...</div>;

  return (
    <Box sx={{ flexGrow: 1, p: 3 }}>
      <Typography variant="h4" component="h1" gutterBottom>
        ML Analytics Dashboard
      </Typography>
      
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={2.4}>
          <MetricCard
            title="Total Tests"
            value={metrics?.totalTests || 0}
            icon={<Assessment />}
            color="#1976d2"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <MetricCard
            title="Risk Score"
            value={`${metrics?.riskScore || 0}%`}
            icon={<Security />}
            color={(metrics?.riskScore || 0) > 70 ? '#d32f2f' : '#2e7d32'}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <MetricCard
            title="Active Anomalies"
            value={metrics?.anomaliesDetected || 0}
            icon={<Warning />}
            color={(metrics?.anomaliesDetected || 0) > 0 ? '#ed6c02' : '#2e7d32'}
          />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <MetricCard
            title="ML Models"
            value={metrics?.modelsActive || 0}
            icon={<SmartToy />}
            color="#0288d1"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={2.4}>
          <MetricCard
            title="Prediction Accuracy"
            value={`${metrics?.predictionAccuracy || 0}%`}
            icon={<TrendingUp />}
            color={(metrics?.predictionAccuracy || 0) > 90 ? '#2e7d32' : '#ed6c02'}
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} lg={6}>
          <Paper elevation={2} sx={{ p: 2, height: '400px' }}>
            <Typography variant="h6">Predictive Insights</Typography>
            <Box sx={{ mt: 2 }}>
              <Typography color="text.secondary">
                ML insights coming soon...
              </Typography>
            </Box>
          </Paper>
        </Grid>
        <Grid item xs={12} lg={6}>
          <Paper elevation={2} sx={{ p: 2, height: '400px' }}>
            <Typography variant="h6">Test Risk Matrix</Typography>
            <Box sx={{ mt: 2 }}>
              <Typography color="text.secondary">
                Risk analysis coming soon...
              </Typography>
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
};

export default AnalyticsDashboard;