/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        background: 'var(--color-background)',
        card: 'var(--color-card)',
        'card-border': 'var(--color-card-border)',
        accent: 'var(--color-accent)',
        'status-connected': '#22c55e',
        'status-connecting': '#eab308',
        'status-error': '#ef4444',
      },
      textColor: {
        DEFAULT: 'var(--color-text)',
        secondary: 'var(--color-text-secondary)',
      },
      minWidth: {
        touch: '60px',
      },
      minHeight: {
        touch: '60px',
      },
      // SOW-069: Boot loader animations and timeline event status
      animation: {
        shimmer: 'shimmer 2s linear infinite',
        'pulse-active': 'pulse-active 1.5s ease-in-out infinite',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '200% 0' },
          '100%': { backgroundPosition: '-200% 0' },
        },
        // SOW-069: Pulsing animation for active event marker
        'pulse-active': {
          '0%, 100%': { transform: 'scale(1)', opacity: '1' },
          '50%': { transform: 'scale(1.15)', opacity: '0.85' },
        },
      },
    },
  },
  plugins: [],
};
