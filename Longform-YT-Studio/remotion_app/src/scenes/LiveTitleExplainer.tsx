import React from "react";
import {
  AbsoluteFill,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { TransitionSeries, springTiming } from "@remotion/transitions";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import {
  AnimatedArrowLine,
  AppleAtmosphere,
  CaptionWord,
  KineticTermHeader,
  MotionCard,
  OdometerCounter,
  SceneCamera,
  WordHighlightCaptions,
} from "../components/AppleMotionPrimitives";
import { PASS2_THEME } from "../theme_apple_orange";

const { colors, fonts, spring: sp, layout } = PASS2_THEME;

export interface Pass2SceneMeta {
  index: number;
  scene_id: string;
  title: string;
  start_sec: number;
  duration_sec: number;
  frames: number;
  alex_range: [number, number];
}

export interface LiveTitleExplainerProps {
  scenes: Pass2SceneMeta[];
  allWords: CaptionWord[];
  totalFrames: number;
  transitionFrames: number;
  fps: number;
  width: number;
  height: number;
  showAlex?: boolean;
  alexFolder?: string;
}

const StageFrame: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill>
    <SceneCamera>
      <div
        style={{
          position: "absolute",
          left: layout.stageLeft,
          right: layout.stageRight,
          top: layout.stageTop,
          bottom: layout.stageBottom,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
        }}
      >
        {children}
      </div>
    </SceneCamera>
  </AbsoluteFill>
);

const Eyebrow: React.FC<{ label: string; delay?: number }> = ({ label, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: Math.max(0, frame - delay), fps, config: sp.entrance });
  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 10,
        marginBottom: 16,
        opacity: p,
        transform: `translateY(${interpolate(p, [0, 1], [16, 0])}px)`,
        fontFamily: fonts.mono,
        fontSize: 18,
        fontWeight: 600,
        letterSpacing: "0.10em",
        color: colors.orange,
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: "50%",
          background: colors.orange,
          boxShadow: `0 0 12px ${colors.orange}`,
        }}
      />
      <span>{label}</span>
    </div>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 01 — HOOK (Zero Jargon, Layout Morph + Odometer Roll)                */
