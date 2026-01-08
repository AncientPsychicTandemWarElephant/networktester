/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        background: '#1a1a2e',
        card: '#16213e',
        'card-border': '#0f3460',
        accent: '#e94560',
        'status-connected': '#22c55e',
        'status-connecting': '#eab308',
        'status-error': '#ef4444',
      },
      minWidth: {
        touch: '60px',
      },
      minHeight: {
        touch: '60px',
      },
    },
  },
  plugins: [],
};
