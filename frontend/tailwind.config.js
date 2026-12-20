/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
      colors: {
        ink: "#09131c",
        panel: "#111e29",
        line: "#243542",
        mint: "#8ef0c2",
        muted: "#9aabb7",
      },
      boxShadow: { glow: "0 0 32px rgba(142, 240, 194, 0.13)" },
    },
  },
  plugins: [],
};
