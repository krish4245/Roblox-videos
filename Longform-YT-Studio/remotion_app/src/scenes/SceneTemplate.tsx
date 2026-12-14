import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { ArrowRight, Layers, Sparkles, TrendingUp, Zap } from "lucide-react";
import { BgMesh, Entrance, GradeGrainVignette, WordReveal } from "../components/MotionPrimitives";
import { motionRules, palettes, StudioThemeName } from "../theme";

export interface LongformSceneProps {
  sceneType: "hook_card" | "concept_diagram" | "stat_callout" | "vox_quote" | "chapter_divider";
  themeName?: StudioThemeName;
  chapterLabel?: string;
  title: string;
  subtitle?: string;
  bullets?: string[];
  statValue?: number;
  statSuffix?: string;
  statLabel?: string;
  highlightPhrase?: string;
}

export const SceneTemplate: React.FC<LongformSceneProps> = ({
  sceneType = "hook_card",
  themeName = "dark_atelier",
  chapterLabel = "CHAPTER 01",
  title,
  subtitle = "",
  bullets = [],
  statValue = 94,
  statSuffix = "%",
  statLabel = "RETENTION TARGET",
  highlightPhrase = "",
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const palette = palettes[themeName] ?? palettes.dark_atelier;
  const idleFloat = Math.sin(frame / 28) * 6;

  // Continuous slow anti-slideshow camera wrapper (1.0 -> 1.045)
  const camScale = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [1.0, 1.045], {
    easing: motionRules.ease.inOut,
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const statSpring = spring({
    frame: Math.max(0, frame - 10),
    fps,
    config: motionRules.spring.smooth,
  });
  const animatedCount = Math.round(statValue * statSpring);

  return (
    <AbsoluteFill style={{ fontFamily: motionRules.fonts.body, color: palette.text }}>
      <BgMesh palette={palette} />

      <AbsoluteFill
        style={{
          transform: `scale(${camScale})`,
          padding: "78px 110px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {/* Top Tag Pill */}
        <Entrance delay={0} distanceY={20}>
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: "10px 20px",
              borderRadius: 999,
              background: palette.cardBg,
              border: `1px solid ${palette.cardBorder}`,
              color: palette.accent,
              fontFamily: motionRules.fonts.mono,
              fontSize: 22,
              fontWeight: 600,
              letterSpacing: "0.08em",
              marginBottom: 28,
            }}
          >
            <Sparkles size={20} color={palette.accent} />
            <span>{chapterLabel}</span>
          </div>
        </Entrance>

        {sceneType === "chapter_divider" ? (
          <div style={{ maxWidth: 1380 }}>
            <WordReveal
              text={title}
              delay={6}
              staggerFrames={4}
              highlightPhrase={highlightPhrase}
              palette={palette}
              style={{
                fontFamily: motionRules.fonts.serif,
                fontSize: 112,
                lineHeight: 1.05,
                fontWeight: 400,
                letterSpacing: "-0.02em",
              }}
            />
            {subtitle ? (
              <Entrance delay={18} distanceY={24}>
                <p
                  style={{
                    fontSize: 38,
                    color: palette.textDim,
                    marginTop: 30,
                    maxWidth: 1100,
                    lineHeight: 1.4,
                  }}
                >
                  {subtitle}
                </p>
              </Entrance>
            ) : null}
            <Entrance delay={22}>
              <div
                style={{
                  marginTop: 42,
                  height: 6,
                  width: interpolate(frame, [20, 48], [0, 460], {
                    easing: motionRules.ease.out,
                    extrapolateLeft: "clamp",
                    extrapolateRight: "clamp",
                  }),
                  borderRadius: 99,
                  background: `linear-gradient(90deg, ${palette.primary}, ${palette.accent})`,
                }}
              />
            </Entrance>
          </div>
        ) : sceneType === "stat_callout" ? (
          <div style={{ display: "flex", alignItems: "center", gap: 64 }}>
            <Entrance delay={4} style={{ flex: 1 }}>
              <div
                style={{
                  background: palette.cardBg,
                  border: `1.5px solid ${palette.cardBorder}`,
                  borderRadius: 32,
                  padding: "56px 64px",
                  boxShadow: "0 28px 64px rgba(0,0,0,0.34)",
                  transform: `translateY(${idleFloat}px)`,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 14, color: palette.accent, fontSize: 24, fontFamily: motionRules.fonts.mono }}>
                  <TrendingUp size={28} />
                  <span>{statLabel}</span>
                </div>
                <div
                  style={{
                    fontSize: 164,
                    fontWeight: 800,
                    fontFamily: motionRules.fonts.display,
                    lineHeight: 1.0,
                    marginTop: 18,
                    color: palette.primary,
                  }}
                >
                  {animatedCount}
                  {statSuffix}
                </div>
              </div>
            </Entrance>
            <div style={{ flex: 1.3 }}>
              <WordReveal
                text={title}
                delay={8}
                staggerFrames={3}
                highlightPhrase={highlightPhrase}
                palette={palette}
                style={{
                  fontFamily: motionRules.fonts.display,
                  fontSize: 74,
                  fontWeight: 700,
                  lineHeight: 1.15,
                }}
              />
              {subtitle ? (
                <Entrance delay={22}>
                  <p style={{ fontSize: 32, color: palette.textDim, marginTop: 24, lineHeight: 1.45 }}>
                    {subtitle}
                  </p>
                </Entrance>
              ) : null}
            </div>
          </div>
        ) : sceneType === "concept_diagram" ? (
          <div>
            <WordReveal
              text={title}
              delay={4}
              staggerFrames={3}
              highlightPhrase={highlightPhrase}
              palette={palette}
              style={{
                fontFamily: motionRules.fonts.display,
                fontSize: 72,
                fontWeight: 700,
                lineHeight: 1.12,
                marginBottom: 46,
              }}
            />
            <div style={{ display: "flex", alignItems: "stretch", gap: 28 }}>
              {(bullets.length > 0 ? bullets.slice(0, 3) : ["Setup Hook", "Rising Tension", "Payoff"]).map((item, idx) => (
                <React.Fragment key={idx}>
                  <Entrance delay={12 + idx * 6} style={{ flex: 1 }}>
                    <div
                      style={{
                        height: "100%",
                        background: palette.cardBg,
                        border: `1.5px solid ${idx === 1 ? palette.primary : palette.cardBorder}`,
                        borderRadius: 24,
                        padding: "36px 32px",
                        transform: `translateY(${Math.sin((frame + idx * 20) / 26) * 4}px)`,
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: 12, color: palette.accent, fontFamily: motionRules.fonts.mono, fontSize: 22 }}>
                        <Layers size={22} />
                        <span>STEP 0{idx + 1}</span>
                      </div>
                      <div style={{ fontSize: 34, fontWeight: 700, marginTop: 18, lineHeight: 1.3 }}>{item}</div>
                    </div>
                  </Entrance>
                  {idx < Math.min(3, bullets.length || 3) - 1 ? (
                    <Entrance delay={15 + idx * 6} style={{ display: "flex", alignItems: "center" }}>
                      <ArrowRight size={38} color={palette.accent} />
                    </Entrance>
                  ) : null}
                </React.Fragment>
              ))}
            </div>
          </div>
        ) : (
          /* hook_card / vox_quote */
          <div style={{ maxWidth: 1460 }}>
            <WordReveal
              text={title}
              delay={4}
              staggerFrames={3}
              highlightPhrase={highlightPhrase}
              palette={palette}
              style={{
                fontFamily: motionRules.fonts.display,
                fontSize: 88,
                fontWeight: 800,
                lineHeight: 1.1,
                letterSpacing: "-0.02em",
              }}
            />
            {subtitle ? (
              <Entrance delay={18}>
                <div
                  style={{
                    marginTop: 34,
                    padding: "24px 32px",
                    borderRadius: 20,
                    background: palette.cardBg,
                    borderLeft: `6px solid ${palette.primary}`,
                    fontSize: 34,
                    color: palette.textDim,
                    lineHeight: 1.4,
                    display: "flex",
                    alignItems: "center",
                    gap: 18,
                    transform: `translateY(${idleFloat * 0.5}px)`,
                  }}
                >
                  <Zap size={32} color={palette.primary} />
                  <span>{subtitle}</span>
                </div>
              </Entrance>
            ) : null}
          </div>
        )}
      </AbsoluteFill>

      <GradeGrainVignette palette={palette} />
    </AbsoluteFill>
  );
};
