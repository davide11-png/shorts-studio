import {loadFont as loadInstrumentSerif} from '@remotion/google-fonts/InstrumentSerif';
import {loadFont as loadJetBrainsMono} from '@remotion/google-fonts/JetBrainsMono';
import {loadFont as loadManrope} from '@remotion/google-fonts/Manrope';

const manrope = loadManrope('normal', {
  weights: ['400', '600', '700'],
  subsets: ['latin'],
});
const instrumentSerif = loadInstrumentSerif('italic', {
  weights: ['400'],
  subsets: ['latin'],
});
const jetBrainsMono = loadJetBrainsMono('normal', {
  weights: ['400', '500'],
  subsets: ['latin'],
});

export const fontFamilies = {
  interface: manrope.fontFamily,
  serif: instrumentSerif.fontFamily,
  mono: jetBrainsMono.fontFamily,
};
