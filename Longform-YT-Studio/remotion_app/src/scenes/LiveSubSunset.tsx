import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { PixelSunsetBackdrop } from "../components/PixelSunsetBackdrop";
import { PASS2_THEME } from "../theme_apple_orange";

const { fonts } = PASS2_THEME;

export interface LiveSubSunsetProps {
  totalFrames?: number;
  fps?: number;
  width?: number;
  height?: number;
  subscriberCount?: number;
  goalCount?: number;
  alexFolder?: string;
}

const LOOP_BEATS = [
  {
    start: 0,
    end: 240,
    tag: "RIGHT NOW",
    lineA: "Sitting at exactly",
    highlight: "33 subscribers",
    lineB: "watching the sunset...",
  },
  {
    start: 240,
    end: 480,
    tag: "WAIT FOR IT",
    lineA: "This video stays",
    highlight: "frozen at 33",
    lineB: "— but look at the title ↑",
  },
  {
    start: 480,
    end: 720,
    tag: "YOU CONTROL IT",
    lineA: "Hit Subscribe & refresh",
    highlight: "33 → 34 live",
    lineB: "Let's reach 1,000,000.",
  },
];

export const LiveSubSunset: React.FC<LiveSubSunsetProps> = ({
  totalFrames = 720,
  width = 1280,
  height = 720,
  subscriberCount = 33,
  goalCount = 1_000_000,
  alexFolder = "alex_sunset_loop",
}) => {
  const rawFrame = useCurrentFrame();
  const frame = ((rawFrame % totalFrames) + totalFrames) % totalFrames;
  const u = frame / totalFrames;
  const phase = u * Math.PI * 2;

  const scale = width / 1920;
  const alexPath = `${alexFolder}/frame_${String(frame).padStart(4, "0")}.png`;

  // Smooth fade-in/out within each 8s beat (240 frames) so beat 3 wraps seamlessly back to beat 1
  const beat =
    LOOP_BEATS.find((b) => frame >= b.start && frame < b.end) ?? LOOP_BEATS[0];
  const localFrame = frame - beat.start;
  const beatDur = beat.end - beat.start;
  const fadeIn = Math.min(1, localFrame / 18);
  const fadeOut = Math.min(1, (beatDur - localFrame) / 18);
  const beatOpacity = Math.min(fadeIn, fadeOut);
  const beatY = (1 - fadeIn) * 8 - (1 - fadeOut) * 6;

  // Periodic gentle HUD pulse & warm sun atmospheric breath
  const pulse = 0.5 + 0.5 * Math.sin(phase * 4);
  const arrowBob = Math.sin(phase * 6) * 5;
  const progressPct = Math.max(0.4, (subscriberCount / goalCount) * 100);

  return (
    <AbsoluteFill
      style={{
        display: "block",
        backgroundColor: "#0D0822",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 1920,
          height: 1080,
          flexShrink: 0,
          transform: `scale(${scale})`,
          transformOrigin: "top left",
          fontFamily: fonts.display,
          color: "#FFFFFF",
        }}
      >
        {/* 1. Crisp 320x180 -> 1920x1080 seamless Pixel-Art Sunset World */}
        <PixelSunsetBackdrop frame={frame} totalFrames={totalFrames} />

        {/* Subtle warm atmospheric horizon bloom */}
        <div
          style={{
            position: "absolute",
            left: "44%",
            top: "30%",
            width: 780,
            height: 480,
            borderRadius: "50%",
            background:
              "radial-gradient(circle, rgba(255, 168, 72, 0.24) 0%, rgba(255, 106, 0, 0.08) 45%, transparent 72%)",
            pointerEvents: "none",
          }}
        />

        {/* Soft edge vignette */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            background:
              "radial-gradient(ellipse at 54% 52%, transparent 56%, rgba(8, 5, 22, 0.45) 100%)",
            pointerEvents: "none",
          }}
        />

        {/* 2. Seated 3D Alex chilling squarely on the bottom-left wooden pier */}
        <div
          style={{
            position: "absolute",
            left: 162,
            bottom: 50,
            width: 560,
            height: 520,
            filter:
              "drop-shadow(0 0 18px rgba(255, 132, 46, 0.34)) drop-shadow(0 16px 24px rgba(10, 5, 24, 0.72))",
          }}
        >
          <Img
            src={staticFile(alexPath)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "contain",
            }}
          />
        </div>

        {/* 3. Pixel-bordered Retro-Modern Live Subscriber HUD in Upper-Right Sky (clear of the sun!) */}
        <div
          style={{
            position: "absolute",
            right: 86,
            top: 64,
            width: 650,
            background: "rgba(16, 9, 36, 0.84)",
            backdropFilter: "blur(10px)",
            border: "3px solid rgba(255, 168, 88, 0.58)",
            boxShadow:
              "0 24px 60px rgba(8, 4, 24, 0.58), inset 0 0 0 2px rgba(255, 255, 255, 0.08)",
            borderRadius: 16,
            padding: "24px 30px",
          }}
        >
          {/* Top badge row */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              marginBottom: 16,
            }}
          >
            <div
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 10,
                padding: "6px 14px",
                borderRadius: 999,
                background: "rgba(255, 106, 0, 0.18)",
                border: "1.5px solid rgba(255, 154, 61, 0.65)",
                fontFamily: fonts.mono,
                fontSize: 18,
                fontWeight: 700,
                letterSpacing: "0.08em",
                color: "#FFD166",
              }}
            >
              <span
                style={{
                  width: 10,
                  height: 10,
                  borderRadius: "50%",
                  background: "#FF6A00",
                  boxShadow: `0 0 ${8 + pulse * 10}px #FF9A3D`,
                }}
              />
              <span>TITLE UPDATES LIVE</span>
            </div>

            <div
              style={{
                fontFamily: fonts.mono,
                fontSize: 18,
                fontWeight: 600,
                color: "#F3D3C8",
                letterSpacing: "0.04em",
              }}
            >
              GOAL: 1,000,000
            </div>
          </div>

          {/* Main 33 / 1M readout */}
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              gap: 18,
              marginBottom: 16,
            }}
          >
            <span
              style={{
                fontFamily: fonts.mono,
                fontSize: 96,
                fontWeight: 700,
                lineHeight: 0.95,
                letterSpacing: "-0.04em",
                color: "#FFD166",
                textShadow: "0 0 32px rgba(255, 148, 56, 0.55)",
              }}
            >
              {subscriberCount.toLocaleString("en-US")}
            </span>
            <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
              <span
                style={{
                  fontSize: 34,
                  fontWeight: 700,
                  letterSpacing: "-0.02em",
                  color: "#FFFFFF",
                }}
              >
                SUBSCRIBERS
              </span>
              <span
                style={{
                  fontFamily: fonts.mono,
                  fontSize: 18,
                  color: "#E3B8C8",
                }}
              >
                captured in video · title tracks live
              </span>
            </div>
          </div>

          {/* Pixel-styled horizon progress bar */}
          <div
            style={{
              width: "100%",
              height: 14,
              borderRadius: 999,
              background: "rgba(255, 255, 255, 0.12)",
              overflow: "hidden",
              marginBottom: 20,
              border: "1px solid rgba(255, 255, 255, 0.15)",
            }}
          >
            <div
              style={{
                width: `${Math.max(2.2, progressPct)}%`,
                height: "100%",
                borderRadius: 999,
                background: "linear-gradient(90deg, #FF6A00, #FFD166)",
                boxShadow: "0 0 16px rgba(255, 168, 72, 0.8)",
              }}
            />
          </div>

          {/* Seamless 3-beat minimal sunset text loop */}
          <div
            style={{
              minHeight: 74,
              opacity: beatOpacity,
              transform: `translateY(${beatY}px)`,
              borderTop: "1px solid rgba(255, 255, 255, 0.14)",
              paddingTop: 16,
              display: "flex",
              flexDirection: "column",
              gap: 6,
            }}
          >
            <div
              style={{
                fontFamily: fonts.mono,
                fontSize: 16,
                fontWeight: 700,
                letterSpacing: "0.1em",
                color: "#FF9A3D",
              }}
            >
              {beat.tag}
            </div>
            <div
              style={{
                fontSize: 28,
                fontWeight: 600,
                lineHeight: 1.25,
                color: "#FFFFFF",
              }}
            >
              <span>{beat.lineA} </span>
              <span style={{ color: "#FFD166", fontWeight: 700 }}>
                {beat.highlight}
              </span>{" "}
              <span style={{ color: "#F5D9DE" }}>{beat.lineB}</span>
            </div>
          </div>
        </div>

        {/* 4. Subtle bobbing top-left/top-right cue pointing UP toward YouTube video title */}
        <div
          style={{
            position: "absolute",
            left: 112,
            top: 76 + arrowBob * 0.5,
            display: "inline-flex",
            alignItems: "center",
            gap: 12,
            padding: "10px 20px",
            borderRadius: 999,
            background: "rgba(18, 10, 38, 0.68)",
            border: "1.5px solid rgba(255, 210, 107, 0.45)",
            fontFamily: fonts.mono,
            fontSize: 20,
            fontWeight: 700,
            color: "#FFE394",
          }}
        >
          <span>↑ CHECK THE TITLE ABOVE</span>
        </div>
      </div>
    </AbsoluteFill>
  );
};
