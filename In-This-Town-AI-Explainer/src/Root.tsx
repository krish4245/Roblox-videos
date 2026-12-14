import React from "../../Longform-YT-Studio/remotion_app/node_modules/react";
import { Composition } from "../../Longform-YT-Studio/remotion_app/node_modules/remotion";
import { Intro } from "./scenes/Intro";

export const Root: React.FC = () => (
  <Composition id="InThisTownIntro" component={Intro} durationInFrames={300} fps={30} width={1280} height={720} />
);
