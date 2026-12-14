import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {Scenes, Word} from '../types';

const CHUNK = 3;

/** Word-synced captions straight from transcript.json (current word highlighted). */
export const Captions: React.FC<{words: Word[]; style: Scenes['style']}> = ({
  words,
  style,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  const chunks: Word[][] = [];
  for (let i = 0; i < words.length; i += CHUNK) chunks.push(words.slice(i, i + CHUNK));

  const current = chunks.find((c) => t >= c[0].start && t <= c[c.length - 1].end + 0.2);
  if (!current) return null;

  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 220}}>
      <div
        style={{
          fontFamily: style.font,
          fontWeight: 900,
          fontSize: 78,
          textTransform: 'uppercase',
          textAlign: 'center',
          textShadow: '0 5px 0 rgba(0,0,0,0.65)',
          display: 'flex',
          gap: 22,
          padding: '0 40px',
          flexWrap: 'wrap',
          justifyContent: 'center',
        }}
      >
        {current.map((w, i) => {
          const active = t >= w.start && t <= w.end + 0.05;
          return (
            <span key={i} style={{color: active ? style.accent : style.text}}>
              {w.word}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
