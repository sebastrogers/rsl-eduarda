/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0a0a14",
        surface: "#12121f",
        border: "#1e1e35",
        muted: "#6b7280",
      },
    },
  },
  plugins: [],
}
