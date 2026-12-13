import React from "react";
import {Composition} from "remotion";
import {Town} from "./Town";
import timing from "./timing.json";
export const Root=()=> <Composition id="Town" component={Town} durationInFrames={timing.frames} fps={30} width={720} height={1280}/>;
