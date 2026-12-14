import React from "react";
import { AbsoluteFill } from "remotion";
import { PASS2_THEME } from "../theme_apple_orange";

const { fonts } = PASS2_THEME;

export interface LiveSubSunsetThumbnailProps {
  mainNumber?: string;
  subLabel?: string;
}

export const LiveSubSunsetThumbnail: React.FC<LiveSubSunsetThumbnailProps> = ({
  mainNumber = "1M",
  subLabel = "SUBSCRIBERS",
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#000000",
        overflow: "hidden",
        fontFamily: fonts.display,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      {/* Center Stack: Giant White 1M + Red SUBSCRIBERS directly below */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          transform: "translateY(-18px)",
          textAlign: "center",
        }}
      >
        <div
          style={{
            fontSize: 330,
            fontWeight: 700,
            lineHeight: 0.88,
            letterSpacing: "-0.04em",
            color: "#FFFFFF",
          }}
        >
          {mainNumber}
        </div>
        <div
          style={{
            marginTop: 22,
            fontSize: 78,
            fontWeight: 700,
            lineHeight: 1.0,
            letterSpacing: "0.09em",
            color: "#FF1E1E",
          }}
        >
          {subLabel}
        </div>
      </div>

      {/* Bottom-Right Bold Red Arrow pointing straight down toward the video title (clear of YT 0:24 pill) */}
      <svg
        width="124"
        height="156"
        viewBox="0 0 124 156"
        style={{
          position: "absolute",
          right: 138,
          bottom: 22,
          overflow: "visible",
          filter: "drop-shadow(0 0 18px rgba(255, 30, 30, 0.45))",
        }}
      >
        <path
          d="M 42 14 Q 72 52 70 132"
          fill="none"
          stroke="#FF1E1E"
          strokeWidth="15"
          strokeLinecap="round"
        />
        <polyline
          points="40,104 70,138 100,104"
          fill="none"
          stroke="#FF1E1E"
          strokeWidth="15"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </AbsoluteFill>
  );
};
