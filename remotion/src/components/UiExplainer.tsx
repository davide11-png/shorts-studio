import {Audio, AbsoluteFill, staticFile} from 'remotion';
import {CaptionTrack} from './CaptionTrack';
import {GridBackground} from './GridBackground';
import {Timeline} from './Timeline';
import {Timings} from '../types';

type UiExplainerProps = {
  timings: Timings;
};

export const UiExplainer = ({timings}: UiExplainerProps) => (
  <AbsoluteFill>
    <GridBackground />
    <Audio src={staticFile(`${timings.video}/voice.mp3`)} />
    <CaptionTrack timings={timings} />
    <Timeline timings={timings} />
  </AbsoluteFill>
);
