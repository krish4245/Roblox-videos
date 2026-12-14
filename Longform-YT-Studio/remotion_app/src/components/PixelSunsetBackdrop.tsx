import React, { useLayoutEffect, useRef } from "react";

/**
 * Deterministic 320x180 pixel-art sunset ocean + cozy wooden pier backdrop.
 * Scaled cleanly 6x to 1920x1080 (or 4x to 1280x720) with pixelated crisp edges.
 * Every motion wraps mathematically over `totalFrames` (default 720 = 24.0s @ 30fps).
 */

const W = 320;
const H = 180;
const HORIZON_Y = 112;

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

const SKY_BANDS: Array<{ y: number; rgb: [number, number, number] }> = [
  { y: 0, rgb: [13, 8, 34] },       // Deep space indigo
  { y: 26, rgb: [38, 17, 68] },     // Twilight violet
  { y: 52, rgb: [89, 28, 82] },     // Plum berry
  { y: 74, rgb: [164, 49, 82] },    // Warm sunset rose
  { y: 92, rgb: [228, 92, 42] },    // Tangerine sunset
  { y: 105, rgb: [255, 162, 58] },  // Golden horizon
  { y: 112, rgb: [255, 214, 107] }, // Bright horizon rim
];

const WATER_BANDS: Array<{ y: number; rgb: [number, number, number] }> = [
  { y: 112, rgb: [212, 92, 54] },   // Warm reflected horizon
  { y: 122, rgb: [138, 44, 72] },   // Rose ripple
  { y: 136, rgb: [72, 26, 68] },    // Violet twilight water
  { y: 154, rgb: [34, 18, 54] },    // Deep indigo water
  { y: 180, rgb: [16, 10, 34] },    // Dark foreground water
];

const CLOUDS = [
  { baseX: 28, y: 34, w: 48, h: 9, speed: 1, col: "#72275A", rim: "#D4585A" },
  { baseX: 165, y: 24, w: 62, h: 11, speed: 1, col: "#5D2152", rim: "#BA4458" },
  { baseX: 85, y: 58, w: 54, h: 10, speed: 2, col: "#B33E56", rim: "#FF8B47" },
  { baseX: 235, y: 50, w: 46, h: 8, speed: 2, col: "#9E3554", rim: "#FF7842" },
  { baseX: 12, y: 78, w: 42, h: 7, speed: 1, col: "#E36035", rim: "#FFC15E" },
  { baseX: 258, y: 74, w: 50, h: 8, speed: 1, col: "#D4523A", rim: "#FFB34D" },
];

const STARS = Array.from({ length: 26 }, (_, i) => ({
  x: (i * 53 + 17) % W,
  y: 4 + ((i * 29 + 7) % 44),
  freq: (i % 3) + 1,
  offset: i * 0.85,
  bright: i % 4 === 0,
}));

const FIREFLIES = Array.from({ length: 14 }, (_, i) => ({
  x: 10 + ((i * 23) % 128),
  y: 106 + ((i * 17) % 62),
  rx: 4 + (i % 5),
  ry: 3 + (i % 4),
  fx: (i % 2) + 1,
  fy: ((i + 1) % 3) + 1,
  ph: i * 0.9,
}));

function sampleDitheredBand(
  x: number,
  y: number,
  bands: Array<{ y: number; rgb: [number, number, number] }>
): [number, number, number] {
  for (let i = 0; i < bands.length - 1; i++) {
    const a = bands[i];
    const b = bands[i + 1];
    if (y >= a.y && y <= b.y) {
      const t = (y - a.y) / Math.max(1, b.y - a.y);
      const threshold = (BAYER4[y & 3][x & 3] + 0.5) / 16;
      return t > threshold ? b.rgb : a.rgb;
    }
  }
  return bands[bands.length - 1].rgb;
}

