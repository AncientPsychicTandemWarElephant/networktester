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
  Collapse,
  TablePagination,
  TextField,
  InputAdornment,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Grid,
  Card,
  CardContent,
  LinearProgress,
  Tooltip,
  Button,
} from '@mui/material';
import {
  KeyboardArrowDown,
  KeyboardArrowUp,
  Search,
  FilterList,
  Download,
  CheckCircle,
  Error,
  Schedule,
  AccessTime,
  Code,
  BugReport,
} from '@mui/icons-material';
import { PipelineExecution, Pipeline } from '../../services/cicdApi';

interface ExecutionHistoryProps {
  executions: PipelineExecution[];
  pipelines: Pipeline[];
}

interface ExecutionRowProps {
  execution: PipelineExecution;
  pipeline?: Pipeline;
}

const ExecutionRow: React.FC<ExecutionRowProps> = ({ execution, pipeline }) => {
  const [open, setOpen] = useState(false);

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'success':
        return <CheckCircle color="success" fontSize="small" />;
      case 'failed':
        return <Error color="error" fontSize="small" />;
      case 'running':
        return <Schedule color="info" fontSize="small" />;
      default:
        return null;
    }
  };

  const getStatusColor = (status: string): any => {
    switch (status) {
      case 'success':
        return 'success';
      case 'failed':
        return 'error';
      case 'running':
        return 'info';
      default:
        return 'default';
    }
  };

  const formatDuration = (seconds?: number) => {
    if (!seconds) return '-';
    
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

  const getTestPassRate = () => {
    if (!execution.test_results_summary) return null;
    
    const summary = execution.test_results_summary;
    const total = summary.total || 0;
    const passed = summary.passed || 0;
    
    if (total === 0) return null;
    
    const passRate = (passed / total) * 100;
    return {
      rate: passRate,
      passed,
      failed: summary.failed || 0,
      total,
    };
  };

  const testResults = getTestPassRate();

  return (
    <>
      <TableRow sx={{ '& > *': { borderBottom: 'unset' } }}>
        <TableCell>
          <IconButton size="small" onClick={() => setOpen(!open)}>
            {open ? <KeyboardArrowUp /> : <KeyboardArrowDown />}
          </IconButton>
        </TableCell>
        <TableCell>
          <Chip
            label={execution.status}
            size="small"
            color={getStatusColor(execution.status)}
            icon={getStatusIcon(execution.status)}
          />
        </TableCell>
        <TableCell>
          <Typography variant="body2">{pipeline?.pipeline_name || 'Unknown'}</Typography>
        </TableCell>
        <TableCell>
          <Chip label={execution.trigger_type} size="small" variant="outlined" />
        </TableCell>
        <TableCell>
          {execution.branch_name && (
            <Chip label={execution.branch_name} size="small" />
          )}
        </TableCell>
        <TableCell>
          <Typography variant="body2" noWrap sx={{ maxWidth: 200 }}>
            {execution.commit_hash?.substring(0, 8)}
          </Typography>
        </TableCell>
        <TableCell>
          {execution.started_at && (
            <Typography variant="body2">
              {new Date(execution.started_at).toLocaleString()}
            </Typography>
          )}
        </TableCell>
        <TableCell>{formatDuration(execution.duration_seconds)}</TableCell>
        <TableCell>
          {testResults && (
            <Box display="flex" alignItems="center" gap={1}>
              <LinearProgress
                variant="determinate"
                value={testResults.rate}
                color={testResults.rate === 100 ? 'success' : testResults.rate >= 80 ? 'warning' : 'error'}
                sx={{ width: 60, height: 6, borderRadius: 3 }}
              />
              <Typography variant="caption">
                {testResults.rate.toFixed(0)}%
              </Typography>
            </Box>
          )}
        </TableCell>
      </TableRow>
      <TableRow>
        <TableCell style={{ paddingBottom: 0, paddingTop: 0 }} colSpan={9}>
          <Collapse in={open} timeout="auto" unmountOnExit>
            <Box sx={{ margin: 2 }}>
              <Typography variant="h6" gutterBottom>
                Execution Details
              </Typography>
              
              <Grid container spacing={2}>
                <Grid item xs={12} md={6}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2" color="textSecondary">
                        Commit Information
                      </Typography>
                      <Box mt={1}>
                        <Typography variant="body2">
                          <strong>Hash:</strong> {execution.commit_hash || 'N/A'}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Message:</strong> {execution.commit_message || 'N/A'}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Branch:</strong> {execution.branch_name || 'N/A'}
                        </Typography>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <Card>
                    <CardContent>
                      <Typography variant="subtitle2" color="textSecondary">
                        Timing
                      </Typography>
                      <Box mt={1}>
                        <Typography variant="body2">
                          <strong>Started:</strong> {execution.started_at ? new Date(execution.started_at).toLocaleString() : 'N/A'}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Completed:</strong> {execution.completed_at ? new Date(execution.completed_at).toLocaleString() : 'N/A'}
                        </Typography>
                        <Typography variant="body2">
                          <strong>Duration:</strong> {formatDuration(execution.duration_seconds)}
                        </Typography>
                      </Box>
                    </CardContent>
                  </Card>
                </Grid>
                
                {testResults && (
                  <Grid item xs={12}>
                    <Card>
                      <CardContent>
                        <Typography variant="subtitle2" color="textSecondary">
                          Test Results
                        </Typography>
                        <Box mt={2} display="flex" gap={3}>
                          <Box>
                            <Typography variant="h4" color="primary">
                              {testResults.total}
                            </Typography>
                            <Typography variant="caption" color="textSecondary">
                              Total Tests
                            </Typography>
                          </Box>
                          <Box>
                            <Typography variant="h4" color="success.main">
                              {testResults.passed}
                            </Typography>
                            <Typography variant="caption" color="textSecondary">
                              Passed
                            </Typography>
                          </Box>
                          <Box>
                            <Typography variant="h4" color="error.main">
                              {testResults.failed}
                            </Typography>
                            <Typography variant="caption" color="textSecondary">
                              Failed
                            </Typography>
                          </Box>
                          <Box>
                            <Typography variant="h4">
                              {testResults.rate.toFixed(1)}%
                            </Typography>
                            <Typography variant="caption" color="textSecondary">
                              Pass Rate
                            </Typography>
                          </Box>
                        </Box>
                        
                        <Box mt={2}>
                          <LinearProgress
                            variant="determinate"
                            value={testResults.rate}
                            color={testResults.rate === 100 ? 'success' : testResults.rate >= 80 ? 'warning' : 'error'}
                            sx={{ height: 10, borderRadius: 5 }}
                          />
                        </Box>
                      </CardContent>
                    </Card>
                  </Grid>
                )}
                
                <Grid item xs={12}>
                  <Box display="flex" gap={1}>
                    <Button size="small" startIcon={<Code />}>
                      View Logs
                    </Button>
                    <Button size="small" startIcon={<BugReport />}>
                      View Failed Tests
                    </Button>
                    <Button size="small" startIcon={<Download />}>
                      Download Artifacts
                    </Button>
                  </Box>
                </Grid>
              </Grid>
            </Box>
          </Collapse>
        </TableCell>
      </TableRow>
    </>
  );
};

