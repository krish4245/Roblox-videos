import React from "../../Longform-YT-Studio/remotion_app/node_modules/react";
import { CalculateMetadataFunction, Composition } from "../../Longform-YT-Studio/remotion_app/node_modules/remotion";
import { Episode } from "./scenes/Episode";

const metadata: CalculateMetadataFunction<Record<string, unknown>> = async () => ({
  durationInFrames: 13398, fps: 30, width: 1280, height: 720,
});

export const Root: React.FC = () => <Composition id="TownExplainer" component={Episode} durationInFrames={13398} fps={30} width={1280} height={720} calculateMetadata={metadata}/>;
