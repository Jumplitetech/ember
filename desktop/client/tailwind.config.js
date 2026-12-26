/** @type {import('tailwindcss').Config} */
export default {
  content: ["./src/**/*.{ts,tsx}", "./index.html"],
  theme: {
    extend: {
      fontFamily: { sans: ["Inter", "sans-serif"], display: ["Orbitron", "sans-serif"] },
      colors: { cyan: "#00d4ff", navy: "#0b1020", panel: "#141d38", line: "#2b3a63", ink: "#eaf0ff", dim: "#9fb0d8" },
    },
  },
};
