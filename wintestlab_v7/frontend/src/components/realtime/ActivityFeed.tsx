import React, { useState, useEffect } from 'react';
import {
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Avatar,
  Typography,
  Box,
  Paper,
  Chip,
  Divider
} from '@mui/material';
import {
  PlayArrow,
  Stop,
  CheckCircle,
  Error,
  Comment,
  Edit,
  Add,
  Delete
} from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface Activity {
  id: string;
  user: { id: number; name: string; avatar?: string };
  action: string;
  entityType: string;
  entityName: string;
  timestamp: string;
  metadata?: any;
}

export const ActivityFeed: React.FC<{ limit?: number }> = ({ limit = 20 }) => {
  const [activities, setActivities] = useState<Activity[]>([]);
  const { subscribeToChannel, isConnected } = useWebSocket();

  useEffect(() => {
    subscribeToChannel('activity_feed');
    
    const handleActivity = (event: CustomEvent) => {
      const message = event.detail;
      if (message.type === 'activity') {
        const newActivity: Activity = {
          id: Date.now().toString(),
          user: message.data.user,
          action: message.data.action,
          entityType: message.data.entity_type,
          entityName: message.data.entity_name,
          timestamp: message.timestamp,
          metadata: message.data.metadata
        };
        
        setActivities(prev => [newActivity, ...prev.slice(0, limit - 1)]);
      }
    };

    window.addEventListener('websocket-message', handleActivity as EventListener);
    return () => window.removeEventListener('websocket-message', handleActivity as EventListener);
  }, [subscribeToChannel, limit]);

  const getActionIcon = (action: string) => {
    switch (action) {
      case 'started': return <PlayArrow color="primary" />;
      case 'stopped': return <Stop color="warning" />;
      case 'completed': return <CheckCircle color="success" />;
      case 'failed': return <Error color="error" />;
      case 'commented': return <Comment color="info" />;
      case 'edited': return <Edit color="action" />;
      case 'created': return <Add color="success" />;
      case 'deleted': return <Delete color="error" />;
      default: return null;
    }
  };

  const formatAction = (activity: Activity) => {
    const entityType = activity.entityType.replace('_', ' ');
    switch (activity.action) {
      case 'started':
        return `started ${entityType} "${activity.entityName}"`;
      case 'completed':
        return `completed ${entityType} "${activity.entityName}"`;
      case 'failed':
        return `${entityType} "${activity.entityName}" failed`;
      case 'commented':
        return `commented on ${entityType} "${activity.entityName}"`;
      case 'edited':
        return `edited ${entityType} "${activity.entityName}"`;
      case 'created':
        return `created ${entityType} "${activity.entityName}"`;
      case 'deleted':
        return `deleted ${entityType} "${activity.entityName}"`;
      default:
        return `${activity.action} ${entityType} "${activity.entityName}"`;
    }
  };

  const getRelativeTime = (timestamp: string) => {
    const now = new Date();
    const then = new Date(timestamp);
    const diff = Math.floor((now.getTime() - then.getTime()) / 1000);
    
    if (diff < 60) return 'just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return then.toLocaleDateString();
  };

  return (
    <Paper sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
        <Typography variant="h6">
          Activity Feed
          {!isConnected && (
            <Chip size="small" label="Offline" color="warning" sx={{ ml: 1 }} />
          )}
        </Typography>
      </Box>
      
      <List sx={{ flex: 1, overflow: 'auto' }}>
        {activities.length === 0 ? (
          <ListItem>
            <ListItemText
              primary={
                <Typography align="center" color="text.secondary">
                  No recent activity
                </Typography>
              }
            />
          </ListItem>
        ) : (
          activities.map((activity, index) => (
            <React.Fragment key={activity.id}>
              <ListItem alignItems="flex-start">
                <ListItemAvatar>
                  <Avatar src={activity.user.avatar} sx={{ width: 32, height: 32 }}>
                    {activity.user.name.charAt(0)}
                  </Avatar>
                </ListItemAvatar>
                <ListItemText
                  primary={
                    <Box display="flex" alignItems="center" gap={1}>
                      {getActionIcon(activity.action)}
                      <Typography variant="body2">
                        <strong>{activity.user.name}</strong> {formatAction(activity)}
                      </Typography>
                    </Box>
                  }
                  secondary={
                    <Typography variant="caption" color="text.secondary">
                      {getRelativeTime(activity.timestamp)}
                    </Typography>
                  }
                />
              </ListItem>
              {index < activities.length - 1 && <Divider variant="inset" component="li" />}
            </React.Fragment>
          ))
        )}
      </List>
    </Paper>
  );
};