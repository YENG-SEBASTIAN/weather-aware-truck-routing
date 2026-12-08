import { keyframes } from '@emotion/react';
import AcUnitIcon from '@mui/icons-material/AcUnit';
import StarIcon from '@mui/icons-material/Star';
import ThunderstormIcon from '@mui/icons-material/Thunderstorm';
import { Box, Stack, Typography, useMediaQuery } from '@mui/material';

import { RISK_LEVEL_META } from '../../risk/riskLevels';
import type { RiskLevel } from '../../../types/api';
import { GLASS_SURFACE, LANDING_COLORS } from '../styles';

type Point = [number, number];
type Segment = [Point, Point, Point, Point];

const VIEWBOX = { width: 480, height: 360 };

const RECOMMENDED_ROUTE: Segment[] = [
  [[40, 300], [130, 290], [170, 190], [250, 170]],
  [[250, 170], [330, 150], [380, 100], [440, 60]],
];
const ALTERNATIVE_ROUTES: Segment[][] = [
  [
    [[40, 300], [120, 230], [210, 260], [290, 200]],
    [[290, 200], [360, 150], [410, 110], [440, 60]],
  ],
  [
    [[40, 300], [70, 190], [190, 120], [270, 100]],
    [[270, 100], [340, 85], [400, 80], [440, 60]],
  ],
];

// Purely illustrative checkpoint colours along the recommended route.
const CHECKPOINTS: Array<{ segment: number; t: number; level: RiskLevel }> = [
  { segment: 0, t: 0.25, level: 'low' },
  { segment: 0, t: 0.55, level: 'low' },
  { segment: 0, t: 0.85, level: 'moderate' },
  { segment: 1, t: 0.2, level: 'low' },
  { segment: 1, t: 0.55, level: 'low' },
  { segment: 1, t: 0.85, level: 'low' },
];

const float = keyframes`
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
`;

function cubicPoint([p0, p1, p2, p3]: Segment, t: number): Point {
  const u = 1 - t;
  const x = u ** 3 * p0[0] + 3 * u ** 2 * t * p1[0] + 3 * u * t ** 2 * p2[0] + t ** 3 * p3[0];
  const y = u ** 3 * p0[1] + 3 * u ** 2 * t * p1[1] + 3 * u * t ** 2 * p2[1] + t ** 3 * p3[1];
  return [x, y];
}

function toPathData(segments: Segment[]): string {
  const [start] = segments[0];
  const curves = segments.map(([, c1, c2, end]) => `C ${c1.join(' ')}, ${c2.join(' ')}, ${end.join(' ')}`);
  return `M ${start.join(' ')} ${curves.join(' ')}`;
}

const RECOMMENDED_PATH = toPathData(RECOMMENDED_ROUTE);
const percent = (value: number, total: number) => `${(value / total) * 100}%`;

function FloatingCard({ children, delay, sx }: { children: React.ReactNode; delay: string; sx: object }) {
  return (
    <Box
      sx={{
        position: 'absolute',
        ...GLASS_SURFACE,
        bgcolor: 'rgba(4, 32, 45, 0.72)',
        borderRadius: 3,
        px: 1.75,
        py: 1.25,
        color: 'common.white',
        boxShadow: '0 12px 32px rgba(0, 0, 0, 0.25)',
        animation: `${float} 6s ease-in-out ${delay} infinite`,
        '@media (prefers-reduced-motion: reduce)': { animation: 'none' },
        ...sx,
      }}
    >
      {children}
    </Box>
  );
}

