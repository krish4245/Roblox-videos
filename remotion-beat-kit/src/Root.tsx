import React from 'react';
import {Composition} from 'remotion';
import scenesJson from './data/scenes.json';
import {Main} from './Main';
import {Scenes} from './types';

const scenes = scenesJson as unknown as Scenes;
const {meta, beats} = scenes;
const lastSec = Math.max(...beats.map((b) => b.endSec));

export const Root: React.FC = () => (
  <Composition
    id="Video"
    component={Main}
    durationInFrames={Math.ceil(lastSec * meta.fps)}
    fps={meta.fps}
    width={meta.width}
    height={meta.height}
  />
);
