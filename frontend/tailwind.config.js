/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ringfort: "#d97706",
        fulacht: "#0891b2",
        earthwork: "#7c3aed",
        barrow: "#be185d",
        anomaly: "#dc2626",
      },
    },
  },
  plugins: [],
};
