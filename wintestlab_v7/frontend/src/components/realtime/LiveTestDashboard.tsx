import React, { useState, useEffect } from 'react';
import {
  Grid,
  Card,
  CardContent,
  Typography,
  LinearProgress,
  Chip,
  Box,
  Avatar,
  AvatarGroup,
  Tooltip
} from '@mui/material';
import {
  PlayArrow,
  Stop,
  CheckCircle,
  Error,
  Schedule
} from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface LiveTestExecution {
  id: number;
  name: string;
  status: 'running' | 'completed' | 'failed' | 'stopped';
  progress: number;
  user: { id: number; name: string; avatar?: string };
  startTime: string;
  currentStep?: string;
  estimatedTime?: number;
}

interface ActiveUser {
  id: number;
  name: string;
  avatar?: string;
  status: 'online' | 'away' | 'busy';
  activity?: string;
}

export const LiveTestDashboard: React.FC = () => {
  const [liveExecutions, setLiveExecutions] = useState<LiveTestExecution[]>([]);
  const [activeUsers, setActiveUsers] = useState<ActiveUser[]>([]);
  const { subscribeToChannel, isConnected } = useWebSocket();

  useEffect(() => {
    subscribeToChannel('dashboard');
    subscribeToChannel('test_executions');
    
    const handleEvent = (event: CustomEvent) => {
      const message = event.detail;
      
      switch (message.type) {
        case 'test_started':
          setLiveExecutions(prev => [...prev, {
            id: message.data.execution_id,
            name: message.data.test_name,
            status: 'running',
            progress: 0,
            user: message.data.user,
            startTime: message.timestamp,
            currentStep: message.data.current_step,
            estimatedTime: message.data.estimated_time
          }]);
          break;
          
        case 'test_progress':
          setLiveExecutions(prev => 
            prev.map(exec => 
              exec.id === message.data.execution_id 
                ? { 
                    ...exec, 
                    progress: message.data.progress, 
                    currentStep: message.data.current_step 
                  }
                : exec
            )
          );
          break;
          
        case 'test_completed':
        case 'test_failed':
        case 'test_stopped':
          setLiveExecutions(prev => 
            prev.map(exec => 
              exec.id === message.data.execution_id 
                ? { 
                    ...exec, 
                    status: message.type.replace('test_', '') as any,
                    progress: 100 
                  }
                : exec
            )
          );
          
          // Remove from live view after 30 seconds
          setTimeout(() => {
            setLiveExecutions(prev => 
              prev.filter(exec => exec.id !== message.data.execution_id)
            );
          }, 30000);
          break;
          
        case 'user_presence':
          setActiveUsers(message.data.active_users);
          break;
      }
    };

    window.addEventListener('websocket-message', handleEvent as EventListener);
    return () => window.removeEventListener('websocket-message', handleEvent as EventListener);
  }, [subscribeToChannel]);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'running': return <PlayArrow />;
      case 'completed': return <CheckCircle />;
      case 'failed': return <Error />;
      case 'stopped': return <Stop />;
      default: return <Schedule />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return 'primary';
      case 'completed': return 'success';
      case 'failed': return 'error';
      case 'stopped': return 'warning';
      default: return 'default';
    }
  };

  const getUserStatusColor = (status: string) => {
    switch (status) {
      case 'online': return '#4caf50';
      case 'away': return '#ff9800';
      case 'busy': return '#f44336';
      default: return '#9e9e9e';
    }
  };

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5">
          Live Test Executions
          {!isConnected && (
            <Chip size="small" label="Disconnected" color="error" sx={{ ml: 2 }} />
          )}
        </Typography>
        
        <Box>
          <Typography variant="subtitle2" gutterBottom>Active Team Members</Typography>
          <AvatarGroup max={8}>
            {activeUsers.map(user => (
              <Tooltip key={user.id} title={`${user.name} - ${user.status}`}>
                <Avatar 
                  alt={user.name} 
                  src={user.avatar}
                  sx={{ 
                    border: `2px solid ${getUserStatusColor(user.status)}`,
                    cursor: 'pointer'
                  }}
                >
                  {user.name.charAt(0)}
                </Avatar>
              </Tooltip>
            ))}
          </AvatarGroup>
        </Box>
      </Box>

      <Grid container spacing={3}>
        {liveExecutions.map((execution) => (
          <Grid item xs={12} md={6} lg={4} key={execution.id}>
            <Card elevation={2}>
              <CardContent>
                <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                  <Box display="flex" alignItems="center" gap={1}>
                    {getStatusIcon(execution.status)}
                    <Typography variant="h6" noWrap sx={{ maxWidth: 200 }}>
                      {execution.name}
                    </Typography>
                  </Box>
                  <Chip 
                    size="small" 
                    label={execution.status} 
                    color={getStatusColor(execution.status) as any}
                  />
                </Box>
                
                <Box display="flex" alignItems="center" gap={1} mb={1}>
                  <Avatar sx={{ width: 24, height: 24 }} src={execution.user.avatar}>
                    {execution.user.name.charAt(0)}
                  </Avatar>
                  <Typography variant="body2" color="text.secondary">
                    {execution.user.name}
                  </Typography>
                </Box>
                
                {execution.currentStep && execution.status === 'running' && (
                  <Typography variant="body2" color="text.secondary" gutterBottom noWrap>
                    Step: {execution.currentStep}
                  </Typography>
                )}
                
                <Box sx={{ mt: 2 }}>
                  <Box display="flex" justifyContent="space-between" mb={1}>
                    <Typography variant="body2" color="text.secondary">
                      Progress
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      {execution.progress}%
                    </Typography>
                  </Box>
                  <LinearProgress 
                    variant="determinate" 
                    value={execution.progress}
                    color={getStatusColor(execution.status) as any}
                  />
                </Box>
                
                <Box display="flex" justifyContent="space-between" mt={1}>
                  <Typography variant="caption" color="text.secondary">
                    Started: {new Date(execution.startTime).toLocaleTimeString()}
                  </Typography>
                  {execution.estimatedTime && execution.status === 'running' && (
                    <Typography variant="caption" color="text.secondary">
                      Est: {execution.estimatedTime}s remaining
                    </Typography>
                  )}
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
        
        {liveExecutions.length === 0 && (
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="body1" color="text.secondary" align="center">
                  No active test executions at the moment
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        )}
      </Grid>
    </Box>
  );
};