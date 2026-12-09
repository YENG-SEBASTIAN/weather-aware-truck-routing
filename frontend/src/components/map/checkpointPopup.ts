import { RISK_LEVEL_META } from '../../features/risk/riskLevels';
import type { Checkpoint, WeatherConditions } from '../../types/api';
import { formatDateTime, formatMiles } from '../../utils/format';

const NO_FORECAST_COLOR = '#9e9e9e';

type Driver = Checkpoint['drivers'][number];

const CONDITION_ROWS: Array<{
  label: string;
  driver: Driver | null;
  format: (weather: WeatherConditions) => string;
}> = [
  { label: 'Wind', driver: 'wind', format: (w) => `${Math.round(w.wind_mph)} mph` },
  { label: 'Gusts', driver: null, format: (w) => `${Math.round(w.gust_mph)} mph` },
  { label: 'Rain', driver: 'rain', format: (w) => `${w.rain_in_per_hr.toFixed(2)} in/hr` },
  { label: 'Snow', driver: 'snow', format: (w) => `${w.snow_in_per_hr.toFixed(2)} in/hr` },
];

function element<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  text?: string,
  style?: Partial<CSSStyleDeclaration>,
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (style) Object.assign(node.style, style);
  return node;
}

function causeText(checkpoint: Checkpoint, weather: WeatherConditions): string {
  if (checkpoint.drivers.length === 0) return 'All conditions are below Moderate.';
  const parts = checkpoint.drivers.map((driver) => {
    const row = CONDITION_ROWS.find((candidate) => candidate.driver === driver);
    return row ? `${row.label.toLowerCase()} ${row.format(weather)}` : driver;
  });
  return `Caused by ${parts.join(' and ')}.`;
}

export function checkpointColor(checkpoint: Checkpoint): string {
  return checkpoint.risk_level ? RISK_LEVEL_META[checkpoint.risk_level].color : NO_FORECAST_COLOR;
}

export function buildCheckpointPopup(checkpoint: Checkpoint, isLast: boolean): HTMLElement {
  const root = element('div', undefined, { fontSize: '13px', lineHeight: '1.45', minWidth: '190px' });

  const heading = element('div', undefined, { display: 'flex', alignItems: 'center', gap: '6px' });
  heading.append(
    element('span', undefined, {
      width: '10px',
      height: '10px',
      borderRadius: '50%',
      background: checkpointColor(checkpoint),
      flexShrink: '0',
    }),
    element('strong', checkpoint.risk_level ? RISK_LEVEL_META[checkpoint.risk_level].label : 'No forecast'),
  );

  const place = checkpoint.index === 0 ? 'Origin' : isLast ? 'Destination' : `Checkpoint ${checkpoint.index}`;
  root.append(
    heading,
    element('div', `${place} · ${formatMiles(checkpoint.mile)}`, { color: '#555' }),
    element('div', `ETA ${formatDateTime(checkpoint.eta)}`, { color: '#555', marginBottom: '6px' }),
  );

  const { weather } = checkpoint;
  if (!weather) {
    root.append(element('div', 'This ETA is beyond the 16-day weather forecast.'));
    return root;
  }

  const table = element('table', undefined, { borderCollapse: 'collapse', width: '100%' });
  for (const row of CONDITION_ROWS) {
    const isDriver = row.driver !== null && checkpoint.drivers.includes(row.driver);
    const tr = element('tr', undefined, { fontWeight: isDriver ? '700' : '400' });
    tr.append(
      element('td', row.label, { padding: '1px 12px 1px 0', color: isDriver ? 'inherit' : '#555' }),
      element('td', row.format(weather), { padding: '1px 0', textAlign: 'right' }),
    );
    table.append(tr);
  }
  root.append(
    table,
    element('div', causeText(checkpoint, weather), { marginTop: '6px' }),
    element('div', 'Gusts are shown for context and are not scored.', { color: '#777', fontSize: '11px' }),
  );
  return root;
}
