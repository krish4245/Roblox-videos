import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { PASS2_THEME } from "../theme_apple_orange";

const { colors, fonts, spring: sp } = PASS2_THEME;
const easeOutExpo = Easing.bezier(0.16, 1, 0.3, 1);

export const AppleAtmosphere: React.FC<{ glowX?: number; glowY?: number }> = ({
  glowX = 68,
  glowY = 46,
}) => {
  const frame = useCurrentFrame();
  const px = Math.sin(frame / 75) * 24;
  const py = Math.cos(frame / 90) * 18;

  const grainSeed = (frame % 6) * 41;
  const noiseSvg = encodeURIComponent(
    `<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.88' numOctaves='2' seed='${grainSeed}'/></filter><rect width='200' height='200' filter='url(%23n)' opacity='0.55'/></svg>`
  );

  return (
    <AbsoluteFill style={{ background: colors.black, overflow: "hidden", pointerEvents: "none" }}>
      {/* Faint orange radial glow behind the active scene (light parallax) */}
      <div
        style={{
          position: "absolute",
          left: `${glowX}%`,
          top: `${glowY}%`,
          width: 1120,
          height: 1120,
          transform: `translate(calc(-50% + ${px}px), calc(-50% + ${py}px))`,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${colors.subtleGlow} 0%, rgba(255, 154, 61, 0.04) 36%, transparent 66%)`,
          filter: "blur(36px)",
        }}
      />

      {/* Subtle film grain (~4%) */}
      <AbsoluteFill
        style={{
          backgroundImage: `url("data:image/svg+xml,${noiseSvg}")`,
          opacity: 0.04,
          mixBlendMode: "screen",
        }}
      />

      {/* Soft edge vignette */}
      <AbsoluteFill
        style={{
          background: "radial-gradient(ellipse at 54% 48%, transparent 54%, rgba(0, 0, 0, 0.72) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

export const SceneCamera: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const push = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [1.0, 1.045], {
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const parallaxX = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [8, -10], {
    easing: Easing.bezier(0.25, 0.1, 0.25, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        transform: `scale(${push}) translateX(${parallaxX}px)`,
        transformOrigin: "66% 48%",
      }}
    >
      {children}
    </div>
  );
};

export const MotionCard: React.FC<{
  delay?: number;
  active?: boolean;
  dimmed?: boolean;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({ delay = 0, active = false, dimmed = false, children, style }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enter = spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: sp.entrance,
  });

  const exitStart = Math.max(delay + 18, durationInFrames - 14);
  const exit =
    frame >= exitStart
      ? interpolate(frame, [exitStart, durationInFrames], [1, 0], {
          easing: Easing.bezier(0.6, 0, 0.85, 0.3),
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  const baseOpacity = Math.min(enter, exit);
  const focusOpacity = dimmed ? 0.25 : 1.0;
  const ty =
    frame >= exitStart
      ? interpolate(exit, [0, 1], [-18, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : interpolate(enter, [0, 1], [24, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const sc =
    frame >= exitStart
      ? interpolate(exit, [0, 1], [0.97, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : interpolate(enter, [0, 1], [0.96, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <div
      style={{
        opacity: baseOpacity * focusOpacity,
        transform: `translateY(${ty}px) scale(${sc})`,
        background: colors.cardBg,
        border: `1px solid ${active ? colors.activeBorder : colors.cardBorder}`,
        borderRadius: PASS2_THEME.layout.cardRadius,
        boxShadow: active ? colors.activeGlow : "0 20px 56px rgba(0, 0, 0, 0.72)",
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const AnimatedArrowLine: React.FC<{
  startFrame: number;
  durationFrames?: number;
  width?: number;
  active?: boolean;
}> = ({ startFrame, durationFrames = 22, width = 72, active = true }) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [startFrame, startFrame + durationFrames], [0, 1], {
    easing: easeOutExpo,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const pulseCycle = ((frame - startFrame) % 42) / 42;
  const showPulse = active && progress > 0.85;
  const pulseX = 4 + pulseCycle * (width - 12);

  return (
    <svg width={width} height={28} viewBox={`0 0 ${width} 28`} style={{ flexShrink: 0, overflow: "visible" }}>
      <line
        x1={4}
        y1={14}
        x2={width - 10}
        y2={14}
        stroke="rgba(255,255,255,0.16)"
        strokeWidth={2}
        strokeLinecap="round"
      />
      <line
        x1={4}
        y1={14}
        x2={width - 10}
        y2={14}
        stroke={active ? colors.orange : colors.secondary}
        strokeWidth={2.5}
        strokeLinecap="round"
        strokeDasharray={width}
        strokeDashoffset={width * (1 - progress)}
      />
      <polyline
        points={`${width - 16},8 ${width - 8},14 ${width - 16},20`}
        fill="none"
        stroke={active ? colors.orange : colors.secondary}
        strokeWidth={2.5}
        strokeLinecap="round"
        strokeLinejoin="round"
        opacity={progress}
      />
      {showPulse ? (
        <circle
          cx={pulseX}
          cy={14}
          r={4.5}
          fill={colors.orangeGlow}
          style={{ filter: `drop-shadow(0 0 8px ${colors.orange})` }}
        />
      ) : null}
    </svg>
  );
};

export const OdometerCounter: React.FC<{
  value: number;
  flashAtFrame?: number;
  fontSize?: number;
}> = ({ value, flashAtFrame = -999, fontSize = 44 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const popElapsed = frame - flashAtFrame;
  const popP =
    popElapsed >= 0 && popElapsed < 24
      ? spring({ frame: popElapsed, fps, config: sp.pop })
      : 0;
  const popScale =
    popElapsed >= 0 && popElapsed < 20
      ? interpolate(popP, [0, 0.5, 1], [1.0, 1.09, 1.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : 1.0;
  const flashAmount =
    popElapsed >= 0 && popElapsed < 22
      ? interpolate(popElapsed, [0, 5, 22], [0, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
      : 0;

  const formatted = Math.max(0, Math.round(value)).toLocaleString("en-US");
  const digitHeight = Math.round(fontSize * 1.18);

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        fontFamily: fonts.mono,
        fontSize,
        fontWeight: 700,
        lineHeight: `${digitHeight}px`,
        color: flashAmount > 0.25 ? colors.orangeGlow : colors.white,
        transform: `scale(${popScale})`,
        textShadow: flashAmount > 0.1 ? `0 0 24px rgba(255, 106, 0, ${flashAmount * 0.85})` : "none",
      }}
    >
      {formatted.split("").map((ch, idx) => {
        if (ch < "0" || ch > "9") {
          return (
            <span key={`sep-${idx}`} style={{ padding: "0 1px", color: colors.secondary }}>
              {ch}
            </span>
          );
        }
        const digit = Number(ch);
        return (
          <span
            key={`d-${idx}`}
            style={{
              display: "inline-block",
              height: digitHeight,
              overflow: "hidden",
              position: "relative",
              width: Math.round(fontSize * 0.62),
              textAlign: "center",
            }}
          >
            <span
              style={{
                display: "flex",
                flexDirection: "column",
                transform: `translateY(${-digit * digitHeight}px)`,
              }}
            >
              {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
                <span key={n} style={{ height: digitHeight, display: "block" }}>
                  {n}
                </span>
              ))}
            </span>
          </span>
        );
      })}
    </div>
  );
};

export const KineticTermHeader: React.FC<{
  term: string;
  orangePart: string;
  definitionWhite: string;
  definitionOrange: string;
  slamFrame?: number;
}> = ({ term, orangePart, definitionWhite, definitionOrange, slamFrame = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - slamFrame);

  const slamP = spring({ frame: local, fps, config: sp.pop });
  // Hold ~1 second (30 frames), then settle cleanly into compact label
  const settleStart = 32;
  const settleP =
    local >= settleStart
      ? spring({ frame: local - settleStart, fps, config: sp.morph })
      : 0;

  const fontSize = interpolate(settleP, [0, 1], [88, 34], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const translateY = interpolate(settleP, [0, 1], [116, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const defOpacity = interpolate(settleP, [0.35, 1], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const idx = term.indexOf(orangePart);
  const before = idx >= 0 ? term.slice(0, idx) : term;
  const after = idx >= 0 ? term.slice(idx + orangePart.length) : "";

  return (
    <div style={{ marginBottom: 24 }}>
      <div
        style={{
          fontFamily: fonts.display,
          fontSize,
          fontWeight: 800,
          letterSpacing: "-0.03em",
          lineHeight: 1.05,
          opacity: slamP,
          transform: `translateY(${translateY + interpolate(slamP, [0, 1], [24, 0])}px) scale(${interpolate(
            slamP,
            [0, 1],
            [0.92, 1]
          )})`,
          transformOrigin: "left center",
          color: colors.white,
        }}
      >
        {before}
        {idx >= 0 ? <span style={{ color: colors.orange }}>{orangePart}</span> : null}
        {after}
      </div>

      <div
        style={{
          marginTop: 8,
          opacity: defOpacity,
          transform: `translateY(${interpolate(defOpacity, [0, 1], [12, 0])}px)`,
          fontFamily: fonts.body,
          fontSize: 26,
          fontWeight: 500,
          color: colors.white,
          lineHeight: 1.35,
        }}
      >
        {definitionWhite} <span style={{ color: colors.orangeGlow }}>{definitionOrange}</span>
      </div>
    </div>
  );
};

export interface CaptionWord {
  word: string;
  startFrame: number;
  endFrame: number;
  breakAfter?: boolean;
}

export const WordHighlightCaptions: React.FC<{ words: CaptionWord[] }> = ({ words }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (!words.length) return null;

  // Group words into crisp <=6-word lines, never crossing a sentence boundary
  const lines: CaptionWord[][] = [];
  let cur: CaptionWord[] = [];
  for (const w of words) {
    cur.push(w);
    if (cur.length >= 6 || w.breakAfter) {
      lines.push(cur);
      cur = [];
    }
  }
  if (cur.length) lines.push(cur);

  const activeLine =
    lines.find((ln) => frame >= ln[0].startFrame - 2 && frame <= ln[ln.length - 1].endFrame + 8) ?? null;
  if (!activeLine) return null;

  return (
    <div
      style={{
        position: "absolute",
        left: PASS2_THEME.layout.stageLeft,
        right: PASS2_THEME.layout.stageRight,
        bottom: 44,
        display: "flex",
        justifyContent: "flex-start",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "inline-flex",
          flexWrap: "wrap",
          gap: "8px 12px",
          padding: "12px 20px",
          borderRadius: 16,
          background: "rgba(11, 11, 12, 0.84)",
          border: `1px solid ${colors.cardBorder}`,
        }}
      >
        {activeLine.map((w, idx) => {
          const isCurrent = frame >= w.startFrame && frame <= w.endFrame;
          const isPast = frame > w.endFrame;
          const pop = isCurrent
            ? spring({ frame: Math.max(0, frame - w.startFrame), fps, config: sp.pop })
            : 0;
          return (
            <span
              key={`${w.startFrame}-${idx}`}
              style={{
                fontFamily: fonts.display,
                fontSize: 30,
                fontWeight: 700,
                letterSpacing: "-0.015em",
                color: isCurrent ? colors.orange : isPast ? colors.white : colors.secondary,
                transform: isCurrent ? `scale(${1 + 0.06 * pop})` : "scale(1)",
                textShadow: isCurrent ? `0 0 18px rgba(255, 106, 0, 0.5)` : "none",
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