function drawPixelSunset(ctx: CanvasRenderingContext2D, frame: number, totalFrames: number) {
  const u = (frame % totalFrames) / totalFrames;
  const phase = u * Math.PI * 2;

  // 1. Dithered Sunset Sky + Twilight Ocean
  const img = ctx.createImageData(W, H);
  const data = img.data;
  for (let y = 0; y < H; y++) {
    const isSky = y < HORIZON_Y;
    for (let x = 0; x < W; x++) {
      const rgb = isSky
        ? sampleDitheredBand(x, y, SKY_BANDS)
        : sampleDitheredBand(x, y, WATER_BANDS);
      const idx = (y * W + x) * 4;
      data[idx] = rgb[0];
      data[idx + 1] = rgb[1];
      data[idx + 2] = rgb[2];
      data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);

  // 2. Twinkling early evening stars in upper sky
  for (const st of STARS) {
    const pulse = 0.5 + 0.5 * Math.sin(phase * st.freq + st.offset);
    if (pulse > 0.38) {
      ctx.fillStyle = st.bright || pulse > 0.8 ? "#FFF5D6" : "#C5A8E8";
      ctx.fillRect(st.x, st.y, 1, 1);
      if (st.bright && pulse > 0.86) {
        ctx.fillStyle = "rgba(255, 245, 214, 0.5)";
        ctx.fillRect(st.x - 1, st.y, 3, 1);
        ctx.fillRect(st.x, st.y - 1, 1, 3);
      }
    }
  }

  // 3. Large glowing Pixel Sun settling into the open bay (cx = 186, horizon = 112)
  const sunCx = 186;
  const sunCy = 96;
  const sunR = 23 + 0.6 * Math.sin(phase * 2);

  // Warm radial sun halo
  for (let y = Math.max(0, Math.floor(sunCy - 38)); y < HORIZON_Y; y++) {
    for (let x = Math.max(0, sunCx - 42); x < Math.min(W, sunCx + 42); x++) {
      const dx = x - sunCx;
      const dy = y - sunCy;
      const d = Math.sqrt(dx * dx + dy * dy);
      if (d <= sunR) {
        const coreRatio = d / sunR;
        // Sunset atmospheric scanline stripes across lower sun
        if (y > 96 && (y % 4 === 0 || (y > 104 && y % 2 === 0))) {
          ctx.fillStyle = "#FF8633";
        } else if (coreRatio < 0.52) {
          ctx.fillStyle = "#FFF4BD";
        } else if (coreRatio < 0.80) {
          ctx.fillStyle = "#FFD15C";
        } else {
          ctx.fillStyle = "#FF8E3C";
        }
        ctx.fillRect(x, y, 1, 1);
      } else if (d < sunR + 14) {
        const haloT = 1 - (d - sunR) / 14;
        if (haloT > (BAYER4[y & 3][x & 3] + 0.5) / 16) {
          ctx.fillStyle = "rgba(255, 174, 72, 0.38)";
          ctx.fillRect(x, y, 1, 1);
        }
      }
    }
  }

  // 4. Seamless drifting pixel clouds (modulo wrap over 320px)
  for (const cl of CLOUDS) {
    const curX = Math.round((cl.baseX + u * W * cl.speed) % W);
    for (const wrapOffset of [-W, 0, W]) {
      const cx = curX + wrapOffset;
      if (cx + cl.w < 0 || cx > W) continue;
      // Stepped pixel cloud silhouette
      ctx.fillStyle = cl.col;
      ctx.fillRect(cx + 4, cl.y, cl.w - 8, cl.h - 2);
      ctx.fillRect(cx, cl.y + 3, cl.w, cl.h - 4);
      ctx.fillRect(cx + Math.floor(cl.w * 0.2), cl.y - 3, Math.floor(cl.w * 0.5), 4);
      // Warm bottom sunset rim highlight
      ctx.fillStyle = cl.rim;
      ctx.fillRect(cx + 2, cl.y + cl.h - 2, cl.w - 4, 2);
    }
  }

  // 5. Distant pixel birds (2 tiny birds looping horizontally)
  const birdTravel = u * W;
  const flap = Math.sin(phase * 12) > 0;
  for (let b = 0; b < 2; b++) {
    const bx = Math.round((130 + b * 14 + birdTravel) % W);
    const by = Math.round(62 + b * 6 + Math.sin(phase * 4 + b) * 1.5);
    ctx.fillStyle = "#2A1238";
    ctx.fillRect(bx, by, 1, 1);
    if (flap) {
      ctx.fillRect(bx - 1, by - 1, 1, 1);
      ctx.fillRect(bx + 1, by - 1, 1, 1);
    } else {
      ctx.fillRect(bx - 1, by + 1, 1, 1);
      ctx.fillRect(bx + 1, by, 1, 1);
    }
  }

  // 6. Distant Mountain Peaks & Pine Ridge framing the bay (leaving center-right open for sun)
  for (let x = 0; x < W; x++) {
    // Far purple ridge
    let mHeight = 0;
    if (x < 135) {
      mHeight = Math.max(0, Math.round(14 * Math.sin((x / 135) * Math.PI) + 5 * Math.sin(x * 0.09)));
    } else if (x > 258) {
      mHeight = Math.max(0, Math.round(11 * Math.sin(((x - 258) / 62) * Math.PI) + 3 * Math.cos(x * 0.14)));
    }
    if (mHeight > 0) {
      ctx.fillStyle = "#331645";
      ctx.fillRect(x, HORIZON_Y - mHeight, 1, mHeight);
    }

    // Closer dark pine treeline on left & far right
    let treeH = 0;
    if (x < 98) {
      treeH = Math.round(6 + 4 * Math.abs(Math.sin(x * 0.31)) + ((98 - x) / 98) * 7);
    } else if (x > 282) {
      treeH = Math.round(5 + 3 * Math.abs(Math.cos(x * 0.35)) + ((x - 282) / 38) * 5);
    }
    if (treeH > 0) {
      ctx.fillStyle = "#190B2E";
      ctx.fillRect(x, HORIZON_Y - treeH, 1, treeH);
    }
  }

  // 7. Horizon bright glow seam & shimmering pixel sun-path reflections
  ctx.fillStyle = "#FFD86B";
  ctx.fillRect(sunCx - 28, HORIZON_Y, 56, 1);
  ctx.fillStyle = "rgba(255, 166, 68, 0.55)";
  ctx.fillRect(0, HORIZON_Y, W, 1);

  for (let row = 0; row < 54; row++) {
    const wy = HORIZON_Y + 2 + row;
    if (wy >= H) break;
    const spread = Math.max(4, Math.round(28 - row * 0.38));
    const wobble = Math.round(Math.sin(phase * 6 + row * 0.55) * 3.2);
    const barW = Math.max(3, Math.round(spread * (0.65 + 0.35 * Math.cos(phase * 4 + row * 0.8))));
    // Keep foreground dock area clearer on far-left
    if (row % 2 === 0 || row < 14) {
      const alpha = Math.max(0.22, 0.95 - row / 58);
      ctx.fillStyle =
        row < 10
          ? `rgba(255, 224, 128, ${alpha.toFixed(2)})`
          : `rgba(255, 138, 54, ${(alpha * 0.85).toFixed(2)})`;
      ctx.fillRect(sunCx - Math.floor(barW / 2) + wobble, wy, barW, 1);
      // Secondary sparkle shard
      if (row % 3 === 0) {
        const sx = sunCx + Math.round(Math.cos(phase * 4 + row * 1.1) * (spread + 8));
        ctx.fillRect(sx, wy, 3, 1);
      }
    }
  }

  // 8. Foreground Bottom-Left Grassy Bank + Cozy Wooden Pier for Alex to sit on!
  // Pier top deck surface around y = 144 (144 * 6 = 864px vertical) extending x = 0 .. 108
  // Cozy grassy cliff bank on far-left x = 0 .. 52
  for (let x = 0; x < 54; x++) {
    const bankTop = Math.round(145 - (54 - x) * 0.12 + 1.5 * Math.sin(x * 0.25));
    ctx.fillStyle = "#160A26";
    ctx.fillRect(x, bankTop, 1, H - bankTop);
    // Warm sunset rim on top blades of grass
    ctx.fillStyle = "#5C2A4D";
    ctx.fillRect(x, bankTop, 1, 2);
    if (x % 3 === 0) {
      const sway = Math.round(Math.sin(phase * 4 + x * 0.4));
      ctx.fillStyle = "#A34556";
      ctx.fillRect(x + sway, bankTop - 2, 1, 2);
    }
  }

  // Wooden Pier Deck jutting over water (x = 18 .. 86, top y = 144 -> right edge at 516px in 1920w)
  // Pier shadow reflection on water underneath
  ctx.fillStyle = "rgba(10, 6, 22, 0.55)";
  ctx.fillRect(28, 152, 56, 28);

  // Support pilings down into dark water
  for (const px of [36, 58, 78]) {
    ctx.fillStyle = "#2A152E";
    ctx.fillRect(px, 148, 5, 32);
    ctx.fillStyle = "#6E3342"; // Sunset warm right edge on wooden post
    ctx.fillRect(px + 4, 148, 1, 28);
  }

  // Pier horizontal deck planks + warm amber rim on right-facing edge
  ctx.fillStyle = "#3A1C34";
  ctx.fillRect(18, 144, 68, 5);
  ctx.fillStyle = "#612E42";
  ctx.fillRect(18, 144, 68, 2);
  // Warm golden top sunset glaze on planks
  ctx.fillStyle = "#D46A4E";
  ctx.fillRect(22, 144, 64, 1);
  // Individual plank dividers
  ctx.fillStyle = "#1F0D24";
  for (let px = 26; px < 84; px += 7) {
    ctx.fillRect(px, 144, 1, 5);
  }
  // Right end cap highlight facing the setting sun
  ctx.fillStyle = "#FF9F4A";
  ctx.fillRect(85, 144, 1, 4);

  // Small cozy wooden lantern post on the left corner of the pier (x = 34, y = 131..144)
  ctx.fillStyle = "#2E152C";
  ctx.fillRect(34, 130, 3, 14);
  ctx.fillRect(34, 129, 8, 2);
  // Hanging warm lantern pulsing gently with breathing
  const lGlow = 0.65 + 0.35 * Math.sin(phase * 6);
  ctx.fillStyle = lGlow > 0.75 ? "#FFE27A" : "#FFAD4A";
  ctx.fillRect(40, 132, 3, 4);
  ctx.fillStyle = `rgba(255, 194, 88, ${(0.22 * lGlow).toFixed(2)})`;
  ctx.fillRect(38, 130, 7, 8);

  // 9. Floating twilight fireflies near the pier (closed periodic loops)
  for (const ff of FIREFLIES) {
    const fx = Math.round(ff.x + Math.cos(phase * ff.fx + ff.ph) * ff.rx);
    const fy = Math.round(ff.y + Math.sin(phase * ff.fy + ff.ph) * ff.ry);
    const bright = 0.4 + 0.6 * (0.5 + 0.5 * Math.sin(phase * 4 + ff.ph));
    ctx.fillStyle = `rgba(255, 226, 120, ${bright.toFixed(2)})`;
    ctx.fillRect(fx, fy, 1, 1);
  }
}

export interface PixelSunsetBackdropProps {
  frame: number;
  totalFrames: number;
}

export const PixelSunsetBackdrop: React.FC<PixelSunsetBackdropProps> = ({
  frame,
  totalFrames,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    drawPixelSunset(ctx, frame, totalFrames);
  }, [frame, totalFrames]);

  return (
    <canvas
      ref={canvasRef}
      width={W}
      height={H}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        imageRendering: "pixelated",
        display: "block",
      }}
    />
  );
};
