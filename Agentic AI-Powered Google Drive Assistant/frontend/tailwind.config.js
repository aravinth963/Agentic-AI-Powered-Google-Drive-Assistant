/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#0C0D12",
        panel: "#13141B",
        card: "#191B24",
        elevated: "#20232F",
        borderDark: "#272A38",
        accent: "#6E56CF",
        accentHover: "#7C66DC",
      },
    },
  },
  plugins: [],
};
