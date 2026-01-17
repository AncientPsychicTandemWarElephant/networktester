import React, { useState, useEffect } from 'react';
import {
  Box,
  TextField,
  Button,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Avatar,
  Typography,
  IconButton,
  Chip,
  Divider
} from '@mui/material';
import { Reply, ThumbUp, Edit, Delete } from '@mui/icons-material';
import { useWebSocket } from '../../contexts/WebSocketContext';

interface Comment {
  id: string;
  user: { id: number; name: string; avatar?: string };
  comment: string;
  timestamp: string;
  parentId?: string;
  likes: number;
  replies?: Comment[];
  type?: 'bug_report' | 'improvement' | 'question' | 'general';
}

interface TestCommentsProps {
  testCaseId?: number;
  testExecutionId?: number;
}

export const TestComments: React.FC<TestCommentsProps> = ({
  testCaseId,
  testExecutionId
}) => {
  const [comments, setComments] = useState<Comment[]>([]);
  const [newComment, setNewComment] = useState('');
  const [replyTo, setReplyTo] = useState<string | null>(null);
  const [commentType, setCommentType] = useState<Comment['type']>('general');
  const { sendMessage, subscribeToChannel, isConnected } = useWebSocket();
  const currentUserId = localStorage.getItem('user_id');

  useEffect(() => {
    const channel = testCaseId ? `test_case_${testCaseId}` : `test_execution_${testExecutionId}`;
    subscribeToChannel(channel);
    
    const handleComment = (event: CustomEvent) => {
      const message = event.detail;
      if (message.type === 'test_comment') {
        const comment: Comment = {
          id: message.data.id,
          user: message.data.user,
          comment: message.data.comment,
          timestamp: message.timestamp,
          parentId: message.data.parent_id,
          likes: message.data.likes || 0,
          type: message.data.comment_type
        };
        
        if (comment.parentId) {
          // Add as reply
          setComments(prev => prev.map(c => {
            if (c.id === comment.parentId) {
              return {
                ...c,
                replies: [...(c.replies || []), comment]
              };
            }
            return c;
          }));
        } else {
          // Add as top-level comment
          setComments(prev => [comment, ...prev]);
        }
      }
    };

    window.addEventListener('websocket-message', handleComment as EventListener);
    return () => window.removeEventListener('websocket-message', handleComment as EventListener);
  }, [testCaseId, testExecutionId, subscribeToChannel]);

  const handleSubmitComment = () => {
    if (newComment.trim() && isConnected) {
      sendMessage({
        type: 'add_comment',
        test_case_id: testCaseId,
        test_execution_id: testExecutionId,
        comment: newComment.trim(),
        parent_id: replyTo,
        comment_type: commentType
      });
      
      setNewComment('');
      setReplyTo(null);
    }
  };

  const handleLike = (commentId: string) => {
    sendMessage({
      type: 'like_comment',
      comment_id: commentId
    });
  };

  const getTypeColor = (type?: Comment['type']) => {
    switch (type) {
      case 'bug_report': return 'error';
      case 'improvement': return 'info';
      case 'question': return 'warning';
      default: return 'default';
    }
  };

  const CommentItem: React.FC<{ comment: Comment; isReply?: boolean }> = ({ comment, isReply = false }) => (
    <ListItem sx={{ pl: isReply ? 8 : 2, alignItems: 'flex-start' }}>
      <ListItemAvatar>
        <Avatar src={comment.user.avatar} sx={{ width: isReply ? 28 : 32, height: isReply ? 28 : 32 }}>
          {comment.user.name.charAt(0)}
        </Avatar>
      </ListItemAvatar>
      <ListItemText
        primary={
          <Box display="flex" alignItems="center" gap={1}>
            <Typography variant={isReply ? "body2" : "subtitle2"} fontWeight="bold">
              {comment.user.name}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {new Date(comment.timestamp).toLocaleString()}
            </Typography>
            {comment.type && !isReply && (
              <Chip 
                label={comment.type.replace('_', ' ')} 
                size="small" 
                color={getTypeColor(comment.type) as any}
                variant="outlined"
              />
            )}
          </Box>
        }
        secondary={
          <>
            <Typography variant="body2" sx={{ mt: 1, mb: 1 }}>
              {comment.comment}
            </Typography>
            <Box display="flex" gap={1}>
              <IconButton size="small" onClick={() => handleLike(comment.id)}>
                <ThumbUp fontSize="small" />
              </IconButton>
              <Typography variant="caption" sx={{ mt: 1 }}>
                {comment.likes}
              </Typography>
              {!isReply && (
                <IconButton size="small" onClick={() => setReplyTo(comment.id)}>
                  <Reply fontSize="small" />
                </IconButton>
              )}
              {comment.user.id === Number(currentUserId) && (
                <>
                  <IconButton size="small">
                    <Edit fontSize="small" />
                  </IconButton>
                  <IconButton size="small">
                    <Delete fontSize="small" />
                  </IconButton>
                </>
              )}
            </Box>
          </>
        }
      />
    </ListItem>
  );

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
        <Typography variant="h6">
          Comments
          {!isConnected && (
            <Chip size="small" label="Offline" color="warning" sx={{ ml: 1 }} />
          )}
        </Typography>
      </Box>
      
      <List sx={{ flex: 1, overflow: 'auto' }}>
        {comments.length === 0 ? (
          <ListItem>
            <ListItemText
              primary={
                <Typography align="center" color="text.secondary">
                  No comments yet. Be the first to comment!
                </Typography>
              }
            />
          </ListItem>
        ) : (
          comments.map(comment => (
            <React.Fragment key={comment.id}>
              <CommentItem comment={comment} />
              {comment.replies?.map(reply => (
                <CommentItem key={reply.id} comment={reply} isReply />
              ))}
              <Divider variant="inset" component="li" />
            </React.Fragment>
          ))
        )}
      </List>
      
      <Box sx={{ p: 2, borderTop: 1, borderColor: 'divider' }}>
        {replyTo && (
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
            <Typography variant="caption">
              Replying to comment...
            </Typography>
            <Button size="small" onClick={() => setReplyTo(null)}>
              Cancel
            </Button>
          </Box>
        )}
        
        <Box display="flex" gap={1} mb={1}>
          <Chip
            label="General"
            size="small"
            color={commentType === 'general' ? 'primary' : 'default'}
            onClick={() => setCommentType('general')}
          />
          <Chip
            label="Bug Report"
            size="small"
            color={commentType === 'bug_report' ? 'error' : 'default'}
            onClick={() => setCommentType('bug_report')}
          />
          <Chip
            label="Improvement"
            size="small"
            color={commentType === 'improvement' ? 'info' : 'default'}
            onClick={() => setCommentType('improvement')}
          />
          <Chip
            label="Question"
            size="small"
            color={commentType === 'question' ? 'warning' : 'default'}
            onClick={() => setCommentType('question')}
          />
        </Box>
        
        <Box display="flex" gap={1}>
          <TextField
            fullWidth
            size="small"
            placeholder="Add a comment..."
            value={newComment}
            onChange={(e) => setNewComment(e.target.value)}
            disabled={!isConnected}
            multiline
            maxRows={3}
          />
          <Button
            variant="contained"
            onClick={handleSubmitComment}
            disabled={!newComment.trim() || !isConnected}
          >
            Comment
          </Button>
        </Box>
      </Box>
    </Box>
  );
};