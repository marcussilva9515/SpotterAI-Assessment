import type { DayLog, DutyStatus } from "../api/types";

interface Props {
  day: DayLog;
}

// Visual layout constants — chosen to match FMCSA paper log proportions.
const ROW_LABELS: Record<DutyStatus, string> = {
  OFF: "Off Duty",
  SLEEPER: "Sleeper Berth",
  DRIVING: "Driving",
  ON_DUTY: "On Duty (Not Driving)",
};
const ROW_ORDER: DutyStatus[] = ["OFF", "SLEEPER", "DRIVING", "ON_DUTY"];

const VB_WIDTH = 1100;
const VB_HEIGHT = 320;
const LEFT_LABEL_W = 150;
const RIGHT_TOTAL_W = 60;
const GRID_W = VB_WIDTH - LEFT_LABEL_W - RIGHT_TOTAL_W;
const GRID_H = 200;
const TOP_PAD = 30;
const ROW_H = GRID_H / 4;
const HOUR_W = GRID_W / 24;
const QUARTER_W = HOUR_W / 4;

export function DayLogSheet({ day }: Props) {
  // Build a flat array of {start_h, end_h, status} where the hours are floats 0..24
  // measured from midnight of THIS day's date. Segments may not align to quarter-hour boundaries
  // exactly — that's fine, SVG floats handle it.
  const dayStart = new Date(`${day.date}T00:00:00Z`);
  const segs = day.segments
    .map((s) => {
      const startH = (new Date(s.start).getTime() - dayStart.getTime()) / 3_600_000;
      const endH = (new Date(s.end).getTime() - dayStart.getTime()) / 3_600_000;
      return { startH, endH, status: s.status, location: s.location, note: s.note };
    })
    .filter((s) => s.endH > 0 && s.startH < 24);

  return (
    <div className="bg-white text-ink-950 rounded-lg shadow-lg overflow-hidden">
      <div className="px-5 py-3 border-b border-gray-200 flex items-center justify-between flex-wrap gap-2">
        <div>
          <div className="font-bold text-sm tracking-wider uppercase">Driver's Daily Log</div>
          <div className="text-xs text-gray-600">{formatDate(day.date)}</div>
        </div>
        <div className="text-xs text-gray-700 grid grid-cols-4 gap-x-4 gap-y-1">
          <Total label="Total Miles" value={day.miles.toFixed(0)} />
          <Total label="Drive" value={day.totals_h.DRIVING.toFixed(2)} />
          <Total label="On Duty" value={(day.totals_h.DRIVING + day.totals_h.ON_DUTY).toFixed(2)} />
          <Total
            label="Off / Sleeper"
            value={(day.totals_h.OFF + day.totals_h.SLEEPER).toFixed(2)}
          />
        </div>
      </div>

      <svg
        viewBox={`0 0 ${VB_WIDTH} ${VB_HEIGHT}`}
        className="w-full block bg-white"
        preserveAspectRatio="xMidYMid meet"
      >
        {/* Hour labels above the grid */}
        {Array.from({ length: 25 }).map((_, h) => {
          const x = LEFT_LABEL_W + h * HOUR_W;
          const label = h === 0 || h === 24 ? "Midnight" : h === 12 ? "Noon" : String(h);
          return (
            <text
              key={`h-${h}`}
              x={x}
              y={TOP_PAD - 8}
              textAnchor="middle"
              fontSize="9"
              fill="#0a0e14"
              fontFamily="ui-sans-serif, system-ui"
            >
              {label}
            </text>
          );
        })}

        {/* Row labels on the left */}
        {ROW_ORDER.map((status, i) => (
          <text
            key={`rl-${status}`}
            x={LEFT_LABEL_W - 6}
            y={TOP_PAD + i * ROW_H + ROW_H / 2 + 3}
            textAnchor="end"
            fontSize="10"
            fontWeight={600}
            fill="#0a0e14"
          >
            {(i + 1) + ". " + ROW_LABELS[status]}
          </text>
        ))}

        {/* Grid: 4 row separators */}
        {Array.from({ length: 5 }).map((_, i) => (
          <line
            key={`hsep-${i}`}
            x1={LEFT_LABEL_W}
            x2={LEFT_LABEL_W + GRID_W}
            y1={TOP_PAD + i * ROW_H}
            y2={TOP_PAD + i * ROW_H}
            stroke="#0a0e14"
            strokeWidth={i === 0 || i === 4 ? 1.4 : 0.8}
          />
        ))}

        {/* Vertical hour lines (heavier) and quarter-hour ticks (light) */}
        {Array.from({ length: 24 * 4 + 1 }).map((_, q) => {
          const x = LEFT_LABEL_W + q * QUARTER_W;
          const isHour = q % 4 === 0;
          // For quarter ticks, only draw small marks at top and bottom of each row
          if (isHour) {
            return (
              <line
                key={`v-${q}`}
                x1={x}
                x2={x}
                y1={TOP_PAD}
                y2={TOP_PAD + GRID_H}
                stroke="#0a0e14"
                strokeWidth={0.7}
              />
            );
          }
          // Quarter ticks: short marks at top and bottom of EACH row (FMCSA style)
          return ROW_ORDER.map((_s, ri) => (
            <g key={`qg-${q}-${ri}`}>
              <line
                x1={x}
                x2={x}
                y1={TOP_PAD + ri * ROW_H}
                y2={TOP_PAD + ri * ROW_H + 4}
                stroke="#0a0e14"
                strokeWidth={0.4}
              />
              <line
                x1={x}
                x2={x}
                y1={TOP_PAD + (ri + 1) * ROW_H - 4}
                y2={TOP_PAD + (ri + 1) * ROW_H}
                stroke="#0a0e14"
                strokeWidth={0.4}
              />
            </g>
          ));
        })}

        {/* Right-edge totals header */}
        <text
          x={LEFT_LABEL_W + GRID_W + RIGHT_TOTAL_W / 2}
          y={TOP_PAD - 8}
          textAnchor="middle"
          fontSize="9"
          fontWeight={600}
          fill="#0a0e14"
        >
          Total
        </text>

        {/* Per-row totals on the right */}
        {ROW_ORDER.map((status, i) => (
          <text
            key={`rt-${status}`}
            x={LEFT_LABEL_W + GRID_W + RIGHT_TOTAL_W / 2}
            y={TOP_PAD + i * ROW_H + ROW_H / 2 + 4}
            textAnchor="middle"
            fontSize="11"
            fontFamily="ui-monospace, monospace"
            fontWeight={600}
            fill="#0a0e14"
          >
            {day.totals_h[status].toFixed(2)}
          </text>
        ))}

        {/* The status lines themselves */}
        {(() => {
          const elements: React.ReactNode[] = [];
          for (let i = 0; i < segs.length; i++) {
            const s = segs[i];
            const rowIndex = ROW_ORDER.indexOf(s.status);
            const y = TOP_PAD + rowIndex * ROW_H + ROW_H / 2;
            const x1 = LEFT_LABEL_W + clamp(s.startH, 0, 24) * HOUR_W;
            const x2 = LEFT_LABEL_W + clamp(s.endH, 0, 24) * HOUR_W;
            // Horizontal status line
            elements.push(
              <line
                key={`seg-${i}`}
                x1={x1}
                x2={x2}
                y1={y}
                y2={y}
                stroke="#1d4ed8"
                strokeWidth={2}
                strokeLinecap="square"
              />,
            );
            // Vertical connector to next segment if same day
            if (i < segs.length - 1) {
              const next = segs[i + 1];
              const nextRow = ROW_ORDER.indexOf(next.status);
              if (nextRow !== rowIndex && Math.abs(s.endH - next.startH) < 0.001 && s.endH <= 24) {
                const yNext = TOP_PAD + nextRow * ROW_H + ROW_H / 2;
                elements.push(
                  <line
                    key={`conn-${i}`}
                    x1={x2}
                    x2={x2}
                    y1={y}
                    y2={yNext}
                    stroke="#1d4ed8"
                    strokeWidth={2}
                  />,
                );
              }
            }
          }
          return elements;
        })()}

        {/* Remarks band: small vertical ticks at each duty change with label */}
        <g transform={`translate(${LEFT_LABEL_W}, ${TOP_PAD + GRID_H + 8})`}>
          <line x1={0} x2={GRID_W} y1={0} y2={0} stroke="#0a0e14" strokeWidth={0.6} />
          <text x={-6} y={4} fontSize="9" textAnchor="end" fontWeight={600} fill="#0a0e14">
            Remarks
          </text>
          {dedupeRemarks(segs).map((r, i) => {
            const x = clamp(r.atH, 0, 24) * HOUR_W;
            return (
              <g key={`r-${i}`} transform={`translate(${x}, 0)`}>
                <line y1={-4} y2={4} stroke="#0a0e14" strokeWidth={0.6} />
                <text
                  x={2}
                  y={14}
                  fontSize="8"
                  fill="#0a0e14"
                  transform="rotate(35)"
                  fontFamily="ui-sans-serif, system-ui"
                >
                  {r.label}
                </text>
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}

function clamp(n: number, lo: number, hi: number) {
  return Math.max(lo, Math.min(hi, n));
}

function formatDate(iso: string): string {
  const d = new Date(`${iso}T00:00:00Z`);
  return d.toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
    timeZone: "UTC",
  });
}

function Total({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-right">
      <div className="text-[10px] uppercase tracking-wider text-gray-500">{label}</div>
      <div className="font-mono font-semibold">{value}</div>
    </div>
  );
}

interface RemarkPoint {
  atH: number;
  label: string;
}

function dedupeRemarks(
  segs: { startH: number; endH: number; status: DutyStatus; location: string; note: string }[],
): RemarkPoint[] {
  const out: RemarkPoint[] = [];
  let lastLabel = "";
  for (const s of segs) {
    const label = s.note ? `${s.location} — ${s.note}` : s.location;
    if (label === lastLabel) continue;
    out.push({ atH: s.startH, label });
    lastLabel = label;
  }
  return out;
}
