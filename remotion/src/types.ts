export type Scene = {
  title: string;
  narration: string;
  component: string;
  props: Record<string, unknown>;
};

export type WordTiming = {
  text: string;
  start: number;
  end: number;
  chapter: number;
  sentence: number;
  key: boolean;
};

export type Timings = {
  format_version: number;
  video: string;
  voice: string;
  language: string;
  duration: number;
  chapters: Array<{
    index: number;
    title: string;
    component: string;
    start: number;
    end: number;
  }>;
  words: WordTiming[];
};
