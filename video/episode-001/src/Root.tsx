// @ts-nocheck
import React from 'react';
import {Composition} from 'remotion';
import {Episode} from './Episode';

export const Root = () => (
  <Composition
    id="Episode001"
    component={Episode}
    durationInFrames={2420}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={{audio: false}}
  />
);
