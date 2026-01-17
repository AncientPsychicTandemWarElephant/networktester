import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Box,
  Grid,
  Typography,
  Switch,
  FormControlLabel,
  FormGroup,
  Slider,
  Alert,
  Autocomplete,
  IconButton,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
} from '@mui/material';
import { Add, Delete, Info } from '@mui/icons-material';
import { Platform, Pipeline, cicdApi } from '../../services/cicdApi';

interface PipelineConfigProps {
  open: boolean;
  onClose: () => void;
  pipeline?: Pipeline | null;
  platforms: Platform[];
  onSave: () => void;
}

const PipelineConfig: React.FC<PipelineConfigProps> = ({
  open,
  onClose,
  pipeline,
  platforms,
  onSave,
}) => {
  const [formData, setFormData] = useState({
    platform_id: 0,
    pipeline_name: '',
    pipeline_id: '',
    project_id: 0,
    trigger_events: [] as string[],
    test_suite_ids: [] as number[],
    parallel_execution: false,
    max_parallel_jobs: 5,
    timeout_minutes: 60,
    active: true,
  });
  
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);

  const triggerEventOptions = [
    'push',
    'pull_request',
    'merge',
    'tag',
    'release',
    'schedule',
    'manual',
    'webhook',
  ];

  useEffect(() => {
    if (pipeline) {
      setFormData({
        platform_id: pipeline.platform_id,
        pipeline_name: pipeline.pipeline_name,
        pipeline_id: pipeline.pipeline_id,
        project_id: pipeline.project_id,
        trigger_events: pipeline.trigger_events,
        test_suite_ids: pipeline.test_suite_ids,
        parallel_execution: pipeline.parallel_execution,
        max_parallel_jobs: pipeline.max_parallel_jobs,
        timeout_minutes: pipeline.timeout_minutes,
        active: pipeline.active,
      });
    } else {
      setFormData({
        platform_id: platforms[0]?.id || 0,
        pipeline_name: '',
        pipeline_id: '',
        project_id: 0,
        trigger_events: ['push', 'pull_request'],
        test_suite_ids: [],
        parallel_execution: false,
        max_parallel_jobs: 5,
        timeout_minutes: 60,
        active: true,
      });
    }
    setErrors({});
  }, [pipeline, platforms]);

  const validateForm = () => {
    const newErrors: Record<string, string> = {};
    
    if (!formData.pipeline_name) {
      newErrors.pipeline_name = 'Pipeline name is required';
    }
    
    if (!formData.pipeline_id) {
      newErrors.pipeline_id = 'Pipeline ID is required';
    }
    
    if (!formData.platform_id) {
      newErrors.platform_id = 'Platform is required';
    }
    
    if (formData.trigger_events.length === 0) {
      newErrors.trigger_events = 'At least one trigger event is required';
    }
    
    if (formData.parallel_execution && formData.max_parallel_jobs < 1) {
      newErrors.max_parallel_jobs = 'Max parallel jobs must be at least 1';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async () => {
    if (!validateForm()) {
      return;
    }
    
    setLoading(true);
    try {
      if (pipeline) {
        // Update existing pipeline
        console.log('Updating pipeline:', formData);
      } else {
        // Create new pipeline
        await cicdApi.createPipeline(formData);
      }
      
      onSave();
      onClose();
    } catch (error) {
      console.error('Failed to save pipeline:', error);
      setErrors({ submit: 'Failed to save pipeline. Please try again.' });
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field: string, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value,
    }));
    
    // Clear error for this field
    if (errors[field]) {
      setErrors(prev => {
        const newErrors = { ...prev };
        delete newErrors[field];
        return newErrors;
      });
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>
        {pipeline ? 'Edit Pipeline Configuration' : 'Create New Pipeline'}
      </DialogTitle>
      
      <DialogContent>
        <Grid container spacing={3} sx={{ mt: 1 }}>
          {errors.submit && (
            <Grid item xs={12}>
              <Alert severity="error">{errors.submit}</Alert>
            </Grid>
          )}
          
          <Grid item xs={12}>
            <FormControl fullWidth error={!!errors.platform_id}>
              <InputLabel>Platform</InputLabel>
              <Select
                value={formData.platform_id}
                onChange={(e) => handleChange('platform_id', e.target.value)}
                label="Platform"
              >
                {platforms.map(platform => (
                  <MenuItem key={platform.id} value={platform.id}>
                    {platform.name} ({platform.platform_type})
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="Pipeline Name"
              value={formData.pipeline_name}
              onChange={(e) => handleChange('pipeline_name', e.target.value)}
              error={!!errors.pipeline_name}
              helperText={errors.pipeline_name}
              required
            />
          </Grid>
          
          <Grid item xs={12} md={6}>
            <TextField
              fullWidth
              label="Pipeline ID"
              value={formData.pipeline_id}
              onChange={(e) => handleChange('pipeline_id', e.target.value)}
              error={!!errors.pipeline_id}
              helperText={errors.pipeline_id || 'Unique identifier for this pipeline'}
              required
            />
          </Grid>
          
          <Grid item xs={12}>
            <Autocomplete
              multiple
              options={triggerEventOptions}
              value={formData.trigger_events}
              onChange={(e, value) => handleChange('trigger_events', value)}
              renderInput={(params) => (
                <TextField
                  {...params}
                  label="Trigger Events"
                  error={!!errors.trigger_events}
                  helperText={errors.trigger_events || 'Select events that will trigger this pipeline'}
                />
              )}
              renderTags={(value, getTagProps) =>
                value.map((option, index) => (
                  <Chip variant="outlined" label={option} {...getTagProps({ index })} />
                ))
              }
            />
          </Grid>
          
          <Grid item xs={12}>
            <Typography variant="subtitle1" gutterBottom>
              Execution Settings
            </Typography>
            <FormGroup>
              <FormControlLabel
                control={
                  <Switch
                    checked={formData.parallel_execution}
                    onChange={(e) => handleChange('parallel_execution', e.target.checked)}
                  />
                }
                label="Enable Parallel Execution"
              />
              
              {formData.parallel_execution && (
                <Box sx={{ mt: 2 }}>
                  <Typography gutterBottom>
                    Max Parallel Jobs: {formData.max_parallel_jobs}
                  </Typography>
                  <Slider
                    value={formData.max_parallel_jobs}
                    onChange={(e, value) => handleChange('max_parallel_jobs', value)}
                    min={1}
                    max={20}
                    marks
                    valueLabelDisplay="auto"
                    error={!!errors.max_parallel_jobs}
                  />
                </Box>
              )}
            </FormGroup>
          </Grid>
          
          <Grid item xs={12}>
            <Typography gutterBottom>
              Timeout (minutes): {formData.timeout_minutes}
            </Typography>
            <Slider
              value={formData.timeout_minutes}
              onChange={(e, value) => handleChange('timeout_minutes', value)}
              min={5}
              max={180}
              step={5}
              marks={[
                { value: 5, label: '5m' },
                { value: 60, label: '1h' },
                { value: 120, label: '2h' },
                { value: 180, label: '3h' },
              ]}
              valueLabelDisplay="auto"
            />
          </Grid>
          
          <Grid item xs={12}>
            <Typography variant="subtitle1" gutterBottom>
              Test Suites
            </Typography>
            <Alert severity="info" icon={<Info />}>
              Configure test suites to run as part of this pipeline
            </Alert>
            <List>
              {formData.test_suite_ids.length === 0 ? (
                <ListItem>
                  <ListItemText
                    primary="No test suites configured"
                    secondary="Add test suites to run during pipeline execution"
                  />
                </ListItem>
              ) : (
                formData.test_suite_ids.map((suiteId, index) => (
                  <ListItem key={index}>
                    <ListItemText primary={`Test Suite ${suiteId}`} />
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        onClick={() => {
                          const newSuites = [...formData.test_suite_ids];
                          newSuites.splice(index, 1);
                          handleChange('test_suite_ids', newSuites);
                        }}
                      >
                        <Delete />
                      </IconButton>
                    </ListItemSecondaryAction>
                  </ListItem>
                ))
              )}
            </List>
            <Button
              startIcon={<Add />}
              onClick={() => {
                // In a real app, this would open a dialog to select test suites
                const newSuites = [...formData.test_suite_ids, formData.test_suite_ids.length + 1];
                handleChange('test_suite_ids', newSuites);
              }}
            >
              Add Test Suite
            </Button>
          </Grid>
          
          <Grid item xs={12}>
            <FormControlLabel
              control={
                <Switch
                  checked={formData.active}
                  onChange={(e) => handleChange('active', e.target.checked)}
                />
              }
              label="Pipeline Active"
            />
          </Grid>
        </Grid>
      </DialogContent>
      
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>
          Cancel
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={loading}
        >
          {loading ? 'Saving...' : pipeline ? 'Update' : 'Create'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default PipelineConfig;