import React, { useState, useEffect } from 'react';
import {
  Badge,
  IconButton,
  Popover,
  List,
  ListItem,
  ListItemText,
  Typography,
  Box,
  Chip,
  Button,
  Snackbar,
  Alert
} from '@mui/material';
import { Notifications as NotificationsIcon, Clear as ClearIcon } from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface Notification {
  id: string;
  type: string;
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
  priority: 'low' | 'medium' | 'high' | 'urgent';
}

export const NotificationCenter: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [anchorEl, setAnchorEl] = useState<HTMLButtonElement | null>(null);
  const [unreadCount, setUnreadCount] = useState(0);
  const [toast, setToast] = useState<Notification | null>(null);
  const { isConnected } = useWebSocket();

  useEffect(() => {
    const handleNotification = (event: CustomEvent) => {
      const message = event.detail;
      if (message.type === 'notification') {
        const newNotification: Notification = {
          id: Date.now().toString(),
          type: message.notification_type,
          title: message.title,
          message: message.message,
          timestamp: message.timestamp,
          read: false,
          priority: message.priority || 'medium'
        };
        
        setNotifications(prev => [newNotification, ...prev]);
        setUnreadCount(prev => prev + 1);
        
        // Show toast for high priority
        if (newNotification.priority === 'high' || newNotification.priority === 'urgent') {
          setToast(newNotification);
        }
        
        // Browser notification
        if ('Notification' in window && Notification.permission === 'granted') {
          new Notification(newNotification.title, {
            body: newNotification.message,
            icon: '/favicon.ico'
          });
        }
      }
    };

    window.addEventListener('websocket-message', handleNotification as EventListener);
    
    // Request notification permission
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
    
    return () => window.removeEventListener('websocket-message', handleNotification as EventListener);
  }, []);

  const handleClick = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
    // Mark all as read
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    setUnreadCount(0);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleClearAll = () => {
    setNotifications([]);
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'urgent': return 'error';
      case 'high': return 'warning';
      case 'medium': return 'info';
      case 'low': return 'default';
      default: return 'default';
    }
  };

  const open = Boolean(anchorEl);

  return (
    <>
      <IconButton onClick={handleClick} color="inherit">
        <Badge badgeContent={unreadCount} color="error">
          <NotificationsIcon />
        </Badge>
      </IconButton>
      
      <Popover
        open={open}
        anchorEl={anchorEl}
        onClose={handleClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <Box sx={{ width: 400, maxHeight: 500 }}>
          <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="h6">
              Notifications
              {!isConnected && <Chip size="small" label="Offline" color="warning" sx={{ ml: 1 }} />}
            </Typography>
            <Button size="small" startIcon={<ClearIcon />} onClick={handleClearAll}>
              Clear All
            </Button>
          </Box>
          
          <List sx={{ maxHeight: 400, overflow: 'auto' }}>
            {notifications.length === 0 ? (
              <ListItem>
                <ListItemText 
                  primary={
                    <Typography align="center" color="text.secondary">
                      No notifications
                    </Typography>
                  } 
                />
              </ListItem>
            ) : (
              notifications.map((notification) => (
                <ListItem key={notification.id} divider>
                  <ListItemText
                    primary={
                      <Box display="flex" alignItems="center" gap={1}>
                        <Typography variant="subtitle2">{notification.title}</Typography>
                        <Chip 
                          size="small" 
                          label={notification.priority} 
                          color={getPriorityColor(notification.priority) as any}
                          variant="outlined"
                        />
                      </Box>
                    }
                    secondary={
                      <>
                        <Typography variant="body2">{notification.message}</Typography>
                        <Typography variant="caption" color="text.secondary">
                          {new Date(notification.timestamp).toLocaleString()}
                        </Typography>
                      </>
                    }
                  />
                </ListItem>
              ))
            )}
          </List>
        </Box>
      </Popover>

      <Snackbar
        open={!!toast}
        autoHideDuration={6000}
        onClose={() => setToast(null)}
        anchorOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <Alert 
          onClose={() => setToast(null)} 
          severity={toast?.priority === 'urgent' ? 'error' : 'warning'}
        >
          <strong>{toast?.title}</strong><br />
          {toast?.message}
        </Alert>
      </Snackbar>
    </>
  );
};