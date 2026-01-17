import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  TextField,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  Typography,
  IconButton,
  Paper,
  Chip,
  Divider
} from '@mui/material';
import { Send as SendIcon, AttachFile } from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface ChatMessage {
  id: string;
  user: { id: number; name: string; avatar?: string };
  message: string;
  timestamp: string;
  type: 'text' | 'system' | 'file';
  channel: string;
}

interface ChatPanelProps {
  channel?: string;
  height?: number | string;
}

export const ChatPanel: React.FC<ChatPanelProps> = ({ 
  channel = 'general',
  height = 500 
}) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [newMessage, setNewMessage] = useState('');
  const [typing, setTyping] = useState<string[]>([]);
  const { sendMessage, subscribeToChannel, isConnected } = useWebSocket();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const currentUserId = localStorage.getItem('user_id');

  useEffect(() => {
    subscribeToChannel(`chat_${channel}`);
    
    const handleChatMessage = (event: CustomEvent) => {
      const message = event.detail;
      
      if (message.type === 'chat_message' && message.data.channel === channel) {
        setMessages(prev => [...prev, {
          id: message.data.id || Date.now().toString(),
          user: message.data.user,
          message: message.data.message,
          timestamp: message.timestamp,
          type: message.data.message_type || 'text',
          channel: message.data.channel
        }]);
      } else if (message.type === 'user_typing') {
        if (message.data.channel === channel) {
          if (message.data.is_typing) {
            setTyping(prev => [...prev.filter(u => u !== message.data.user.name), message.data.user.name]);
          } else {
            setTyping(prev => prev.filter(u => u !== message.data.user.name));
          }
        }
      }
    };

    window.addEventListener('websocket-message', handleChatMessage as EventListener);
    return () => {
      window.removeEventListener('websocket-message', handleChatMessage as EventListener);
      unsubscribeFromChannel(`chat_${channel}`);
    };
  }, [channel, subscribeToChannel]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSendMessage = () => {
    if (newMessage.trim() && isConnected) {
      sendMessage({
        type: 'send_message',
        channel,
        message: newMessage.trim()
      });
      setNewMessage('');
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleTyping = () => {
    sendMessage({
      type: 'typing',
      channel,
      is_typing: true
    });
    
    // Clear typing indicator after 2 seconds
    setTimeout(() => {
      sendMessage({
        type: 'typing',
        channel,
        is_typing: false
      });
    }, 2000);
  };

  return (
    <Paper sx={{ height, display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ p: 2, backgroundColor: 'primary.dark', color: 'white' }}>
        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Typography variant="h6">
            #{channel}
          </Typography>
          {!isConnected && (
            <Chip size="small" label="Offline" color="error" />
          )}
        </Box>
      </Box>
      
      <List sx={{ flex: 1, overflow: 'auto', p: 2, backgroundColor: '#f5f5f5' }}>
        {messages.map((msg, index) => (
          <React.Fragment key={msg.id}>
            {index === 0 || 
             new Date(msg.timestamp).toDateString() !== 
             new Date(messages[index - 1].timestamp).toDateString() ? (
              <Box sx={{ textAlign: 'center', my: 2 }}>
                <Chip 
                  label={new Date(msg.timestamp).toLocaleDateString()} 
                  size="small"
                  variant="outlined"
                />
              </Box>
            ) : null}
            
            <ListItem 
              sx={{ 
                mb: 1,
                alignItems: 'flex-start',
                backgroundColor: msg.user.id === Number(currentUserId) ? '#e3f2fd' : 'white',
                borderRadius: 1
              }}
            >
              {msg.type === 'text' ? (
                <>
                  <ListItemAvatar>
                    <Avatar src={msg.user.avatar} sx={{ width: 32, height: 32 }}>
                      {msg.user.name.charAt(0)}
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Box display="flex" alignItems="center" gap={1}>
                        <Typography variant="subtitle2" fontWeight="bold">
                          {msg.user.name}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {new Date(msg.timestamp).toLocaleTimeString()}
                        </Typography>
                      </Box>
                    }
                    secondary={
                      <Typography variant="body2" sx={{ mt: 0.5 }}>
                        {msg.message}
                      </Typography>
                    }
                  />
                </>
              ) : (
                <ListItemText
                  sx={{ textAlign: 'center' }}
                  primary={
                    <Typography variant="caption" color="text.secondary" fontStyle="italic">
                      {msg.message}
                    </Typography>
                  }
                />
              )}
            </ListItem>
          </React.Fragment>
        ))}
        
        {typing.length > 0 && (
          <ListItem>
            <ListItemText
              primary={
                <Typography variant="caption" color="text.secondary" fontStyle="italic">
                  {typing.join(', ')} {typing.length === 1 ? 'is' : 'are'} typing...
                </Typography>
              }
            />
          </ListItem>
        )}
        
        <div ref={messagesEndRef} />
      </List>
      
      <Divider />
      
      <Box sx={{ p: 2, display: 'flex', gap: 1 }}>
        <IconButton size="small" disabled={!isConnected}>
          <AttachFile />
        </IconButton>
        <TextField
          fullWidth
          size="small"
          placeholder={isConnected ? `Message #${channel}` : 'Disconnected...'}
          value={newMessage}
          onChange={(e) => setNewMessage(e.target.value)}
          onKeyPress={handleKeyPress}
          onKeyDown={handleTyping}
          disabled={!isConnected}
          multiline
          maxRows={3}
        />
        <IconButton 
          onClick={handleSendMessage} 
          disabled={!newMessage.trim() || !isConnected}
          color="primary"
        >
          <SendIcon />
        </IconButton>
      </Box>
    </Paper>
  );
};