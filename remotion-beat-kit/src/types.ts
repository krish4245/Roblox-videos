export type AnimationName =
  | 'punch-zoom'
  | 'text-pop'
  | 'hard-cut'
  | 'shake'
  | 'slow-push'
  | 'none';

export interface Word {
  word: string;
  start: number;
  end: number;
}

export interface Transcript {
  sample?: boolean;
  words: Word[];
}

export interface Beat {
  id: string;
  startSec: number;
  endSec: number;
  /** Word in the narration that fires the animation (must appear inside the beat). */
  triggerWord?: string;
  assetType: 'image' | 'video' | 'none';
  /** Path relative to /public, e.g. "images/hook.png". Never code-drawn art. */
  asset?: string | null;
  /** What the asset should show - used for missing-assets.md and the placeholder card. */
  assetNote?: string;
  animation: AnimationName;
  caption?: string;
  sfx?: string | null;
  /** Why this visual change happens here, tied to the narration. Required. */
  reason: string;
  /** Background colour for text-only beats. */
  bg?: string;
}

export interface Scenes {
  meta: {
    title: string;
    fps: number;
    width: number;
    height: number;
    audio?: string | null;
    music?: string | null;
    musicVolume?: number;
    captions: boolean;
    maxBeatSec: number;
  };
  style: {
    bg: string;
    text: string;
    accent: string;
    font: string;
  };
  beats: Beat[];
}
