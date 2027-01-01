/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './otak_aplikasi/templates/**/*.html',
    './templates/**/*.html',
    './otak_aplikasi/templatetags/**/*.py',
    './static/js/**/*.js',
  ],
  safelist: [
    // Kelas posisi dari KontakSosial.POSISI_CLASS (models.py).
    'left-1/2',
    'top-[6%]',
    'top-[28%]',
    'top-[72%]',
    'top-[94%]',
    'left-[88%]',
    'left-[12%]',
  ],
  theme: {
    extend: {
      colors: {
        primary: '#0047AB',
        brand: '#0047AB',
        'brand-dark': '#003380',
        'primary-dark': '#003380',
        accent: '#00697A',
        'accent-bright': '#00B4D8',
        page: '#F6F1E9',
        'background-light': '#F6F1E9',
        surface: '#FFFDF8',
        sand: '#EDE6D8',
        line: '#DED5C6',
        ink: '#0A192F',
        muted: '#475569',
        highlight: '#F2B84B',
        pesantren: '#14532D',
        'background-dark': '#0A192F',
      },
      fontFamily: {
        display: ['Inter', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
      },
      borderRadius: {
        DEFAULT: '0.5rem',
        lg: '0.75rem',
        xl: '1rem',
        '2xl': '1.25rem',
        '3xl': '1.5rem',
        full: '9999px',
      },
      backgroundImage: {
        'geo-pattern':
          "url(\"data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%230047AB' fill-opacity='0.05'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E\")",
        'triangle-pattern':
          "url(\"data:image/svg+xml,%3Csvg width='40' height='40' viewBox='0 0 40 40' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M20 0L40 40H0L20 0Z' fill='%230047AB' fill-opacity='0.03' fill-rule='evenodd'/%3E%3C/svg%3E\")",
      },
      animation: {
        float: 'float 6s ease-in-out infinite',
        'fade-in-up': 'fadeInUp 0.8s ease-out',
        'fade-in': 'fadeIn 0.6s ease-out',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-20px)' },
        },
        fadeInUp: {
          '0%': { opacity: '0', transform: 'translateY(20px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/container-queries'),
  ],
};