/* -------------------------------------------------------------------------- */
const Scene01Hook: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Exact word-synced phases:
  // play=102f (1 view), like=126f (1 like), rewrites=268f (scales up)
  const hasView = frame >= 102;
  const hasLike = frame >= 126;
  const isScaled = frame >= 268;

  const morphP = spring({ frame: Math.max(0, frame - 102), fps, config: sp.morph });
  const scaleP = spring({ frame: Math.max(0, frame - 268), fps, config: sp.entrance });

  const views = isScaled ? Math.round(1 + 14819 * scaleP) : hasView ? 1 : 0;
  const likes = isScaled ? Math.round(1 + 1239 * scaleP) : hasLike ? 1 : 0;
  const viewWord = views === 1 ? "view" : "views";
  const likeWord = likes === 1 ? "like" : "likes";

  const cardPad = interpolate(morphP, [0, 1], [32, 40], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <StageFrame>
      {/* Element 1: Minimal Apple Keynote Headline */}
      <Eyebrow label="01 · LIVE TITLE" delay={0} />
      <MotionCard delay={4} active={false} style={{ background: "transparent", border: "none", boxShadow: "none", padding: 0, marginBottom: 28 }}>
        <div
          style={{
            fontFamily: fonts.display,
            fontSize: 64,
            fontWeight: 700,
            lineHeight: 1.04,
            letterSpacing: "-0.03em",
            color: colors.white,
          }}
        >
          This title <span style={{ color: colors.orange }}>rewrites</span> itself.
        </div>
      </MotionCard>

      {/* Element 2: Continuously Morphing Live Title Card with Odometer */}
      <MotionCard delay={10} active={hasView} style={{ padding: cardPad, marginBottom: 24 }}>
        <div
          style={{
            fontFamily: fonts.mono,
            fontSize: 16,
            letterSpacing: "0.08em",
            color: colors.secondary,
            marginBottom: 14,
          }}
        >
          VIDEO TITLE · LIVE
        </div>

        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "8px 14px",
            fontFamily: fonts.display,
            fontSize: 40,
            fontWeight: 700,
            color: colors.white,
          }}
        >
          <span>This video has</span>
          <OdometerCounter value={views} flashAtFrame={isScaled ? 268 : 102} fontSize={42} />
          <span style={{ color: colors.orange }}>{viewWord}</span>
          <span>and</span>
          <OdometerCounter value={likes} flashAtFrame={isScaled ? 268 : 126} fontSize={42} />
          <span style={{ color: colors.orange }}>{likeWord}</span>
        </div>
      </MotionCard>

      {/* Element 3: Plain Status Strip (dims until active) */}
      <MotionCard
        delay={16}
        active={isScaled}
        dimmed={!hasView}
        style={{
          padding: "20px 28px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <span style={{ fontFamily: fonts.body, fontSize: 24, color: colors.secondary }}>
          {isScaled
            ? "Updated automatically for everyone watching."
            : hasLike
              ? "Someone hit play and tapped like."
              : hasView
                ? "Someone just hit play."
                : "Waiting for the next viewer."}
        </span>
        <span
          style={{
            fontFamily: fonts.mono,
            fontSize: 17,
            fontWeight: 700,
            color: hasView ? colors.orange : colors.secondary,
          }}
        >
          {isScaled ? "SYNCED" : hasLike ? "+1 LIKE" : hasView ? "+1 VIEW" : "IDLE"}
        </span>
      </MotionCard>
    </StageFrame>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 02 — RESTAURANT ANALOGY -> API & OAUTH KINETIC REVEALS               */
/* -------------------------------------------------------------------------- */
const Scene02RestaurantApi: React.FC = () => {
  const frame = useCurrentFrame();
  // Narration breakdown (~16.3s = 489f):
  // 0..110f: "Think of YouTube like a busy restaurant."
  // 110..210f: "The kitchen holds your live view and like counts." -> Focus on Kitchen
  // 210..335f: "A tiny waiter runs between your screen and the kitchen..." -> Focus on Waiter
  // 335..489f: "We call that waiter an API, and our VIP kitchen pass is OAuth." -> Kinetic API + OAuth definitions
  const isKineticPhase = frame >= 325;
  const focusKitchen = frame >= 100 && frame < 205;
  const focusWaiter = frame >= 205 && frame < 325;

  if (isKineticPhase) {
    const showOauth = frame >= 400;
    return (
      <StageFrame>
        <KineticTermHeader
          term="API"
          orangePart="PI"
          definitionWhite="The waiter carrying notes between your program and"
          definitionOrange="YouTube."
          slamFrame={325}
        />

        <MotionCard
          delay={395}
          active={showOauth}
          dimmed={!showOauth}
          style={{ padding: "28px 32px", marginTop: 8 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 20, fontWeight: 700, color: colors.orange, marginBottom: 8 }}>
            OAuth
          </div>
          <div style={{ fontFamily: fonts.body, fontSize: 26, color: colors.white, lineHeight: 1.4 }}>
            Our <span style={{ color: colors.orangeGlow }}>VIP kitchen pass</span> proving we own the video.
          </div>
        </MotionCard>
      </StageFrame>
    );
  }

  return (
    <StageFrame>
      <Eyebrow label="02 · THE RESTAURANT ANALOGY" delay={0} />
      <MotionCard delay={5} style={{ background: "transparent", border: "none", boxShadow: "none", padding: 0, marginBottom: 32 }}>
        <div
          style={{
            fontFamily: fonts.display,
            fontSize: 52,
            fontWeight: 700,
            letterSpacing: "-0.025em",
            color: colors.white,
          }}
        >
          How the <span style={{ color: colors.orange }}>kitchen</span> talks to your screen.
        </div>
      </MotionCard>

      {/* Max 3 cards connected by self-drawing arrows */}
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        <MotionCard
          delay={12}
          active={!focusKitchen && !focusWaiter}
          dimmed={focusKitchen || focusWaiter}
          style={{ flex: 1, padding: "28px 24px", minHeight: 220 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.orange, marginBottom: 12 }}>01 · SCREEN</div>
          <div style={{ fontFamily: fonts.display, fontSize: 28, fontWeight: 700, marginBottom: 10 }}>Our Program</div>
          <div style={{ fontSize: 20, color: colors.secondary, lineHeight: 1.4 }}>Asks for the latest counts.</div>
        </MotionCard>

        <AnimatedArrowLine startFrame={26} width={56} active={focusWaiter} />

        <MotionCard
          delay={19}
          active={focusWaiter}
          dimmed={focusKitchen}
          style={{ flex: 1, padding: "28px 24px", minHeight: 220 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.orange, marginBottom: 12 }}>02 · WAITER</div>
          <div style={{ fontFamily: fonts.display, fontSize: 28, fontWeight: 700, marginBottom: 10 }}>Messenger</div>
          <div style={{ fontSize: 20, color: colors.secondary, lineHeight: 1.4 }}>Carries short notes back and forth.</div>
        </MotionCard>

        <AnimatedArrowLine startFrame={38} width={56} active={focusKitchen || focusWaiter} />

        <MotionCard
          delay={26}
          active={focusKitchen}
          dimmed={focusWaiter}
          style={{ flex: 1, padding: "28px 24px", minHeight: 220 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.orange, marginBottom: 12 }}>03 · KITCHEN</div>
          <div style={{ fontFamily: fonts.display, fontSize: 28, fontWeight: 700, marginBottom: 10 }}>YouTube</div>
          <div style={{ fontSize: 20, color: colors.secondary, lineHeight: 1.4 }}>Holds your view and like counts.</div>
        </MotionCard>
      </div>
    </StageFrame>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 03 — POLLING & WRITING THE MENU                                      */
/* -------------------------------------------------------------------------- */
const Scene03PollingMenu: React.FC = () => {
  const frame = useCurrentFrame();
  // 0..145f: everyday bell metaphor; 145f+: Polling slams & settles; 245f+: focus shifts to writing the menu
  const showPollingTerm = frame >= 145;
  const focusMenu = frame >= 245;

  return (
    <StageFrame>
      {showPollingTerm ? (
        <KineticTermHeader
          term="Polling"
          orangePart="Poll"
          definitionWhite="Ringing the waiter's bell every minute to check for"
          definitionOrange="new counts."
          slamFrame={145}
        />
      ) : (
        <>
          <Eyebrow label="03 · CHECKING EVERY MINUTE" delay={0} />
          <MotionCard delay={4} style={{ background: "transparent", border: "none", boxShadow: "none", padding: 0, marginBottom: 24 }}>
            <div style={{ fontFamily: fonts.display, fontSize: 52, fontWeight: 700, letterSpacing: "-0.025em" }}>
              Ringing the <span style={{ color: colors.orange }}>bell</span> every minute.
            </div>
          </MotionCard>
        </>
      )}

      <div style={{ display: "flex", alignItems: "center", gap: 24, marginTop: 12 }}>
        {/* Left Card: The Bell */}
        <MotionCard
          delay={12}
          active={!focusMenu}
          dimmed={focusMenu}
          style={{ flex: 1, padding: "32px 28px", minHeight: 230 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 17, color: colors.orange, marginBottom: 14 }}>
            STEP 01 · RING BELL
          </div>
          <div style={{ fontFamily: fonts.display, fontSize: 32, fontWeight: 700, marginBottom: 12 }}>
            Every 60 Seconds
          </div>
          <div style={{ fontFamily: fonts.mono, fontSize: 19, color: colors.secondary }}>
            GET videos.list
          </div>
        </MotionCard>

        <AnimatedArrowLine startFrame={32} width={76} active={true} />

        {/* Right Card: Morphs into Updated Menu Title */}
        <MotionCard
          delay={19}
          active={focusMenu}
          dimmed={!focusMenu}
          style={{ flex: 1.2, padding: "32px 28px", minHeight: 230 }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 17, color: colors.orange, marginBottom: 14 }}>
            STEP 02 · UPDATE MENU
          </div>
          <div style={{ fontFamily: fonts.display, fontSize: 30, fontWeight: 700, marginBottom: 12 }}>
            {focusMenu ? "This video has 1 view and 1 like" : "Waiting for a change..."}
          </div>
          <div style={{ fontFamily: fonts.mono, fontSize: 19, color: colors.secondary }}>
            {focusMenu ? "PUT videos.update (only on change)" : "Menu stays untouched"}
          </div>
        </MotionCard>
      </div>
    </StageFrame>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 04 — QUOTA ANALOGY (1 vs 50)                                         */
/* -------------------------------------------------------------------------- */
const Scene04Quota: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const showQuotaTerm = frame >= 120;
  const focusWrite = frame >= 210;
  const barP = spring({ frame: Math.max(0, frame - 85), fps, config: sp.morph });

  return (
    <StageFrame>
      {showQuotaTerm ? (
        <KineticTermHeader
          term="Quota"
          orangePart="Quo"
          definitionWhite="Your daily allowance of questions before"
          definitionOrange="midnight."
          slamFrame={120}
        />
      ) : (
        <>
          <Eyebrow label="04 · DAILY ALLOWANCE" delay={0} />
          <MotionCard delay={4} style={{ background: "transparent", border: "none", boxShadow: "none", padding: 0, marginBottom: 24 }}>
            <div style={{ fontFamily: fonts.display, fontSize: 52, fontWeight: 700, letterSpacing: "-0.025em" }}>
              Why not ask <span style={{ color: colors.orange }}>every second</span>?
            </div>
          </MotionCard>
        </>
      )}

      <div style={{ display: "flex", gap: 24, marginTop: 8, marginBottom: 20 }}>
        <MotionCard
          delay={12}
          active={!focusWrite}
          dimmed={focusWrite}
          style={{ flex: 1, padding: "28px 30px" }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 17, color: colors.secondary, marginBottom: 10 }}>
            JUST ASKING · videos.list
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
            <OdometerCounter value={1} flashAtFrame={75} fontSize={60} />
            <span style={{ fontFamily: fonts.display, fontSize: 26, color: colors.secondary }}>unit</span>
          </div>
        </MotionCard>

        <MotionCard
          delay={19}
          active={focusWrite}
          dimmed={!focusWrite}
          style={{ flex: 1, padding: "28px 30px" }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 17, color: colors.orange, marginBottom: 10 }}>
            CHANGING TITLE · videos.update
          </div>
          <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
            <OdometerCounter value={50} flashAtFrame={210} fontSize={60} />
            <span style={{ fontFamily: fonts.display, fontSize: 26, color: colors.orangeGlow }}>units (50× cost)</span>
          </div>
        </MotionCard>
      </div>

      {/* Element 3: Daily Allowance Bar */}
      <MotionCard delay={58} active={focusWrite} style={{ padding: "24px 30px" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            gap: 24,
            marginBottom: 14,
          }}
        >
          <span style={{ fontFamily: fonts.display, fontSize: 24, fontWeight: 600 }}>
            Only rewrite the menu when counts <span style={{ color: colors.orange }}>actually move</span>.
          </span>
          <span style={{ fontFamily: fonts.mono, fontSize: 17, color: colors.secondary, whiteSpace: "nowrap" }}>
            10,000 / DAY
          </span>
        </div>
        <div style={{ height: 12, borderRadius: 999, background: "rgba(255,255,255,0.10)", overflow: "hidden" }}>
          <div
            style={{
              height: "100%",
              width: `${Math.round(barP * 82)}%`,
              borderRadius: 999,
              background: `linear-gradient(90deg, ${colors.orange}, ${colors.orangeGlow})`,
            }}
          />
        </div>
      </MotionCard>
    </StageFrame>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 05 — HONEST DELAY                                                    */
/* -------------------------------------------------------------------------- */
const Scene05Delay: React.FC = () => {
  const frame = useCurrentFrame();
  const focusMinute = frame >= 180;

  return (
    <StageFrame>
      <Eyebrow label="05 · HONEST TIMING" delay={0} />
      <MotionCard delay={4} style={{ background: "transparent", border: "none", boxShadow: "none", padding: 0, marginBottom: 32 }}>
        <div
          style={{
            fontFamily: fonts.display,
            fontSize: 54,
            fontWeight: 700,
            lineHeight: 1.08,
            letterSpacing: "-0.025em",
          }}
        >
          Updates within a <span style={{ color: colors.orange }}>minute</span>, not the exact second.
        </div>
      </MotionCard>

      {/* Max 3 elements: 2 focused steps + self-drawing connector */}
      <div style={{ display: "flex", alignItems: "center", gap: 20, marginBottom: 24 }}>
        <MotionCard
          delay={12}
          active={!focusMinute}
          dimmed={focusMinute}
          style={{ flex: 1, padding: "28px 26px" }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.orange, marginBottom: 10 }}>
            KITCHEN CHECK
          </div>
          <div style={{ fontFamily: fonts.display, fontSize: 28, fontWeight: 700, marginBottom: 8 }}>
            Filters Fake Clicks
          </div>
          <div style={{ fontSize: 20, color: colors.secondary }}>
            YouTube verifies real viewers first.
          </div>
        </MotionCard>

        <AnimatedArrowLine startFrame={32} width={72} active={true} />

        <MotionCard
          delay={19}
          active={focusMinute}
          dimmed={!focusMinute}
          style={{ flex: 1, padding: "28px 26px" }}
        >
          <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.orange, marginBottom: 10 }}>
            TITLE SYNC
          </div>
          <div style={{ fontFamily: fonts.display, fontSize: 28, fontWeight: 700, marginBottom: 8 }}>
            ~60 Second Window
          </div>
          <div style={{ fontSize: 20, color: colors.secondary }}>
            Clean, reliable, zero wasted quota.
          </div>
        </MotionCard>
      </div>
    </StageFrame>
  );
};

/* -------------------------------------------------------------------------- */
/* SCENE 06 — END CARD ("Like to change me" + Live Title)                     */
/* -------------------------------------------------------------------------- */
const Scene06EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const likeTriggerFrame = 172;
  const liked = frame >= likeTriggerFrame;
  const pulse = liked
    ? spring({ frame: frame - likeTriggerFrame, fps, config: sp.pop })
    : 0;
  const iconScale = liked ? 1 + 0.16 * Math.sin(pulse * Math.PI) : 1;

  return (
    <StageFrame>
      <Eyebrow label="06 · LIVE RIGHT NOW" delay={0} />

      {/* Element 1: Live Title End Card */}
      <MotionCard delay={5} active={!liked} style={{ padding: "34px 36px", marginBottom: 24 }}>
        <div style={{ fontFamily: fonts.mono, fontSize: 16, color: colors.secondary, marginBottom: 14 }}>
          CURRENT VIDEO TITLE
        </div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "8px 14px",
            fontFamily: fonts.display,
            fontSize: 40,
            fontWeight: 700,
          }}
        >
          <span>This video has</span>
          <OdometerCounter value={1} fontSize={42} />
          <span style={{ color: colors.orange }}>view</span>
          <span>and</span>
          <OdometerCounter value={liked ? 1 : 0} flashAtFrame={likeTriggerFrame} fontSize={42} />
          <span style={{ color: colors.orange }}>{liked ? "like" : "likes"}</span>
        </div>
      </MotionCard>

      {/* Element 2: "Like to change me" CTA Card */}
      <MotionCard
        delay={12}
        active={liked}
        style={{
          padding: "28px 36px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ fontFamily: fonts.display, fontSize: 44, fontWeight: 700, letterSpacing: "-0.02em" }}>
          Like to <span style={{ color: colors.orange }}>change me</span>
        </div>

        {/* Crisp bespoke SVG Thumbs-Up (zero emoji) */}
        <div
          style={{
            width: 72,
            height: 72,
            borderRadius: 20,
            background: liked ? colors.orange : "rgba(255,255,255,0.08)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            transform: `scale(${iconScale})`,
            boxShadow: liked ? `0 0 32px rgba(255, 106, 0, 0.55)` : "none",
          }}
        >
          <svg width="34" height="34" viewBox="0 0 24 24" fill="none">
            <path
              d="M7 10V21H4C3.45 21 3 20.55 3 20V11C3 10.45 3.45 10 4 10H7ZM9 21H17.2C18.08 21 18.85 20.42 19.09 19.57L20.91 13.07C21.29 11.71 20.27 10.35 18.86 10.35H14V5.5C14 4.12 12.88 3 11.5 3L9 9.5V21Z"
              stroke={liked ? colors.black : colors.white}
              strokeWidth="2"
              strokeLinejoin="round"
            />
          </svg>
        </div>
      </MotionCard>
    </StageFrame>
  );
};

