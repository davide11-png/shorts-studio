import {
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {fontFamilies} from '../fonts';
import {theme} from '../theme';
import {Timings} from '../types';

type TimelineProps = {
  timings: Timings;
};

export const Timeline = ({timings}: TimelineProps) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const time = frame / fps;
  const chapters = timings.chapters;

  if (chapters.length === 0) return null;

  const timeline = theme.timeline;
  const lineLength = timeline.bottom - timeline.top;
  const chapterSpacing =
    chapters.length > 1 ? lineLength / (chapters.length - 1) : 0;
  const chapterPositions = chapters.map(
    (_, index) => timeline.top + index * chapterSpacing,
  );

  // Calcola fino a quale punto la linea blu deve arrivare.
  let currentIndex = chapters.findIndex(
    (chapter) => time >= chapter.start && time < chapter.end,
  );
  if (currentIndex === -1) {
    currentIndex =
      time >= chapters[chapters.length - 1].end
        ? chapters.length - 1
        : 0;
  }
  const currentChapter = chapters[currentIndex];
  const currentPosition = chapterPositions[currentIndex];
  const nextPosition =
    chapterPositions[Math.min(currentIndex + 1, chapters.length - 1)];
  const chapterProgress = interpolate(
    time,
    [currentChapter.start, currentChapter.end],
    [0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    },
  );
  const blueLineEnd =
    currentPosition + (nextPosition - currentPosition) * chapterProgress;

  const finalChapter = chapters[chapters.length - 1];
  const finalChecklistStart = Math.max(
    finalChapter.start,
    timings.duration - timeline.finalChecklistStartSeconds,
  );
  const checklistOpacity = interpolate(
    time,
    [finalChecklistStart, finalChecklistStart + 0.35],
    [0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    },
  );
  const normalOpacity = 1 - checklistOpacity;
  const checklistStep =
    (timings.duration - finalChecklistStart) / chapters.length;

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {/* Timeline normale */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity: normalOpacity,
        }}
      >
        <div
          style={{
            position: 'absolute',
            left: timeline.left,
            top: timeline.top,
            width: timeline.lineWidth,
            height: lineLength,
            borderRadius: timeline.lineWidth,
            background: '#D7DADE',
          }}
        />
        <div
          style={{
            position: 'absolute',
            left: timeline.left,
            top: timeline.top,
            width: timeline.lineWidth,
            height: Math.max(0, blueLineEnd - timeline.top),
            borderRadius: timeline.lineWidth,
            background: theme.colors.accent,
          }}
        />

        {chapters.map((chapter, index) => {
          const chapterPosition = chapterPositions[index];
          const appeared = time >= chapter.start;
          const active =
            time >= chapter.start && time < chapter.end;
          const startFrame = Math.round(chapter.start * fps);
          const pillScale = spring({
            frame: Math.max(0, frame - startFrame),
            fps,
            config: {
              damping: 18,
              stiffness: 180,
              mass: 0.7,
            },
          });

          return (
            <div key={chapter.index}>
              <div
                style={{
                  position: 'absolute',
                  left: timeline.left - 13,
                  top: chapterPosition - 13,
                  width: 34,
                  height: 34,
                  borderRadius: '50%',
                  background: appeared
                    ? theme.colors.accent
                    : '#D7DADE',
                  border: `5px solid ${theme.colors.background}`,
                  boxSizing: 'border-box',
                  boxShadow: active
                    ? `0 0 0 8px ${theme.colors.accentLight}`
                    : 'none',
                }}
              />
              {appeared && (
                <div
                  style={{
                    position: 'absolute',
                    left: timeline.left + 50,
                    top: chapterPosition - timeline.pillHeight / 2,
                    width: timeline.pillWidth,
                    height: timeline.pillHeight,
                    display: 'flex',
                    alignItems: 'center',
                    gap: timeline.pillGap,
                    padding: '0 24px',
                    borderRadius: timeline.pillHeight / 2,
                    background: active
                      ? theme.colors.accent
                      : theme.colors.accentLight,
                    color: active
                      ? '#FFFFFF'
                      : theme.colors.accent,
                    fontFamily: `${fontFamilies.interface}, ${theme.fonts.fallback}`,
                    fontWeight: 700,
                    fontSize: 27,
                    transform: `scale(${0.94 + pillScale * 0.06})`,
                    transformOrigin: 'left center',
                    boxSizing: 'border-box',
                  }}
                >
                  <span
                    style={{
                      width: 38,
                      height: 38,
                      display: 'grid',
                      placeItems: 'center',
                      borderRadius: '50%',
                      background: active
                        ? '#FFFFFF'
                        : theme.colors.accent,
                      color: active
                        ? theme.colors.accent
                        : '#FFFFFF',
                      fontSize: 21,
                    }}
                  >
                    {chapter.index}
                  </span>
                  <span>{chapter.title}</span>
                </div>
              )}
            </div>
          );
        })}

        {/* Avatar che scende lungo la linea. */}
        <div
          style={{
            position: 'absolute',
            left: timeline.left - timeline.avatarSize / 2 + 4,
            top: blueLineEnd - timeline.avatarSize / 2,
            width: timeline.avatarSize,
            height: timeline.avatarSize,
            borderRadius: '50%',
            background: theme.colors.card,
            border: `4px solid ${theme.colors.accent}`,
            boxSizing: 'border-box',
            overflow: 'hidden',
            display: 'grid',
            placeItems: 'center',
            color: theme.colors.accent,
            fontFamily: `${fontFamilies.interface}, ${theme.fonts.fallback}`,
            fontWeight: 800,
            fontSize: 20,
          }}
        >
          {theme.avatar.initials}
          {theme.avatar.imagePath && (
            <Img
              src={staticFile(
                theme.avatar.imagePath.replace(/^\/+/, ''),
              )}
              onError={(event) => {
                event.currentTarget.style.display = 'none';
              }}
              style={{
                position: 'absolute',
                inset: 0,
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
          )}
        </div>
      </div>

      {/* Checklist finale: la linea diventa una lista di capitoli. */}
      <div
        style={{
          position: 'absolute',
          left: timeline.left,
          top: 470,
          width: 760,
          opacity: checklistOpacity,
          transform: `translateY(${(1 - checklistOpacity) * 30}px)`,
        }}
      >
        <div
          style={{
            width: timeline.lineWidth,
            height: 1120,
            position: 'absolute',
            left: 24,
            top: 18,
            borderRadius: timeline.lineWidth,
            background: theme.colors.accent,
          }}
        />
        {chapters.map((chapter, index) => {
          const checkStart =
            finalChecklistStart + index * checklistStep;
          const checkFrame = Math.round(checkStart * fps);
          const checkScale = spring({
            frame: Math.max(0, frame - checkFrame),
            fps,
            config: {
              damping: 16,
              stiffness: 190,
              mass: 0.65,
            },
          });
          const checked = time >= checkStart;
          const isLast = index === chapters.length - 1;

          return (
            <div
              key={`check-${chapter.index}`}
              style={{
                position: 'relative',
                height: 150,
                display: 'flex',
                alignItems: 'center',
                gap: 34,
                paddingLeft: 0,
                fontFamily: `${fontFamilies.interface}, ${theme.fonts.fallback}`,
                fontSize: 31,
                fontWeight: isLast ? 800 : 650,
                color: isLast
                  ? theme.colors.accent
                  : checked
                    ? theme.colors.text
                    : theme.colors.secondaryText,
              }}
            >
              <div
                style={{
                  width: 58,
                  height: 58,
                  borderRadius: '50%',
                  display: 'grid',
                  placeItems: 'center',
                  background: checked
                    ? theme.colors.success
                    : '#D7DADE',
                  color: '#FFFFFF',
                  fontSize: 32,
                  transform: `scale(${0.8 + checkScale * 0.2})`,
                }}
              >
                {checked ? '\u2713' : ''}
              </div>
              <div>
                <span
                  style={{
                    color: theme.colors.secondaryText,
                    marginRight: 16,
                  }}
                >
                  {String(chapter.index).padStart(2, '0')}
                </span>
                {chapter.title}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
