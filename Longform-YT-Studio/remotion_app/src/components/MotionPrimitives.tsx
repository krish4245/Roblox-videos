import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { motionRules, PaletteConfig } from "../theme";

export const BgMesh: React.FC<{ palette: PaletteConfig }> = ({ palette }) => {
  const frame = useCurrentFrame();
  const d1 = Math.sin(frame / 55) * 55;
  const d2 = Math.cos(frame / 70) * 45;

  return (
    <AbsoluteFill style={{ background: palette.bg, overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${palette.gridColor} 1px, transparent 1px), linear-gradient(90deg, ${palette.gridColor} 1px, transparent 1px)`,
          backgroundSize: "64px 64px",
          transform: `translate(${Math.sin(frame / 90) * 8}px, ${Math.cos(frame / 90) * 8}px)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 1200,
          height: 1200,
          borderRadius: "50%",
          top: -480,
          left: -260 + d1,
          filter: "blur(64px)",
          background: `radial-gradient(circle, ${palette.primary}38, transparent 62%)`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 960,
          height: 960,
          borderRadius: "50%",
          bottom: -420,
          right: -220 - d2,
          filter: "blur(76px)",
          background: `radial-gradient(circle, ${palette.accent}2A, transparent 64%)`,
        }}
      />
    </AbsoluteFill>
  );
};

export const Entrance: React.FC<{
  delay?: number;
  distanceY?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ delay = 0, distanceY = 34, children, style }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enterP = spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: motionRules.spring.smooth,
  });

  const exitFrames = 10;
  const exitStart = Math.max(delay + 12, durationInFrames - exitFrames);
  const exitP =
    frame >= exitStart
      ? interpolate(frame, [exitStart, durationInFrames], [1, 0], {
          easing: motionRules.ease.in,
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  const opacity = Math.min(enterP, exitP);
  const ty = interpolate(enterP, [0, 1], [distanceY, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const sc = interpolate(enterP, [0, 1], [0.94, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        opacity,
        transform: `translateY(${ty}px) scale(${sc})`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const WordReveal: React.FC<{
  text: string;
  delay?: number;
  staggerFrames?: number;
  highlightPhrase?: string;
  palette: PaletteConfig;
  style?: React.CSSProperties;
}> = ({ text, delay = 4, staggerFrames = 3, highlightPhrase = "", palette, style }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const words = text.split(/\s+/).filter(Boolean);
  const hlLower = highlightPhrase.toLowerCase();

  const exitStart = Math.max(delay + 15, durationInFrames - 10);
  const exitP =
    frame >= exitStart
      ? interpolate(frame, [exitStart, durationInFrames], [1, 0], {
          easing: motionRules.ease.in,
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        columnGap: 18,
        rowGap: 8,
        opacity: exitP,
        ...style,
      }}
    >
      {words.map((word, idx) => {
        const p = spring({
          frame: Math.max(0, frame - delay - idx * staggerFrames),
          fps,
          config: motionRules.spring.snappy,
        });
        const clean = word.toLowerCase().replace(/[^a-z0-9]/g, "");
        const isHighlighted = Boolean(hlLower && clean && hlLower.includes(clean));
        const hlSweep = isHighlighted
          ? interpolate(frame, [delay + idx * staggerFrames + 2, delay + idx * staggerFrames + 14], [0, 100], {
              easing: motionRules.ease.out,
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })
          : 0;

        return (
          <span
            key={`${idx}-${word}`}
            style={{
              display: "inline-block",
              position: "relative",
              opacity: p,
              transform: `translateY(${interpolate(p, [0, 1], [26, 0])}px)`,
              paddingLeft: isHighlighted ? 8 : 0,
              paddingRight: isHighlighted ? 8 : 0,
              color: isHighlighted && palette.isLight ? "#FFFFFF" : undefined,
              backgroundImage: isHighlighted
                ? `linear-gradient(90deg, ${palette.primary}D9 ${hlSweep}%, transparent ${hlSweep}%)`
                : undefined,
              borderRadius: isHighlighted ? 8 : 0,
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

export const GradeGrainVignette: React.FC<{ palette: PaletteConfig }> = ({ palette }) => {
  const frame = useCurrentFrame();
  const grainSeed = (frame % 4) * 37;
  const noiseSvg = encodeURIComponent(
    `<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' seed='${grainSeed}'/></filter><rect width='220' height='220' filter='url(%23n)' opacity='0.45'/></svg>`
  );

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill
        style={{
          backgroundColor: palette.primary,
          mixBlendMode: "soft-light",
          opacity: palette.gradeOpacity,
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: `url("data:image/svg+xml,${noiseSvg}")`,
          opacity: palette.isLight ? 0.045 : 0.06,
          mixBlendMode: "overlay",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, transparent 58%, rgba(0, 0, 0, 0.42) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
