import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig} from 'remotion';
import scenesJson from './data/scenes.json';
import transcriptJson from './data/transcript.json';
import presentJson from './data/assets-present.json';
import {BeatView} from './components/BeatView';
import {Captions} from './components/Captions';
import {findTriggerSec} from './lib/timing';
import {Scenes, Transcript} from './types';

const scenes = scenesJson as unknown as Scenes;
const transcript = transcriptJson as unknown as Transcript;
const present = presentJson as Record<string, boolean>;

export const Main: React.FC = () => {
  const {fps} = useVideoConfig();
  const {meta, style, beats} = scenes;

  return (
    <AbsoluteFill style={{backgroundColor: style.bg}}>
      {beats.map((beat) => {
        const from = Math.round(beat.startSec * fps);
        const durationFrames = Math.max(1, Math.round((beat.endSec - beat.startSec) * fps));
        const triggerSec = findTriggerSec(transcript.words, beat);
        const triggerFrame = Math.max(0, Math.round((triggerSec - beat.startSec) * fps));
        return (
          <Sequence key={beat.id} from={from} durationInFrames={durationFrames}>
            <BeatView
              beat={beat}
              triggerFrame={triggerFrame}
              durationFrames={durationFrames}
              assetPresent={beat.asset ? !!present[beat.asset] : false}
              style={style}
            />
            {beat.sfx && present[beat.sfx] ? (
              <Sequence from={triggerFrame}>
                <Audio src={staticFile(beat.sfx)} />
              </Sequence>
            ) : null}
          </Sequence>
        );
      })}

      {meta.captions ? <Captions words={transcript.words} style={style} /> : null}

      {meta.audio && present[meta.audio] ? <Audio src={staticFile(meta.audio)} /> : null}
      {meta.music && present[meta.music] ? (
        <Audio src={staticFile(meta.music)} volume={meta.musicVolume ?? 0.12} loop />
      ) : null}
    </AbsoluteFill>
  );
};
