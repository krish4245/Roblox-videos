import { loadFont as loadInter } from "@remotion/google-fonts/Inter";
import { loadFont as loadSpaceGrotesk } from "@remotion/google-fonts/SpaceGrotesk";
import { loadFont as loadJetBrainsMono } from "@remotion/google-fonts/JetBrainsMono";

const inter = loadInter("normal", { weights: ["400", "500", "600", "700"], subsets: ["latin"] });
const spaceGrotesk = loadSpaceGrotesk("normal", { weights: ["600", "700"], subsets: ["latin"] });
const jetBrainsMono = loadJetBrainsMono("normal", { weights: ["400", "600", "700"], subsets: ["latin"] });

/**
 * Single source of truth for Redesign Pass 2 palette & typography.
 * Strict palette: #000000, #0B0B0C, #FFFFFF, #A1A1A6, #FF6A00, #FF9A3D only.
 */
export const PASS2_THEME = {
  colors: {
    black: "#000000",
    surface: "#0B0B0C",
    white: "#FFFFFF",
    secondary: "#A1A1A6",
    orange: "#FF6A00",
    orangeGlow: "#FF9A3D",
    cardBg: "rgba(11, 11, 12, 0.86)",
    cardBorder: "rgba(255, 255, 255, 0.12)",
    activeBorder: "rgba(255, 106, 0, 0.55)",
    activeGlow: "0 0 42px rgba(255, 106, 0, 0.22)",
    subtleGlow: "rgba(255, 106, 0, 0.12)",
  },
  fonts: {
    display: spaceGrotesk.fontFamily,
    body: inter.fontFamily,
    mono: jetBrainsMono.fontFamily,
  },
  spring: {
    entrance: { damping: 14, stiffness: 140, mass: 0.9 },
    morph: { damping: 16, stiffness: 120, mass: 1.0 },
    pop: { damping: 12, stiffness: 190, mass: 0.7 },
  },
  layout: {
    safeMargin: 96,
    stageLeft: 576, // Right two-thirds (8px grid: 72 * 8)
    stageRight: 96,
    stageTop: 96,
    stageBottom: 144,
    cardRadius: 20,
  },
} as const;
