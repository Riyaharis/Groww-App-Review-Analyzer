/** @type {import('tailwindcss').Config} */
export default {
  content: [
    './index.html',
    './src/**/*.{js,jsx,ts,tsx}',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        groww: {
          green: '#00C805',
          dark: '#0D0D0D',
        },
      },
      fontSize: {
        '8xl': '6rem',
        '9xl': '8rem',
      },
    },
  },
  plugins: [],
}