const ExecutionHistory: React.FC<ExecutionHistoryProps> = ({ executions, pipelines }) => {
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(10);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [pipelineFilter, setPipelineFilter] = useState('all');

  const handleChangePage = (event: unknown, newPage: number) => {
    setPage(newPage);
  };

  const handleChangeRowsPerPage = (event: React.ChangeEvent<HTMLInputElement>) => {
    setRowsPerPage(parseInt(event.target.value, 10));
    setPage(0);
  };

  const filteredExecutions = executions.filter(execution => {
    const pipeline = pipelines.find(p => p.id === execution.pipeline_config_id);
    
    // Status filter
    if (statusFilter !== 'all' && execution.status !== statusFilter) {
      return false;
    }
    
    // Pipeline filter
    if (pipelineFilter !== 'all' && execution.pipeline_config_id !== parseInt(pipelineFilter)) {
      return false;
    }
    
    // Search filter
    if (searchTerm) {
      const searchLower = searchTerm.toLowerCase();
      return (
        pipeline?.pipeline_name.toLowerCase().includes(searchLower) ||
        execution.branch_name?.toLowerCase().includes(searchLower) ||
        execution.commit_message?.toLowerCase().includes(searchLower) ||
        execution.commit_hash?.toLowerCase().includes(searchLower)
      );
    }
    
    return true;
  });

  const sortedExecutions = [...filteredExecutions].sort(
    (a, b) => new Date(b.started_at || '').getTime() - new Date(a.started_at || '').getTime()
  );

  const paginatedExecutions = sortedExecutions.slice(
    page * rowsPerPage,
    page * rowsPerPage + rowsPerPage
  );

  const stats = {
    total: filteredExecutions.length,
    success: filteredExecutions.filter(e => e.status === 'success').length,
    failed: filteredExecutions.filter(e => e.status === 'failed').length,
    running: filteredExecutions.filter(e => e.status === 'running').length,
  };

  return (
    <Box>
      <Box mb={3}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} md={4}>
            <TextField
              fullWidth
              placeholder="Search executions..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <Search />
                  </InputAdornment>
                ),
              }}
            />
          </Grid>
          <Grid item xs={12} md={3}>
            <FormControl fullWidth>
              <InputLabel>Status</InputLabel>
              <Select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                label="Status"
                startAdornment={<FilterList />}
              >
                <MenuItem value="all">All Statuses</MenuItem>
                <MenuItem value="success">Success</MenuItem>
                <MenuItem value="failed">Failed</MenuItem>
                <MenuItem value="running">Running</MenuItem>
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} md={3}>
            <FormControl fullWidth>
              <InputLabel>Pipeline</InputLabel>
              <Select
                value={pipelineFilter}
                onChange={(e) => setPipelineFilter(e.target.value)}
                label="Pipeline"
              >
                <MenuItem value="all">All Pipelines</MenuItem>
                {pipelines.map(pipeline => (
                  <MenuItem key={pipeline.id} value={pipeline.id}>
                    {pipeline.pipeline_name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} md={2}>
            <Box display="flex" gap={1}>
              <Chip label={`${stats.success} Success`} color="success" size="small" />
              <Chip label={`${stats.failed} Failed`} color="error" size="small" />
              {stats.running > 0 && (
                <Chip label={`${stats.running} Running`} color="info" size="small" />
              )}
            </Box>
          </Grid>
        </Grid>
      </Box>

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell />
              <TableCell>Status</TableCell>
              <TableCell>Pipeline</TableCell>
              <TableCell>Trigger</TableCell>
              <TableCell>Branch</TableCell>
              <TableCell>Commit</TableCell>
              <TableCell>Started</TableCell>
              <TableCell>Duration</TableCell>
              <TableCell>Tests</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {paginatedExecutions.map((execution) => (
              <ExecutionRow
                key={execution.id}
                execution={execution}
                pipeline={pipelines.find(p => p.id === execution.pipeline_config_id)}
              />
            ))}
          </TableBody>
        </Table>
        <TablePagination
          rowsPerPageOptions={[5, 10, 25, 50]}
          component="div"
          count={filteredExecutions.length}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={handleChangePage}
          onRowsPerPageChange={handleChangeRowsPerPage}
        />
      </TableContainer>
    </Box>
  );
};

export default ExecutionHistory;