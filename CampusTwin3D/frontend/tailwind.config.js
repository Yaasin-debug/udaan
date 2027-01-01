/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        campus: {
          bg: "#070d19",
          panel: "#0d1628",
          border: "#1e2d4a",
          accent: "#38bdf8",
        },
      },
    },
  },
  plugins: [],
};
