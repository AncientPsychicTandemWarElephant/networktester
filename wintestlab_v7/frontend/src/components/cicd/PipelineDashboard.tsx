import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Grid,
  Typography,
  Button,
  IconButton,
  Tab,
  Tabs,
  Card,
  CardContent,
  CardActions,
  Chip,
  LinearProgress,
  Menu,
  MenuItem,
  Badge,
  Tooltip,
  Alert,
  Divider,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  ListItemSecondaryAction,
  Avatar,
  Stack,
  CircularProgress,
} from '@mui/material';
import {
  PlayArrow,
  Stop,
  Settings,
  Add,
  Refresh,
  Schedule,
  CheckCircle,
  Error,
  Warning,
  MoreVert,
  GitHub,
  Code,
  CloudQueue,
  Timeline,
  Assessment,
  Webhook,
} from '@mui/icons-material';
import { cicdApi, Platform, Pipeline, PipelineExecution, JobQueueItem } from '../../services/cicdApi';
import PipelineConfig from './PipelineConfig';
import JobQueue from './JobQueue';
import ExecutionHistory from './ExecutionHistory';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;
  return (
    <div hidden={value !== index} {...other}>
      {value === index && <Box sx={{ p: 3 }}>{children}</Box>}
    </div>
  );
}

const PipelineDashboard: React.FC = () => {
  const [tabIndex, setTabIndex] = useState(0);
  const [platforms, setPlatforms] = useState<Platform[]>([]);
  const [pipelines, setPipelines] = useState<Pipeline[]>([]);
  const [executions, setExecutions] = useState<PipelineExecution[]>([]);
  const [jobQueue, setJobQueue] = useState<JobQueueItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPipeline, setSelectedPipeline] = useState<Pipeline | null>(null);
  const [configOpen, setConfigOpen] = useState(false);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedPlatform, setSelectedPlatform] = useState<Platform | null>(null);

  useEffect(() => {
    loadDashboardData();
    const interval = setInterval(loadDashboardData, 5000); // Refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const loadDashboardData = async () => {
    try {
      const [platformsData, pipelinesData, executionsData, queueData] = await Promise.all([
        cicdApi.getPlatforms(),
        cicdApi.getPipelines(),
        cicdApi.getExecutions(),
        cicdApi.getJobQueue(),
      ]);
      
      setPlatforms(platformsData);
      setPipelines(pipelinesData);
      setExecutions(executionsData);
      setJobQueue(queueData);
      setLoading(false);
    } catch (error) {
      console.error('Failed to load CI/CD dashboard data:', error);
      setLoading(false);
    }
  };

  const handleTriggerPipeline = async (pipeline: Pipeline) => {
    try {
      await cicdApi.triggerPipeline(pipeline.id, {
        trigger_type: 'manual',
        branch: 'main',
        commit_message: 'Manual trigger from dashboard',
      });
      loadDashboardData();
    } catch (error) {
      console.error('Failed to trigger pipeline:', error);
    }
  };

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, platform: Platform) => {
    setAnchorEl(event.currentTarget);
    setSelectedPlatform(platform);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
    setSelectedPlatform(null);
  };

  const getPlatformIcon = (type: string) => {
    switch (type) {
      case 'github':
        return <GitHub />;
      case 'gitlab':
        return <Code />;
      case 'jenkins':
        return <CloudQueue />;
      default:
        return <Code />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'success':
      case 'completed':
        return 'success';
      case 'failed':
      case 'error':
        return 'error';
      case 'running':
      case 'in_progress':
        return 'info';
      case 'pending':
      case 'queued':
        return 'warning';
      default:
        return 'default';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
      case 'completed':
        return <CheckCircle color="success" />;
      case 'failed':
      case 'error':
        return <Error color="error" />;
      case 'running':
      case 'in_progress':
        return <CircularProgress size={20} />;
      case 'pending':
      case 'queued':
        return <Schedule color="warning" />;
      default:
        return <Warning />;
    }
  };

  const renderPlatformCards = () => (
    <Grid container spacing={3}>
      {platforms.map((platform) => (
        <Grid item xs={12} md={6} lg={4} key={platform.id}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box display="flex" alignItems="center">
                  <Avatar sx={{ bgcolor: 'primary.main', mr: 2 }}>
                    {getPlatformIcon(platform.platform_type)}
                  </Avatar>
                  <Box>
                    <Typography variant="h6">{platform.name}</Typography>
                    <Typography variant="body2" color="textSecondary">
                      {platform.platform_type.toUpperCase()}
                    </Typography>
                  </Box>
                </Box>
                <IconButton onClick={(e) => handleMenuOpen(e, platform)}>
                  <MoreVert />
                </IconButton>
              </Box>
              
              <Box mt={2}>
                <Typography variant="body2" color="textSecondary">
                  Base URL: {platform.base_url}
                </Typography>
                <Box display="flex" alignItems="center" mt={1}>
                  <Chip
                    label={platform.active ? 'Active' : 'Inactive'}
                    color={platform.active ? 'success' : 'default'}
                    size="small"
                  />
                  <Typography variant="caption" color="textSecondary" sx={{ ml: 2 }}>
                    Created: {new Date(platform.created_at).toLocaleDateString()}
                  </Typography>
                </Box>
              </Box>
              
              <Divider sx={{ my: 2 }} />
              
              <Box display="flex" justifyContent="space-between">
                <Typography variant="body2">
                  Pipelines: {pipelines.filter(p => p.platform_id === platform.id).length}
                </Typography>
                <Typography variant="body2">
                  Executions: {executions.filter(e => 
                    pipelines.some(p => p.id === e.pipeline_config_id && p.platform_id === platform.id)
                  ).length}
                </Typography>
              </Box>
            </CardContent>
            <CardActions>
              <Button size="small" startIcon={<Webhook />}>
                Webhook URL
              </Button>
              <Button size="small" startIcon={<Settings />}>
                Configure
              </Button>
            </CardActions>
          </Card>
        </Grid>
      ))}
      
      <Grid item xs={12} md={6} lg={4}>
        <Card sx={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <CardContent>
            <Button
              variant="outlined"
              startIcon={<Add />}
              onClick={() => setConfigOpen(true)}
            >
              Add Platform
            </Button>
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );

  const renderPipelineList = () => (
    <Grid container spacing={3}>
      {pipelines.map((pipeline) => {
        const platform = platforms.find(p => p.id === pipeline.platform_id);
        const recentExecution = executions
          .filter(e => e.pipeline_config_id === pipeline.id)
          .sort((a, b) => new Date(b.started_at || '').getTime() - new Date(a.started_at || '').getTime())[0];
        
        return (
          <Grid item xs={12} key={pipeline.id}>
            <Paper sx={{ p: 2 }}>
              <Box display="flex" alignItems="center" justifyContent="space-between">
                <Box display="flex" alignItems="center" flex={1}>
                  <Box mr={2}>
                    {recentExecution && getStatusIcon(recentExecution.status)}
                  </Box>
                  <Box flex={1}>
                    <Typography variant="h6">{pipeline.pipeline_name}</Typography>
                    <Typography variant="body2" color="textSecondary">
                      {platform?.name} • ID: {pipeline.pipeline_id}
                    </Typography>
                  </Box>
                  <Box display="flex" gap={1}>
                    {pipeline.trigger_events.map(event => (
                      <Chip key={event} label={event} size="small" variant="outlined" />
                    ))}
                  </Box>
                </Box>
                
                <Box display="flex" alignItems="center" gap={1}>
                  {pipeline.parallel_execution && (
                    <Tooltip title={`Max ${pipeline.max_parallel_jobs} parallel jobs`}>
                      <Chip label="Parallel" size="small" color="info" />
                    </Tooltip>
                  )}
                  <Chip
                    label={pipeline.active ? 'Active' : 'Inactive'}
                    color={pipeline.active ? 'success' : 'default'}
                    size="small"
                  />
                  <IconButton
                    color="primary"
                    onClick={() => handleTriggerPipeline(pipeline)}
                    disabled={!pipeline.active}
                  >
                    <PlayArrow />
                  </IconButton>
                  <IconButton onClick={() => {
                    setSelectedPipeline(pipeline);
                    setConfigOpen(true);
                  }}>
                    <Settings />
                  </IconButton>
                </Box>
              </Box>
              
              {recentExecution && (
                <Box mt={2} display="flex" alignItems="center" gap={2}>
                  <Typography variant="caption" color="textSecondary">
                    Last run: {new Date(recentExecution.started_at || '').toLocaleString()}
                  </Typography>
                  {recentExecution.duration_seconds && (
                    <Typography variant="caption" color="textSecondary">
                      Duration: {Math.round(recentExecution.duration_seconds / 60)}m
                    </Typography>
                  )}
                  {recentExecution.branch_name && (
                    <Chip label={recentExecution.branch_name} size="small" variant="outlined" />
                  )}
                </Box>
              )}
            </Paper>
          </Grid>
        );
      })}
      
      <Grid item xs={12}>
        <Button
          variant="contained"
          startIcon={<Add />}
          onClick={() => {
            setSelectedPipeline(null);
            setConfigOpen(true);
          }}
        >
          Create Pipeline
        </Button>
      </Grid>
    </Grid>
  );

  const renderStatistics = () => {
    const totalExecutions = executions.length;
    const successfulExecutions = executions.filter(e => e.status === 'success').length;
    const failedExecutions = executions.filter(e => e.status === 'failed').length;
    const runningExecutions = executions.filter(e => e.status === 'running').length;
    const successRate = totalExecutions > 0 ? (successfulExecutions / totalExecutions * 100).toFixed(1) : 0;
    
    return (
      <Grid container spacing={3}>
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 2 }}>
            <Box display="flex" alignItems="center" justifyContent="space-between">
              <Box>
                <Typography variant="h4">{totalExecutions}</Typography>
                <Typography variant="body2" color="textSecondary">
                  Total Executions
                </Typography>
              </Box>
              <Assessment color="primary" fontSize="large" />
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 2 }}>
            <Box display="flex" alignItems="center" justifyContent="space-between">
              <Box>
                <Typography variant="h4">{successRate}%</Typography>
                <Typography variant="body2" color="textSecondary">
                  Success Rate
                </Typography>
              </Box>
              <CheckCircle color="success" fontSize="large" />
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 2 }}>
            <Box display="flex" alignItems="center" justifyContent="space-between">
              <Box>
                <Typography variant="h4">{runningExecutions}</Typography>
                <Typography variant="body2" color="textSecondary">
                  Running Now
                </Typography>
              </Box>
              <CircularProgress size={30} />
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12} md={3}>
          <Paper sx={{ p: 2 }}>
            <Box display="flex" alignItems="center" justifyContent="space-between">
              <Box>
                <Typography variant="h4">{jobQueue.filter(j => j.status === 'pending').length}</Typography>
                <Typography variant="body2" color="textSecondary">
                  Queued Jobs
                </Typography>
              </Box>
              <Schedule color="warning" fontSize="large" />
            </Box>
          </Paper>
        </Grid>
        
        <Grid item xs={12}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Execution Trend
            </Typography>
            <Box display="flex" gap={2} alignItems="center">
              <Box flex={1}>
                <LinearProgress
                  variant="determinate"
                  value={Number(successRate)}
                  color="success"
                  sx={{ height: 10, borderRadius: 5 }}
                />
              </Box>
              <Typography variant="body2">
                {successfulExecutions} Success / {failedExecutions} Failed
              </Typography>
            </Box>
          </Paper>
        </Grid>
      </Grid>
    );
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">CI/CD Integration</Typography>
        <Box display="flex" gap={1}>
          <IconButton onClick={loadDashboardData}>
            <Refresh />
          </IconButton>
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={() => setConfigOpen(true)}
          >
            New Pipeline
          </Button>
        </Box>
      </Box>

      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={tabIndex} onChange={(e, v) => setTabIndex(v)}>
          <Tab label="Overview" />
          <Tab label="Platforms" />
          <Tab label="Pipelines" />
          <Tab label="Job Queue" />
          <Tab label="Execution History" />
        </Tabs>
      </Box>

      <TabPanel value={tabIndex} index={0}>
        {renderStatistics()}
      </TabPanel>

      <TabPanel value={tabIndex} index={1}>
        {renderPlatformCards()}
      </TabPanel>

      <TabPanel value={tabIndex} index={2}>
        {renderPipelineList()}
      </TabPanel>

      <TabPanel value={tabIndex} index={3}>
        <JobQueue jobs={jobQueue} onRefresh={loadDashboardData} />
      </TabPanel>

      <TabPanel value={tabIndex} index={4}>
        <ExecutionHistory executions={executions} pipelines={pipelines} />
      </TabPanel>

      <PipelineConfig
        open={configOpen}
        onClose={() => {
          setConfigOpen(false);
          setSelectedPipeline(null);
        }}
        pipeline={selectedPipeline}
        platforms={platforms}
        onSave={loadDashboardData}
      />

      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
      >
        <MenuItem onClick={() => {
          console.log('Copy webhook URL:', cicdApi.getWebhookUrl(selectedPlatform?.platform_type || ''));
          handleMenuClose();
        }}>
          Copy Webhook URL
        </MenuItem>
        <MenuItem onClick={handleMenuClose}>Test Connection</MenuItem>
        <MenuItem onClick={handleMenuClose}>View Logs</MenuItem>
        <MenuItem onClick={handleMenuClose}>Delete Platform</MenuItem>
      </Menu>
    </Box>
  );
};

export default PipelineDashboard;