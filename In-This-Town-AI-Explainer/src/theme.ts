import { Easing } from "../../Longform-YT-Studio/remotion_app/node_modules/remotion";

export const theme = {
  paper: "#FAFAF8",
  ink: "#17191C",
  muted: "#73777E",
  faint: "#E6E7E5",
  card: "#FFFFFF",
  accent: "#4C66FF",
  green: "#B8EB73",
  shadow: "0 24px 70px rgba(25, 30, 45, .11)",
  font: "Inter, 'Segoe UI', Arial, sans-serif",
  ease: Easing.bezier(0.16, 1, 0.3, 1),
  spring: { damping: 15, stiffness: 140, mass: 0.72 },
};
