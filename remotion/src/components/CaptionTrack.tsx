import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {fontFamilies} from '../fonts';
import {theme} from '../theme';
import {Timings, WordTiming} from '../types';

type CaptionTrackProps = {
  timings: Timings;
};

type Sentence = {
  index: number;
  words: WordTiming[];
  start: number;
  end: number;
};

const groupSentences = (words: WordTiming[]): Sentence[] => {
  const grouped = new Map<string, WordTiming[]>();
  words.forEach((word) => {
    const key = `${word.chapter}-${word.sentence}`;
    const sentenceWords = grouped.get(key) ?? [];
    sentenceWords.push(word);
    grouped.set(key, sentenceWords);
  });

  return [...grouped.values()].map((sentenceWords) => ({
    index: sentenceWords[0].chapter * 1000 + sentenceWords[0].sentence,
    words: sentenceWords,
    start: sentenceWords[0].start,
    end: sentenceWords[sentenceWords.length - 1].end,
  }));
};

const keyRuns = (words: WordTiming[]) => {
  const runs: WordTiming[][] = [];
  let previous: WordTiming | undefined;
  words.forEach((word) => {
    const lastRun = runs[runs.length - 1];
    if (word.key && previous?.key) {
      lastRun.push(word);
    } else if (word.key) {
      runs.push([word]);
    }
    previous = word;
  });
  return runs;
};

const wordOpacity = (time: number, word: WordTiming) => {
  if (time < word.start) return 0;
  if (time >= word.end) return 1;
  return Math.min(1, (time - word.start) / 0.15);
};

const wordBlur = (time: number, word: WordTiming) => {
  if (time < word.start) return 8;
  if (time >= word.end) return 0;
  return 8 * (1 - (time - word.start) / 0.15);
};

const wordLift = (time: number, word: WordTiming) => {
  if (time < word.start) return 10;
  if (time >= word.end) return 0;
  return 10 * (1 - (time - word.start) / 0.15);
};

export const CaptionTrack = ({timings}: CaptionTrackProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const time = frame / fps;
  const sentences = groupSentences(timings.words);
  const sentence = sentences.find(
    (item) => time >= item.start && time <= item.end + 0.18,
  );

  if (!sentence) return null;

  const sentenceAge = time - sentence.start;
  const sentenceFade = Math.min(
    1,
    Math.max(0, sentenceAge / 0.15),
    Math.max(0, (sentence.end + 0.18 - time) / 0.18),
  );
  const textLength = sentence.words.reduce(
    (length, word) => length + word.text.length,
    0,
  );
  const fontSize = 68;
  const scaleX = Math.min(1, 940 / Math.max(1, textLength * 34));
  const runs = keyRuns(sentence.words);

  return (
    <div
      style={{
        position: 'absolute',
        top: `${theme.layout.captionTopPercent * 100}%`,
        left: '50%',
        width: '90%',
        display: 'flex',
        justifyContent: 'center',
        opacity: sentenceFade,
        filter: `blur(${(1 - sentenceFade) * 7}px)`,
        transform: 'translateX(-50%)',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          display: 'block',
          textAlign: 'center',
          position: 'absolute',
          left: 0,
          width: '100%',
          flexWrap: 'nowrap',
          whiteSpace: 'nowrap',
          fontFamily: `${fontFamilies.interface}, ${theme.fonts.fallback}`,
          fontSize,
          fontWeight: 600,
          lineHeight: 1.15,
          color: theme.colors.text,
          transform: `scaleX(${scaleX})`,
          transformOrigin: 'center',
        }}
      >
        {sentence.words.map((word, wordIndex) => {
          const run = runs.find(
            (item) => item[0] === word,
          );
          const isRunStart = Boolean(run);
          const runWords = run ?? [];
          const runStartFrame = Math.round(
            (runWords[0]?.start ?? 0) * fps,
          );
          const scale = run
            ? spring({
                frame: Math.max(0, frame - runStartFrame),
                fps,
                config: {
                  damping: 18,
                  stiffness: 180,
                  mass: 0.7,
                },
              })
            : 1;

          const opacity = wordOpacity(time, word);
          const blur = wordBlur(time, word);
          const lift = wordLift(time, word);
          const isPast = time >= word.end;
          const isCurrent = time >= word.start && time < word.end;
          const color = isPast
            ? '#A6AAB1'
            : isCurrent
              ? theme.colors.text
              : '#C5C8CD';

          if (isRunStart) {
            return (
              <span
                key={`${sentence.index}-${wordIndex}`}
                style={{
                  position: 'relative',
                  display: 'inline-flex',
                  alignItems: 'baseline',
                  margin: '0 8px',
                  padding: '4px 12px',
                  borderRadius: 10,
                  background: theme.colors.accentLight,
                  border: `2px solid ${theme.colors.accent}`,
                  boxSizing: 'border-box',
                  transform: `scale(${0.94 + scale * 0.06})`,
                  opacity: wordOpacity(time, runWords[0]),
                  filter: `blur(${wordBlur(time, runWords[0])}px)`,
                }}
              >
                {runWords.map((runWord, runIndex) => (
                  <span
                    key={`${runWord.start}-${runIndex}`}
                    style={{
                      fontFamily: `${fontFamilies.serif}, ${theme.fonts.fallback}`,
                      fontStyle: 'italic',
                      fontWeight: 400,
                      color:
                        time >= runWord.end
                          ? '#A6AAB1'
                          : time >= runWord.start
                            ? theme.colors.text
                            : '#C5C8CD',
                      opacity: wordOpacity(time, runWord),
                      filter: `blur(${wordBlur(time, runWord)}px)`,
                      transform: `translateY(${wordLift(time, runWord)}px)`,
                    }}
                  >
                    {runWord.text}
                    {runIndex < runWords.length - 1 ? '\u00a0' : ''}
                  </span>
                ))}
                {[
                  ['top', 'left'],
                  ['top', 'right'],
                  ['bottom', 'left'],
                  ['bottom', 'right'],
                ].map(([vertical, horizontal]) => (
                  <span
                    key={`${vertical}-${horizontal}`}
                    style={{
                      position: 'absolute',
                      [vertical]: -6,
                      [horizontal]: -6,
                      width: 8,
                      height: 8,
                      background: theme.colors.accent,
                      borderRadius: 2,
                    }}
                  />
                ))}
              </span>
            );
          }

          if (word.key) return null;

          return (
            <span
              key={`${sentence.index}-${wordIndex}`}
              style={{
                display: 'inline-block',
                marginRight: 10,
                color,
                opacity,
                filter: `blur(${blur}px)`,
                transform: `translateY(${lift}px)`,
              }}
            >
              {word.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};
