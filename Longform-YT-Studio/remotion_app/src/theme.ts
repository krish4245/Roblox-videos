import { Easing } from "remotion";

export type StudioThemeName = "dark_atelier" | "vox_paper" | "noir_cinema";

export interface PaletteConfig {
  bg: string;
  bgAlt: string;
  primary: string;
  accent: string;
  text: string;
  textDim: string;
  cardBg: string;
  cardBorder: string;
  gridColor: string;
  gradeOpacity: number;
  isLight: boolean;
}

export const palettes: Record<StudioThemeName, PaletteConfig> = {
  dark_atelier: {
    bg: "#090B12",
    bgAlt: "#121626",
    primary: "#7C3AED",
    accent: "#22D3EE",
    text: "#F4F5F8",
    textDim: "#A1A9BE",
    cardBg: "rgba(18, 22, 38, 0.78)",
    cardBorder: "rgba(255, 255, 255, 0.14)",
    gridColor: "rgba(255, 255, 255, 0.04)",
    gradeOpacity: 0.16,
    isLight: false,
  },
  vox_paper: {
    bg: "#F6F1E6",
    bgAlt: "#ECE4D3",
    primary: "#E11D48",
    accent: "#F59E0B",
    text: "#18181B",
    textDim: "#52525B",
    cardBg: "rgba(255, 252, 245, 0.92)",
    cardBorder: "rgba(24, 24, 27, 0.18)",
    gridColor: "rgba(24, 24, 27, 0.055)",
    gradeOpacity: 0.08,
    isLight: true,
  },
  noir_cinema: {
    bg: "#0B090A",
    bgAlt: "#161214",
    primary: "#F59E0B",
    accent: "#EF4444",
    text: "#FAF7F2",
    textDim: "#B8AEA4",
    cardBg: "rgba(22, 18, 20, 0.84)",
    cardBorder: "rgba(250, 247, 242, 0.14)",
    gridColor: "rgba(250, 247, 242, 0.035)",
    gradeOpacity: 0.18,
    isLight: false,
  },
};

export const motionRules = {
  fonts: {
    display: "Space Grotesk, Inter, system-ui, sans-serif",
    serif: "Instrument Serif, Georgia, serif",
    body: "Inter, system-ui, sans-serif",
    mono: "JetBrains Mono, Consolas, monospace",
  },
  ease: {
    out: Easing.bezier(0.16, 1, 0.3, 1),
    inOut: Easing.bezier(0.83, 0, 0.17, 1),
    in: Easing.bezier(0.7, 0, 0.84, 0),
  },
  spring: {
    snappy: { damping: 14, stiffness: 165, mass: 0.6 },
    smooth: { damping: 20, stiffness: 95, mass: 1.0 },
    bouncy: { damping: 11, stiffness: 170, mass: 0.7 },
  },
} as const;
