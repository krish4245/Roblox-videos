import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { PASS2_THEME } from "../theme_apple_orange";

const { colors, fonts } = PASS2_THEME;

export interface LiveTitleThumbnailProps {
  alexFrame?: string;
  headlineTop?: string;
  headlineAccent?: string;
  cardNumber?: string;
}

export const LiveTitleThumbnail: React.FC<LiveTitleThumbnailProps> = ({
  alexFrame = "alex_live_title/frame_0120.png",
  headlineTop = "WATCH THE",
  headlineAccent = "TITLE",
  cardNumber = "???",
}) => {
  return (
    <AbsoluteFill
      style={{
        background: "#08080A",
        overflow: "hidden",
        fontFamily: fonts.display,
        color: colors.white,
      }}
    >
      {/* Subtle 5% white micro-grid for depth */}
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(255,255,255,0.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.045) 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />

      {/* Strong #FF6A00 backlight halo behind Alex & the title card for Dark Mode feed pop */}
      <div
        style={{
          position: "absolute",
          left: 120,
          top: 220,
          width: 620,
          height: 620,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(255, 106, 0, 0.34) 0%, rgba(255, 106, 0, 0.08) 45%, transparent 72%)",
          filter: "blur(28px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: 60,
          top: 60,
          width: 780,
          height: 540,
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(255, 106, 0, 0.24) 0%, transparent 65%)",
          filter: "blur(32px)",
        }}
      />

      {/* Soft dark vignette */}
      <AbsoluteFill
        style={{
          background: "radial-gradient(ellipse at 52% 48%, transparent 55%, rgba(0,0,0,0.72) 100%)",
        }}
      />

      {/* RIGHT: 2-element high-CTR focal stack (keeps bottom-right 220x100 timestamp zone empty!) */}
      <div
        style={{
          position: "absolute",
          left: 470,
          right: 136,
          top: 56,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          gap: 28,
        }}
      >
        {/* 1. Giant 3-word curiosity hook */}
        <div
          style={{
            display: "flex",
            flexWrap: "nowrap",
            alignItems: "baseline",
            gap: 18,
            fontSize: 78,
            fontWeight: 700,
            lineHeight: 0.96,
            letterSpacing: "-0.035em",
            textShadow: "0 10px 30px rgba(0,0,0,0.85)",
          }}
        >
          <span>{headlineTop}</span>
          <span
            style={{
              color: colors.orange,
              textShadow: "0 0 36px rgba(255, 106, 0, 0.55)",
            }}
          >
            {headlineAccent}
          </span>
        </div>

        {/* 2. Oversized White YouTube Title Mockup Card (-2.2deg tilt for energy) */}
        <div
          style={{
            width: "106%",
            background: colors.white,
            color: "#08080A",
            borderRadius: 24,
            padding: "30px 36px",
            transform: "rotate(-2.2deg)",
            boxShadow: "0 28px 70px rgba(0, 0, 0, 0.85), 0 0 48px rgba(255, 106, 0, 0.35)",
            border: "4px solid rgba(255, 255, 255, 0.95)",
          }}
        >
          {/* LIVE pill */}
          <div
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: "8px 18px",
              borderRadius: 999,
              background: colors.orange,
              color: colors.white,
              fontFamily: fonts.mono,
              fontSize: 22,
              fontWeight: 700,
              letterSpacing: "0.08em",
              marginBottom: 18,
            }}
          >
            <span
              style={{
                width: 11,
                height: 11,
                borderRadius: "50%",
                background: colors.white,
              }}
            />
            <span>LIVE · AUTO</span>
          </div>

          {/* Oversized mock title */}
          <div
            style={{
              fontSize: 52,
              fontWeight: 700,
              lineHeight: 1.15,
              letterSpacing: "-0.025em",
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: "12px 16px",
            }}
          >
            <span>THIS VIDEO HAS</span>
            <span
              style={{
                display: "inline-block",
                padding: "4px 24px",
                borderRadius: 16,
                background: colors.orange,
                color: colors.white,
                fontFamily: fonts.mono,
                fontSize: 60,
                fontWeight: 700,
                boxShadow: "0 10px 26px rgba(255, 106, 0, 0.45)",
              }}
            >
              {cardNumber}
            </span>
            <span>VIEWS</span>
          </div>

          {/* Clean single-line sub-indicator */}
          <div
            style={{
              marginTop: 18,
              fontFamily: fonts.mono,
              fontSize: 23,
              fontWeight: 700,
              color: "#52525B",
              letterSpacing: "0.03em",
            }}
          >
            0 → ??? · UPDATES ITSELF
          </div>
        </div>
      </div>

      {/* LEFT / BOTTOM-LEFT: Roblox Alex IN FRONT so his pointer stick never gets clipped behind the card */}
      <div
        style={{
          position: "absolute",
          left: -24,
          bottom: -24,
          width: 590,
          height: 550,
          filter: "drop-shadow(0 0 18px rgba(255, 106, 0, 0.55)) drop-shadow(0 18px 34px rgba(0, 0, 0, 0.85))",
        }}
      >
        <Img
          src={staticFile(alexFrame)}
          style={{ width: "100%", height: "100%", objectFit: "contain" }}
        />
      </div>

      {/* 3. Bold curved #FF6A00 arrow cleanly in the top-right margin, zero text overlap */}
      <svg
        width="108"
        height="112"
        viewBox="0 0 108 112"
        style={{
          position: "absolute",
          right: 28,
          top: 28,
          overflow: "visible",
          filter: "drop-shadow(0 6px 18px rgba(255, 106, 0, 0.55))",
        }}
      >
        <path
          d="M 18 104 Q 64 78 68 18"
          fill="none"
          stroke={colors.orange}
          strokeWidth="11"
          strokeLinecap="round"
        />
        <polyline
          points="42,36 68,12 90,42"
          fill="none"
          stroke={colors.orange}
          strokeWidth="11"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </AbsoluteFill>
  );
};
