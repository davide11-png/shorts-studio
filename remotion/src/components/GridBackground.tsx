import {AbsoluteFill} from 'remotion';
import {theme} from '../theme';

type GridBackgroundProps = {
  vignette?: boolean;
};

export const GridBackground = ({
  vignette = true,
}: GridBackgroundProps) => {
  const gridLine = `rgba(217, 220, 226, ${theme.layout.gridOpacity})`;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.colors.background,
        backgroundImage: [
          `linear-gradient(to right, ${gridLine} ${theme.layout.gridLineWidth}px, transparent ${theme.layout.gridLineWidth}px)`,
          `linear-gradient(to bottom, ${gridLine} ${theme.layout.gridLineWidth}px, transparent ${theme.layout.gridLineWidth}px)`,
          'radial-gradient(circle at 50% 0%, rgba(59,99,216,0.13), transparent 38%)',
          'radial-gradient(circle at 50% 100%, rgba(59,99,216,0.10), transparent 34%)',
          vignette
            ? 'radial-gradient(ellipse at center, transparent 52%, rgba(24,25,28,0.08) 100%)'
            : 'none',
        ].join(','),
        backgroundSize: [
          `${theme.layout.gridCell}px ${theme.layout.gridCell}px`,
          `${theme.layout.gridCell}px ${theme.layout.gridCell}px`,
          '100% 100%',
          '100% 100%',
          '100% 100%',
        ].join(','),
      }}
    />
  );
};