export function RouteIllustration() {
  const reduceMotion = useMediaQuery('(prefers-reduced-motion: reduce)');
  const [origin] = RECOMMENDED_ROUTE[0];
  const destination = RECOMMENDED_ROUTE[RECOMMENDED_ROUTE.length - 1][3];

  return (
    <Box
      role="img"
      aria-label="Illustration: three alternative truck routes with weather-risk checkpoints, one marked as recommended"
      sx={{ position: 'relative', width: '100%', maxWidth: 520, mx: 'auto', aspectRatio: '4 / 3' }}
    >
      <Box sx={{ position: 'absolute', inset: 0, borderRadius: 5, ...GLASS_SURFACE }} />
      <Box
        component="svg"
        viewBox={`0 0 ${VIEWBOX.width} ${VIEWBOX.height}`}
        sx={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
      >
        <defs>
          <linearGradient id="recommended-route" x1="0" y1="1" x2="1" y2="0">
            <stop offset="0%" stopColor={LANDING_COLORS.cyan} />
            <stop offset="100%" stopColor={LANDING_COLORS.amber} />
          </linearGradient>
          <filter id="route-glow" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="6" />
          </filter>
        </defs>

        {ALTERNATIVE_ROUTES.map((route, index) => (
          <path
            key={index}
            d={toPathData(route)}
            fill="none"
            stroke="rgba(255, 255, 255, 0.28)"
            strokeWidth={4}
            strokeLinecap="round"
            strokeDasharray="2 10"
          />
        ))}

        <path d={RECOMMENDED_PATH} fill="none" stroke="url(#recommended-route)" strokeWidth={12} opacity={0.35} filter="url(#route-glow)" />
        <path d={RECOMMENDED_PATH} fill="none" stroke="url(#recommended-route)" strokeWidth={6} strokeLinecap="round" />

        {CHECKPOINTS.map(({ segment, t, level }) => {
          const [cx, cy] = cubicPoint(RECOMMENDED_ROUTE[segment], t);
          return (
            <circle
              key={`${segment}-${t}`}
              cx={cx}
              cy={cy}
              r={7}
              fill={RISK_LEVEL_META[level].color}
              stroke="#ffffff"
              strokeWidth={2.5}
            />
          );
        })}

        <circle cx={origin[0]} cy={origin[1]} r={11} fill={LANDING_COLORS.cyan} stroke="#ffffff" strokeWidth={3} />
        <circle cx={destination[0]} cy={destination[1]} r={11} fill={LANDING_COLORS.amber} stroke="#ffffff" strokeWidth={3} />

        {!reduceMotion && (
          <g>
            <rect x={-11} y={-7} width={22} height={14} rx={4} fill="#ffffff" />
            <rect x={3} y={-5} width={6} height={5} rx={1} fill={LANDING_COLORS.teal} />
            <animateMotion dur="9s" repeatCount="indefinite" rotate="auto" path={RECOMMENDED_PATH} />
          </g>
        )}
      </Box>

      <FloatingCard delay="0s" sx={{ top: '6%', left: '5%' }}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <StarIcon sx={{ color: LANDING_COLORS.amber, fontSize: 18 }} />
          <Typography sx={{ fontWeight: 700, fontSize: 13 }}>Recommended route</Typography>
        </Stack>
        <Typography sx={{ fontSize: 12, opacity: 0.75 }}>Fewest high-risk miles</Typography>
      </FloatingCard>

      <FloatingCard delay="1.5s" sx={{ bottom: '8%', right: '5%' }}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <ThunderstormIcon sx={{ color: RISK_LEVEL_META.high.color, fontSize: 18 }} />
          <AcUnitIcon sx={{ color: LANDING_COLORS.cyan, fontSize: 18 }} />
          <Typography sx={{ fontWeight: 700, fontSize: 13 }}>Storm on the alternative</Typography>
        </Stack>
        <Typography sx={{ fontSize: 12, opacity: 0.75 }}>Checked at your arrival time</Typography>
      </FloatingCard>

      <Box
        sx={{
          position: 'absolute',
          left: percent(origin[0], VIEWBOX.width),
          top: percent(origin[1] + 22, VIEWBOX.height),
          transform: 'translateX(-30%)',
          color: 'rgba(255, 255, 255, 0.8)',
          fontSize: 12,
          fontWeight: 600,
        }}
      >
        Origin
      </Box>
      <Box
        sx={{
          position: 'absolute',
          left: percent(destination[0], VIEWBOX.width),
          top: percent(destination[1] - 38, VIEWBOX.height),
          transform: 'translateX(-70%)',
          color: 'rgba(255, 255, 255, 0.8)',
          fontSize: 12,
          fontWeight: 600,
        }}
      >
        Destination
      </Box>
    </Box>
  );
}