export const LiveTitleExplainer: React.FC<LiveTitleExplainerProps> = ({
  scenes = [],
  allWords = [],
  totalFrames = 2389,
  transitionFrames = 14,
  width = 1920,
  showAlex = true,
  alexFolder = "alex_live_title",
}) => {
  const frame = useCurrentFrame();
  const scaleFactor = width / 1920;

  // Map current global frame to Alex's untouched 0..2456 frame range for the active scene
  let cursor = 0;
  let alexFrameIdx = Math.min(2456, Math.max(0, frame));
  const timedScenes = scenes.map((sc) => {
    const startFrame = cursor;
    const endFrame = cursor + sc.frames;
    if (frame >= startFrame && frame < endFrame) {
      const u = (frame - startFrame) / Math.max(1, sc.frames - 1);
      const [a0, a1] = sc.alex_range ?? [0, 2456];
      alexFrameIdx = Math.round(a0 + u * (a1 - a0));
    }
    cursor = endFrame;
    return { ...sc, startFrame };
  });
  if (frame >= totalFrames - 1 && scenes.length > 0) {
    alexFrameIdx = scenes[scenes.length - 1].alex_range?.[1] ?? 2456;
  }
  const paddedAlexFrame = String(Math.max(0, Math.min(2456, alexFrameIdx))).padStart(4, "0");

  return (
    <AbsoluteFill style={{ background: colors.black, overflow: "hidden", display: "block" }}>
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 1920,
          height: 1080,
          flexShrink: 0,
          transform: `scale(${scaleFactor})`,
          transformOrigin: "top left",
          fontFamily: fonts.body,
          color: colors.white,
        }}
      >
        {/* Pure #000000 + subtle radial orange glow + 4% grain + soft vignette */}
        <AppleAtmosphere />

        {/* Scene Transitions via @remotion/transitions (14f wipe/slide push, zero hard cuts) */}
        <TransitionSeries>
          {timedScenes.map((sc, idx) => {
            const hasNext = idx < timedScenes.length - 1;
            const seqDur = sc.frames + (hasNext ? transitionFrames : 0);
            const presentation =
              idx % 2 === 0
                ? wipe({ direction: "from-right" })
                : slide({ direction: "from-right" });

            return (
              <React.Fragment key={sc.scene_id}>
                <TransitionSeries.Sequence durationInFrames={seqDur}>
                  {sc.scene_id === "scene_01_hook" ? (
                    <Scene01Hook />
                  ) : sc.scene_id === "scene_02_restaurant_api" ? (
                    <Scene02RestaurantApi />
                  ) : sc.scene_id === "scene_03_polling_menu" ? (
                    <Scene03PollingMenu />
                  ) : sc.scene_id === "scene_04_quota" ? (
                    <Scene04Quota />
                  ) : sc.scene_id === "scene_05_delay" ? (
                    <Scene05Delay />
                  ) : (
                    <Scene06EndCard />
                  )}
                </TransitionSeries.Sequence>
                {hasNext ? (
                  <TransitionSeries.Transition
                    presentation={presentation as never}
                    timing={springTiming({
                      durationInFrames: transitionFrames,
                      config: sp.morph,
                    })}
                  />
                ) : null}
              </React.Fragment>
            );
          })}
        </TransitionSeries>

        {/* Alex Presenter — COMPLETELY UNTOUCHED (design, position, animation, stick) */}
        {showAlex ? (
          <div
            style={{
              position: "absolute",
              left: -14,
              bottom: -22,
              width: 650,
              height: 604,
              pointerEvents: "none",
              filter: "drop-shadow(0 18px 34px rgba(0,0,0,0.75))",
            }}
          >
            <Img
              src={staticFile(`${alexFolder}/frame_${paddedAlexFrame}.png`)}
              style={{ width: "100%", height: "100%", objectFit: "contain" }}
            />
          </div>
        ) : null}

        {/* Word-by-word orange-highlighted captions */}
        <WordHighlightCaptions words={allWords} />
      </div>
    </AbsoluteFill>
  );
};
