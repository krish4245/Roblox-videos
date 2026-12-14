import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { LongformSceneProps, SceneTemplate } from "./scenes/SceneTemplate";
import { ChosenEndCard } from "./scenes/ChosenEndCard";
import { LiveTitleExplainer, LiveTitleExplainerProps } from "./scenes/LiveTitleExplainer";
import { LiveTitleThumbnail } from "./scenes/LiveTitleThumbnail";
import { LiveSubSunset, LiveSubSunsetProps } from "./scenes/LiveSubSunset";
import { LiveSubSunsetThumbnail } from "./scenes/LiveSubSunsetThumbnail";

export type RemotionInputProps = LongformSceneProps & {
  durationInFrames?: number;
  fps?: number;
  width?: number;
  height?: number;
};

const defaultProps: RemotionInputProps = {
  sceneType: "hook_card",
  themeName: "dark_atelier",
  chapterLabel: "CHAPTER 01",
  title: "Why Most Systems Fail Silently Before Anyone Notices",
  subtitle: "Three hidden failure loops inside modern automation.",
  bullets: ["Silent Drift", "Cascading Delay", "Total Stall"],
  statValue: 84,
  statSuffix: "%",
  statLabel: "DROP IN FIRST 30S",
  highlightPhrase: "Fail Silently",
  durationInFrames: 150,
  fps: 30,
  width: 1920,
  height: 1080,
};

const calculateMetadata: CalculateMetadataFunction<Record<string, unknown>> = ({ props }) => {
  const p = props as unknown as RemotionInputProps;
  return {
    durationInFrames: Math.max(15, Number(p.durationInFrames ?? 150)),
    fps: Math.max(12, Number(p.fps ?? 30)),
    width: Math.max(320, Number(p.width ?? 1920)),
    height: Math.max(240, Number(p.height ?? 1080)),
  };
};

const calcLiveTitleMetadata: CalculateMetadataFunction<Record<string, unknown>> = ({ props }) => {
  const p = props as unknown as LiveTitleExplainerProps;
  return {
    durationInFrames: Math.max(30, Number(p.totalFrames ?? 2457)),
    fps: Math.max(12, Number(p.fps ?? 30)),
    width: Math.max(320, Number(p.width ?? 1280)),
    height: Math.max(240, Number(p.height ?? 720)),
  };
};

const calcLiveSubSunsetMetadata: CalculateMetadataFunction<Record<string, unknown>> = ({ props }) => {
  const p = props as unknown as LiveSubSunsetProps;
  return {
    durationInFrames: Math.max(30, Number(p.totalFrames ?? 720)),
    fps: Math.max(12, Number(p.fps ?? 30)),
    width: Math.max(320, Number(p.width ?? 1280)),
    height: Math.max(240, Number(p.height ?? 720)),
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="LongformScene"
        component={SceneTemplate as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultProps as unknown as Record<string, unknown>}
        calculateMetadata={calculateMetadata}
      />
      <Composition
        id="ChosenEndCard"
        component={ChosenEndCard as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={108}
        fps={24}
        width={1920}
        height={1080}
        defaultProps={{ headline: "THE LEGEND HAS AWAKENED.", subline: "END OF PART 1." }}
      />
      <Composition
        id="LiveTitleExplainer"
        component={LiveTitleExplainer as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={2457}
        fps={30}
        width={1280}
        height={720}
        defaultProps={{
          scenes: [],
          allWords: [],
          totalFrames: 2389,
          transitionFrames: 14,
          fps: 30,
          width: 1280,
          height: 720,
          showAlex: true,
          alexFolder: "alex_live_title",
        }}
        calculateMetadata={calcLiveTitleMetadata}
      />
      <Composition
        id="LiveTitleThumbnail"
        component={LiveTitleThumbnail as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={1}
        fps={30}
        width={1280}
        height={720}
        defaultProps={{
          alexFrame: "alex_live_title/frame_0120.png",
          headlineTop: "WATCH THE",
          headlineAccent: "TITLE",
          cardNumber: "???",
        }}
      />
      <Composition
        id="LiveSubSunset"
        component={LiveSubSunset as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={720}
        fps={30}
        width={1280}
        height={720}
        defaultProps={{
          totalFrames: 720,
          fps: 30,
          width: 1280,
          height: 720,
          subscriberCount: 33,
          goalCount: 1000000,
          alexFolder: "alex_sunset_loop",
        }}
        calculateMetadata={calcLiveSubSunsetMetadata}
      />
      <Composition
        id="LiveSubSunsetThumbnail"
        component={LiveSubSunsetThumbnail as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={1}
        fps={30}
        width={1280}
        height={720}
        defaultProps={{
          mainNumber: "1M",
          subLabel: "SUBSCRIBERS",
        }}
      />
    </>
  );
};
