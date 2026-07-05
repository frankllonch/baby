/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        baby: {
          bg:      '#000000',
          surface: '#000000',
          border:  '#ffffff',
          muted:   '#111111',
          text:    '#ffffff',
          dim:     '#999999',
          accent:  '#ffffff',
          green:   '#22c55e',
          amber:   '#f59e0b',
          red:     '#ef4444',
          blue:    '#3b82f6',
        },
      },
      fontFamily: {
        sans: ['"Inter Variable"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"Inter Variable"', 'Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
