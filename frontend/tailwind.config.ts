import type { Config } from "tailwindcss";

export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        canvas: "var(--bg-canvas)",
        surface: "var(--bg-surface)",
        elevated: "var(--bg-elevated)",
        hover: "var(--bg-hover)",
        borderSubtle: "var(--border-subtle)",
        accent: {
          DEFAULT: "var(--accent-primary)",
          soft: "var(--accent-soft)",
          pill: "var(--accent-pill)",
          tint: "var(--accent-tint)",
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
