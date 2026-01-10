// SOW-031: Load Test Constants

// Channel colors for throughput plot
export const CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3B82F6', // blue-500
  'CH 2': '#10B981', // emerald-500
  'CH 3': '#F59E0B', // amber-500
  'CH 4': '#EF4444', // red-500
  'CH 5': '#8B5CF6', // violet-500
};

// Y-axis scale steps for fixed mode
export const THROUGHPUT_Y_STEPS = [100, 250, 500, 750, 1000, 1500, 2000] as const;

// Default Y-axis maximum
export const DEFAULT_THROUGHPUT_Y_MAX = 1000;

// Default time window in seconds
export const THROUGHPUT_WINDOW_SIZE = 60;

// Plot dimensions
export const THROUGHPUT_PLOT_HEIGHT = 280;
export const THROUGHPUT_PLOT_PADDING = { top: 15, right: 45, bottom: 25, left: 45 };
