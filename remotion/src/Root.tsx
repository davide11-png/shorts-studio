import {Composition} from 'remotion';
import timingsJson from '../public/01/timings.json';
import {UiExplainer} from './components/UiExplainer';
import {theme} from './theme';
import {Timings} from './types';

const timings = timingsJson as Timings;

export const RemotionRoot = () => (
  <Composition
    id="UiExplainer"
    component={UiExplainer}
    durationInFrames={
      Math.ceil(timings.duration * theme.canvas.fps)
    }
    fps={theme.canvas.fps}
    width={theme.canvas.width}
    height={theme.canvas.height}
    defaultProps={{timings}}
  />
);
