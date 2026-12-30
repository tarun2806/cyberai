import type { Config } from "tailwindcss";

const config: Config = {
    content: [
        "./app/**/*.{js,ts,jsx,tsx,mdx}",
        "./pages/**/*.{js,ts,jsx,tsx,mdx}",
        "./components/**/*.{js,ts,jsx,tsx,mdx}",
    ],
    theme: {
        extend: {
            colors: {
                void: "#05070b",
                base: "#080b11",
                raised: "#0c1017",
                panel: "#10151f",
                overlay: "#151b27",
                ink: {
                    50: "#eef2f7",
                    100: "#dbe2ec",
                    200: "#b7c2d2",
                    300: "#a3adbd",
                    400: "#8a97ab",
                    500: "#5d6a7e",
                    600: "#48536a",
                    700: "#3d4859",
                    800: "#2a3342",
                    900: "#1a2230",
                },
                accent: {
                    DEFAULT: "#22d3ee",
                    strong: "#67e8f9",
                    dim: "rgba(34, 211, 238, 0.12)",
                },
                line: "rgba(148, 163, 184, 0.14)",
                "line-strong": "rgba(148, 163, 184, 0.28)",
                "line-subtle": "rgba(148, 163, 184, 0.08)",
                violet: "#818cf8",
                success: "#34d399",
                warning: "#fbbf24",
                danger: "#f87171",
                orange: "#fb923c",
                rose: "#fb7185",
            },
            fontFamily: {
                sans: ["var(--font-inter)", "Inter", "sans-serif"],
                mono: ["var(--font-jetbrains)", "JetBrains Mono", "ui-monospace", "monospace"],
            },
            boxShadow: {
                "panel": "0 1px 0 rgba(255,255,255,0.03) inset, 0 12px 32px -16px rgba(0,0,0,0.6)",
                "overlay": "0 24px 64px -16px rgba(0,0,0,0.75), 0 0 0 1px rgba(0,0,0,0.4)",
                "glow-accent": "0 0 24px rgba(34, 211, 238, 0.15)",
            },
            animation: {
                "fade-in": "fadeIn 0.5s cubic-bezier(0.16,1,0.3,1) forwards",
                "slide-up": "slide-up 0.5s cubic-bezier(0.16,1,0.3,1) forwards",
                "scale-in": "scale-in 0.28s cubic-bezier(0.16,1,0.3,1) forwards",
            },
        },
    },
    plugins: [],
};
export default config;
