import React from 'react';
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Beat, Scenes} from '../types';
import {Placeholder} from './Placeholder';

interface Props {
  beat: Beat;
  /** Frame (relative to the beat start) at which the animation fires. */
  triggerFrame: number;
  durationFrames: number;
  assetPresent: boolean;
  style: Scenes['style'];
}

export const BeatView: React.FC<Props> = ({
  beat,
  triggerFrame,
  durationFrames,
  assetPresent,
  style,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const rel = frame - triggerFrame;

  let scale = 1;
  let tx = 0;
  let ty = 0;

  switch (beat.animation) {
    case 'punch-zoom': {
      const s = rel >= 0 ? spring({frame: rel, fps, config: {damping: 14, stiffness: 220, mass: 0.6}}) : 0;
      scale = 1 + 0.2 * s;
      break;
    }
    case 'slow-push':
      scale = interpolate(frame, [0, durationFrames], [1, 1.12], {
        extrapolateRight: 'clamp',
      });
      break;
    case 'shake': {
      const len = 12;
      if (rel >= 0 && rel < len) {
        const amp = 26 * (1 - rel / len);
        tx = Math.sin(rel * 2.7) * amp;
        ty = Math.cos(rel * 3.3) * amp * 0.6;
      }
      break;
    }
    default:
      break; // hard-cut, text-pop, none: the visual itself stays still
  }

  // Caption: text-pop waits for the trigger word, others fade in at beat start.
  let captionStyle: React.CSSProperties = {opacity: 0};
  if (beat.caption) {
    if (beat.animation === 'text-pop') {
      const s = rel >= 0 ? spring({frame: rel, fps, config: {damping: 11, stiffness: 260, mass: 0.5}}) : 0;
      captionStyle = {opacity: s > 0 ? 1 : 0, transform: `scale(${0.5 + 0.5 * s})`};
    } else {
      captionStyle = {opacity: interpolate(frame, [0, 6], [0, 1], {extrapolateRight: 'clamp'})};
    }
  }

  let media: React.ReactNode;
  if (beat.assetType === 'none') {
    media = <AbsoluteFill style={{backgroundColor: beat.bg ?? style.bg}} />;
  } else if (!beat.asset || !assetPresent) {
    media = <Placeholder file={beat.asset} note={beat.assetNote} />;
  } else if (beat.assetType === 'video') {
    media = (
      <OffthreadVideo
        src={staticFile(beat.asset)}
        muted
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />
    );
  } else {
    media = (
      <Img
        src={staticFile(beat.asset)}
        style={{width: '100%', height: '100%', objectFit: 'cover'}}
      />
    );
  }

  return (
    <AbsoluteFill>
      <AbsoluteFill
        style={{transform: `translate(${tx}px, ${ty}px) scale(${scale})`, overflow: 'hidden'}}
      >
        {media}
      </AbsoluteFill>
      {beat.caption ? (
        <AbsoluteFill
          style={{
            justifyContent: 'center',
            alignItems: 'center',
            padding: 60,
            ...captionStyle,
          }}
        >
          <div
            style={{
              fontFamily: style.font,
              fontWeight: 900,
              fontSize: 96,
              lineHeight: 1.05,
              textAlign: 'center',
              color: style.text,
              textShadow: '0 6px 0 rgba(0,0,0,0.55)',
              textTransform: 'uppercase',
            }}
          >
            {beat.caption}
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};
