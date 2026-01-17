import React, { useState } from 'react';
import {
  Box,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  IconButton,
  Typography,
  LinearProgress,
  Tooltip,
  Button,
  Menu,
  MenuItem,
  Alert,
  Stack,
  Badge,
} from '@mui/material';
import {
  MoreVert,
  PlayArrow,
  Stop,
  Delete,
  Refresh,
  Schedule,
  CheckCircle,
  Error,
  HourglassEmpty,
  PriorityHigh,
} from '@mui/icons-material';
import { JobQueueItem } from '../../services/cicdApi';

interface JobQueueProps {
  jobs: JobQueueItem[];
  onRefresh: () => void;
}

const JobQueue: React.FC<JobQueueProps> = ({ jobs, onRefresh }) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedJob, setSelectedJob] = useState<JobQueueItem | null>(null);

  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, job: JobQueueItem) => {
    setAnchorEl(event.currentTarget);
    setSelectedJob(job);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
    setSelectedJob(null);
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle color="success" fontSize="small" />;
      case 'failed':
        return <Error color="error" fontSize="small" />;
      case 'running':
        return <HourglassEmpty color="info" fontSize="small" />;
      case 'pending':
      case 'queued':
        return <Schedule color="warning" fontSize="small" />;
      default:
        return null;
    }
  };

  const getStatusColor = (status: string): any => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      case 'running':
        return 'info';
      case 'pending':
      case 'queued':
        return 'warning';
      default:
        return 'default';
    }
  };

  const getPriorityColor = (priority: number): any => {
    if (priority >= 8) return 'error';
    if (priority >= 5) return 'warning';
    return 'default';
  };

  const getPriorityLabel = (priority: number) => {
    if (priority >= 8) return 'High';
    if (priority >= 5) return 'Medium';
    return 'Low';
  };

  const formatDuration = (start?: string, end?: string) => {
    if (!start) return '-';
    
    const startTime = new Date(start).getTime();
    const endTime = end ? new Date(end).getTime() : Date.now();
    const durationMs = endTime - startTime;
    
    const seconds = Math.floor(durationMs / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    
    if (hours > 0) {
      return `${hours}h ${minutes % 60}m`;
    } else if (minutes > 0) {
      return `${minutes}m ${seconds % 60}s`;
    } else {
      return `${seconds}s`;
    }
  };

  const pendingJobs = jobs.filter(j => j.status === 'pending' || j.status === 'queued');
  const runningJobs = jobs.filter(j => j.status === 'running');
  const completedJobs = jobs.filter(j => j.status === 'completed' || j.status === 'failed');

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
        <Box display="flex" gap={2} alignItems="center">
          <Typography variant="h5">Job Queue</Typography>
          <Stack direction="row" spacing={1}>
            <Badge badgeContent={pendingJobs.length} color="warning">
              <Chip label="Pending" size="small" />
            </Badge>
            <Badge badgeContent={runningJobs.length} color="info">
              <Chip label="Running" size="small" />
            </Badge>
            <Badge badgeContent={completedJobs.length} color="success">
              <Chip label="Completed" size="small" />
            </Badge>
          </Stack>
        </Box>
        <Button
          startIcon={<Refresh />}
          onClick={onRefresh}
          variant="outlined"
        >
          Refresh
        </Button>
      </Box>

      {jobs.length === 0 ? (
        <Alert severity="info">
          No jobs in the queue. Jobs will appear here when pipelines are triggered.
        </Alert>
      ) : (
        <TableContainer component={Paper}>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Job Type</TableCell>
                <TableCell>Priority</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Scheduled</TableCell>
                <TableCell>Started</TableCell>
                <TableCell>Duration</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {jobs.map((job) => (
                <TableRow key={job.id}>
                  <TableCell>
                    <Box display="flex" alignItems="center" gap={1}>
                      {job.job_type === 'pipeline_execution' && <PlayArrow fontSize="small" />}
                      <Typography variant="body2">{job.job_type}</Typography>
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={`${job.priority} - ${getPriorityLabel(job.priority)}`}
                      size="small"
                      color={getPriorityColor(job.priority)}
                      icon={job.priority >= 8 ? <PriorityHigh /> : undefined}
                    />
                  </TableCell>
                  <TableCell>
                    <Chip
                      label={job.status}
                      size="small"
                      color={getStatusColor(job.status)}
                      icon={getStatusIcon(job.status)}
                    />
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2">
                      {new Date(job.scheduled_at).toLocaleString()}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    {job.started_at ? (
                      <Typography variant="body2">
                        {new Date(job.started_at).toLocaleString()}
                      </Typography>
                    ) : (
                      '-'
                    )}
                  </TableCell>
                  <TableCell>
                    {job.status === 'running' && !job.completed_at && (
                      <Box>
                        <Typography variant="body2">
                          {formatDuration(job.started_at)}
                        </Typography>
                        <LinearProgress />
                      </Box>
                    )}
                    {job.completed_at && (
                      <Typography variant="body2">
                        {formatDuration(job.started_at, job.completed_at)}
                      </Typography>
                    )}
                    {job.status === 'pending' && '-'}
                  </TableCell>
                  <TableCell>
                    <IconButton
                      size="small"
                      onClick={(e) => handleMenuOpen(e, job)}
                    >
                      <MoreVert />
                    </IconButton>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      )}

      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
      >
        {selectedJob?.status === 'pending' && (
          <MenuItem onClick={handleMenuClose}>
            <PlayArrow fontSize="small" sx={{ mr: 1 }} />
            Start Now
          </MenuItem>
        )}
        {selectedJob?.status === 'running' && (
          <MenuItem onClick={handleMenuClose}>
            <Stop fontSize="small" sx={{ mr: 1 }} />
            Stop Job
          </MenuItem>
        )}
        <MenuItem onClick={handleMenuClose}>
          View Details
        </MenuItem>
        <MenuItem onClick={handleMenuClose}>
          View Logs
        </MenuItem>
        {selectedJob?.error_message && (
          <MenuItem onClick={handleMenuClose}>
            View Error
          </MenuItem>
        )}
        {(selectedJob?.status === 'completed' || selectedJob?.status === 'failed') && (
          <MenuItem onClick={handleMenuClose}>
            <Delete fontSize="small" sx={{ mr: 1 }} />
            Remove from Queue
          </MenuItem>
        )}
      </Menu>

      {selectedJob?.error_message && (
        <Alert severity="error" sx={{ mt: 2 }}>
          <Typography variant="subtitle2">Error in Job {selectedJob.id}:</Typography>
          <Typography variant="body2">{selectedJob.error_message}</Typography>
        </Alert>
      )}
    </Box>
  );
};

export default JobQueue;