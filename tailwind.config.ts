import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Quorum Design System - "Computational Prestige"
        primary: {
          DEFAULT: "#6C5CE7",
          light: "#C6BFFF",
          dark: "#4029BA",
          container: "#6C5CE7",
        },
        secondary: {
          DEFAULT: "#00D2FF",
          light: "#A5E7FF",
          dark: "#004E60",
        },
        accent: {
          DEFAULT: "#FFAB00",
          light: "#FFB77D",
          dark: "#6E3900",
        },
        success: {
          DEFAULT: "#00C853",
          light: "#69F0AE",
        },
        danger: {
          DEFAULT: "#FF5252",
          light: "#FFB4AB",
        },
        surface: {
          DEFAULT: "#11131D",
          dim: "#0B0D17",
          bright: "#373844",
          container: "#1D1F2A",
          "container-high": "#282934",
          "container-highest": "#32343F",
          "container-low": "#191B26",
          "container-lowest": "#0C0E18",
        },
        "on-surface": {
          DEFAULT: "#E1E1F0",
          variant: "#C8C4D7",
          muted: "#928EA0",
          dim: "#6B6F8D",
        },
        outline: {
          DEFAULT: "#928EA0",
          variant: "#474554",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      fontSize: {
        "display-lg": ["64px", { lineHeight: "1.1", letterSpacing: "-0.04em", fontWeight: "700" }],
        "display-md": ["48px", { lineHeight: "1.15", letterSpacing: "-0.03em", fontWeight: "700" }],
        "display-sm": ["40px", { lineHeight: "1.15", letterSpacing: "-0.03em", fontWeight: "700" }],
        "headline-lg": ["32px", { lineHeight: "1.2", letterSpacing: "-0.02em", fontWeight: "600" }],
        "headline-md": ["24px", { lineHeight: "1.3", letterSpacing: "-0.01em", fontWeight: "600" }],
        "headline-sm": ["20px", { lineHeight: "1.3", letterSpacing: "-0.01em", fontWeight: "600" }],
        "body-lg": ["18px", { lineHeight: "1.6", fontWeight: "400" }],
        "body-md": ["16px", { lineHeight: "1.6", fontWeight: "400" }],
        "body-sm": ["14px", { lineHeight: "1.5", fontWeight: "400" }],
        "label-lg": ["16px", { lineHeight: "1", letterSpacing: "0.02em", fontWeight: "600" }],
        "label-md": ["14px", { lineHeight: "1", letterSpacing: "0.05em", fontWeight: "600" }],
        "label-sm": ["12px", { lineHeight: "1", letterSpacing: "0.02em", fontWeight: "500" }],
      },
      borderRadius: {
        sm: "0.25rem",
        DEFAULT: "0.5rem",
        md: "0.75rem",
        lg: "1rem",
        xl: "1.5rem",
      },
      boxShadow: {
        glow: "0 0 20px rgba(108, 92, 231, 0.2)",
        "glow-lg": "0 0 40px rgba(108, 92, 231, 0.3)",
        "glow-cyan": "0 0 20px rgba(0, 210, 255, 0.2)",
        "glow-amber": "0 0 20px rgba(255, 171, 0, 0.2)",
        glass: "0 8px 32px rgba(0, 0, 0, 0.3)",
      },
      backgroundImage: {
        "gradient-primary": "linear-gradient(135deg, #6C5CE7, #00D2FF)",
        "gradient-primary-hover": "linear-gradient(135deg, #7B6BF0, #1ADBFF)",
        "gradient-mesh": "radial-gradient(at 20% 80%, rgba(108, 92, 231, 0.15) 0%, transparent 50%), radial-gradient(at 80% 20%, rgba(0, 210, 255, 0.1) 0%, transparent 50%), radial-gradient(at 50% 50%, rgba(108, 92, 231, 0.05) 0%, transparent 70%)",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        shimmer: "shimmer 2s linear infinite",
        "float": "float 6s ease-in-out infinite",
        "glow-pulse": "glow-pulse 2s ease-in-out infinite alternate",
      },
      keyframes: {
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-10px)" },
        },
        "glow-pulse": {
          "0%": { boxShadow: "0 0 20px rgba(108, 92, 231, 0.2)" },
          "100%": { boxShadow: "0 0 40px rgba(108, 92, 231, 0.4)" },
        },
      },
    },
  },
  plugins: [],
};
export default config;
