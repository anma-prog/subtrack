/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: "#f3eee6",
        card: "#fffdf8",
        line: "#e3dacb",
        ink: {
          DEFAULT: "#1c1915",
          soft: "#5e574e",
          faint: "#8d867c",
        },
        pine: {
          DEFAULT: "#1f6b4a",
          dark: "#164e36",
          soft: "#e7f3ec",
        },
        clay: {
          DEFAULT: "#c4622d",
          soft: "#f8ebe3",
        },
      },
      fontFamily: {
        sans: ["Manrope", "Segoe UI", "sans-serif"],
        display: ["Fraunces", "Georgia", "serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(28, 25, 21, 0.05), 0 16px 40px rgba(28, 25, 21, 0.06)",
      },
    },
  },
  plugins: [],
}
