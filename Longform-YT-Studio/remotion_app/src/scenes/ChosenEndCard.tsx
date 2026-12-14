import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export type ChosenEndCardProps = {
  headline?: string;
  subline?: string;
};

export const ChosenEndCard: React.FC<ChosenEndCardProps> = ({
  headline = "THE LEGEND HAS AWAKENED.",
  subline = "END OF PART 1.",
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height, durationInFrames } = useVideoConfig();

  const words = headline.split(" ");
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 18, durationInFrames],
    [1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.in(Easing.cubic),
    }
  );

  // Subtle breathing golden-cyan aura
  const driftX = Math.sin(frame / 42) * 32;
  const driftY = Math.cos(frame / 36) * 20;
  const lineExpand = spring({
    frame: Math.max(0, frame - 18),
    fps,
    config: { damping: 18, stiffness: 90, mass: 0.9 },
  });

  const subProgress = spring({
    frame: Math.max(0, frame - 32),
    fps,
    config: { damping: 20, stiffness: 110, mass: 0.85 },
  });
  const subY = interpolate(subProgress, [0, 1], [28, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const subScale = interpolate(subProgress, [0, 1], [0.94, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: "#04060c", overflow: "hidden", opacity: fadeOut }}>
      {/* Layer 1: Drifting deep radial aurora mesh */}
      <div
        style={{
          position: "absolute",
          inset: -120,
          background: `radial-gradient(circle at ${50 + driftX * 0.08}% ${46 + driftY * 0.08}%, rgba(251, 191, 36, 0.19) 0%, rgba(56, 189, 248, 0.09) 34%, rgba(4, 6, 12, 0.98) 72%)`,
        }}
      />

      {/* Layer 2: Floating golden ember particles */}
      {Array.from({ length: 16 }).map((_, i) => {
        const px = ((i * 137) % 100) + Math.sin(frame / (28 + i * 3)) * 1.6;
        const py = 100 - (((frame * (0.45 + (i % 4) * 0.16) + i * 19) % 115));
        const op = interpolate(py, [0, 15, 85, 100], [0, 0.65, 0.65, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: `${px}%`,
              top: `${py}%`,
              width: i % 3 === 0 ? 6 : 4,
              height: i % 3 === 0 ? 6 : 4,
              borderRadius: 99,
              backgroundColor: i % 2 === 0 ? "#fbbf24" : "#38bdf8",
              boxShadow: i % 2 === 0 ? "0 0 16px #fbbf24" : "0 0 14px #38bdf8",
              opacity: op,
            }}
          />
        );
      })}

      {/* Layer 3: Staggered Kinetic Typography */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: Math.round(width * 0.08) }}>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            gap: 24,
            marginBottom: 28,
          }}
        >
          {words.map((word, idx) => {
            const p = spring({
              frame: Math.max(0, frame - idx * 5 - 4),
              fps,
              config: { damping: 16, stiffness: 135, mass: 0.8 },
            });
            const ty = interpolate(p, [0, 1], [34, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            const sc = interpolate(p, [0, 1], [0.92, 1.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
            const isHeroWord = word.includes("AWAKENED") || word.includes("LEGEND");
            return (
              <span
                key={idx}
                style={{
                  fontFamily: "Inter, Segoe UI, system-ui, sans-serif",
                  fontSize: Math.round(height * 0.068),
                  fontWeight: 800,
                  letterSpacing: "0.08em",
                  color: isHeroWord ? "#fbbf24" : "#f8fafc",
                  textShadow: isHeroWord ? "0 0 36px rgba(251, 191, 36, 0.45)" : "0 6px 26px rgba(0, 0, 0, 0.7)",
                  opacity: p,
                  transform: `translateY(${ty}px) scale(${sc})`,
                  display: "inline-block",
                }}
              >
                {word}
              </span>
            );
          })}
        </div>

        {/* Gold sword-line divider */}
        <div
          style={{
            width: Math.round(420 * lineExpand),
            height: 3,
            background: "linear-gradient(90deg, rgba(56,189,248,0) 0%, #fbbf24 50%, rgba(56,189,248,0) 100%)",
            boxShadow: "0 0 18px rgba(251, 191, 36, 0.65)",
            marginBottom: 26,
          }}
        />

        <div
          style={{
            fontFamily: "Inter, Segoe UI, system-ui, sans-serif",
            fontSize: Math.round(height * 0.028),
            fontWeight: 600,
            letterSpacing: "0.34em",
            color: "#94a3b8",
            opacity: subProgress,
            transform: `translateY(${subY}px) scale(${subScale})`,
          }}
        >
          {subline}
        </div>
      </AbsoluteFill>

      {/* Layer 5: Film vignette */}
      <AbsoluteFill
        style={{
          pointerEvents: "none",
          background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 48%, rgba(0,0,0,0.72) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
