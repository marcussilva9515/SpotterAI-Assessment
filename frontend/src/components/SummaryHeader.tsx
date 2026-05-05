import type { TripPlan } from "../api/types";

interface Props {
  plan: TripPlan;
}

export function SummaryHeader({ plan }: Props) {
  const { summary } = plan;
  return (
    <div className="bg-ink-800 border border-ink-700 rounded-lg p-4 grid grid-cols-2 md:grid-cols-5 gap-4">
      <Stat label="Total distance" value={`${summary.total_distance_mi.toFixed(0)} mi`} accent="amber" />
      <Stat label="Drive time" value={`${summary.total_drive_h.toFixed(1)} h`} />
      <Stat label="Days on road" value={String(summary.total_days)} />
      <Stat label="Cycle used (start)" value={`${summary.cycle_hours_used_at_start.toFixed(1)} / 70 h`} />
      <Stat label="Plan segments" value={String(summary.total_segments)} />
    </div>
  );
}

function Stat({ label, value, accent }: { label: string; value: string; accent?: "amber" }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-widest text-gray-500">{label}</div>
      <div
        className={`text-xl font-semibold font-mono ${accent === "amber" ? "text-amber" : "text-white"}`}
      >
        {value}
      </div>
    </div>
  );
}
