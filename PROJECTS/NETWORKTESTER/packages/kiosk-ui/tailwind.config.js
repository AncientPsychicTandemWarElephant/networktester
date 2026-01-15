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
      // SOW-069: Boot loader animations
      animation: {
        shimmer: 'shimmer 2s linear infinite',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '200% 0' },
          '100%': { backgroundPosition: '-200% 0' },
        },
      },
    },
  },
  plugins: [],
};
