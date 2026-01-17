import React, { useState, useEffect } from 'react';
import { Avatar, Badge, Tooltip, Box, Typography } from '@mui/material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface UserPresenceProps {
  userId: number;
  userName: string;
  userAvatar?: string;
  showStatus?: boolean;
  size?: 'small' | 'medium' | 'large';
}

export const UserPresence: React.FC<UserPresenceProps> = ({
  userId,
  userName,
  userAvatar,
  showStatus = true,
  size = 'medium'
}) => {
  const [status, setStatus] = useState<'online' | 'away' | 'busy' | 'offline'>('offline');
  const [activity, setActivity] = useState<string>('');
  const { subscribeToChannel } = useWebSocket();

  useEffect(() => {
    subscribeToChannel('presence');
    
    const handlePresence = (event: CustomEvent) => {
      const message = event.detail;
      if (message.type === 'presence_update' && message.data.user_id === userId) {
        setStatus(message.data.status);
        setActivity(message.data.activity || '');
      }
    };

    window.addEventListener('websocket-message', handlePresence as EventListener);
    return () => window.removeEventListener('websocket-message', handlePresence as EventListener);
  }, [userId, subscribeToChannel]);

  const getStatusColor = () => {
    switch (status) {
      case 'online': return '#4caf50';
      case 'away': return '#ff9800';
      case 'busy': return '#f44336';
      default: return '#9e9e9e';
    }
  };

  const avatarSize = size === 'small' ? 24 : size === 'medium' ? 40 : 56;

  return (
    <Tooltip title={
      <Box>
        <Typography variant="body2">{userName}</Typography>
        <Typography variant="caption">Status: {status}</Typography>
        {activity && <Typography variant="caption"><br />Activity: {activity}</Typography>}
      </Box>
    }>
      <Badge
        overlap="circular"
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        variant="dot"
        sx={{
          '& .MuiBadge-badge': {
            backgroundColor: showStatus ? getStatusColor() : 'transparent',
            width: 10,
            height: 10,
            border: '2px solid white',
            borderRadius: '50%'
          }
        }}
      >
        <Avatar
          src={userAvatar}
          sx={{ width: avatarSize, height: avatarSize }}
        >
          {userName.charAt(0)}
        </Avatar>
      </Badge>
    </Tooltip>
  );
};