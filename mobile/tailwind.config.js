/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  presets: [require("nativewind/preset")],
  theme: {
    extend: {
      // Healthcare tokens (same values as src/lib/theme.ts)
      colors: {
        brand: { DEFAULT: "#1f7a70", dark: "#13403b" },
        mint: "#dcefea",
        marigold: { DEFAULT: "#e9a23b", ink: "#8a5a00" },
        paper: "#f7f9f9",
        ink: "#13201f",
        muted: "#5d6d6b",
        line: "#e2e8e7",
        surface: "#f3f6f6",
        alert: "#c84b4b",
        warn: "#8a5a00",
      },
    },
  },
  plugins: [],
};
