import type { Segment, TripPlan } from "../api/types";

interface Props {
  plan: TripPlan;
}

const STATUS_COLORS: Record<string, string> = {
  DRIVING: "bg-blue-500/20 text-blue-300 border-blue-500/40",
  ON_DUTY: "bg-amber/20 text-amber border-amber/40",
  OFF: "bg-gray-500/20 text-gray-300 border-gray-500/40",
  SLEEPER: "bg-violet-500/20 text-violet-300 border-violet-500/40",
};

const STATUS_LABEL: Record<string, string> = {
  DRIVING: "Drive",
  ON_DUTY: "On Duty",
  OFF: "Off",
  SLEEPER: "Sleeper",
};

export function StopsList({ plan }: Props) {
  // Show only "events" — non-driving segments where the driver actually stopped or started something.
  const events = plan.segments.filter((s) => s.status !== "DRIVING" || s.note !== "");

  return (
    <div className="bg-ink-800 border border-ink-700 rounded-lg overflow-hidden">
      <div className="px-4 py-2.5 border-b border-ink-700 text-sm font-semibold text-white">
        Trip timeline ({events.length} events)
      </div>
      <div className="max-h-[460px] overflow-y-auto">
        <table className="w-full text-xs">
          <thead className="text-gray-500 uppercase tracking-wider">
            <tr className="border-b border-ink-700">
              <th className="text-left px-3 py-2">When</th>
              <th className="text-left px-2 py-2">Status</th>
              <th className="text-right px-2 py-2">Dur</th>
              <th className="text-left px-3 py-2">Where / Note</th>
            </tr>
          </thead>
          <tbody className="text-gray-200">
            {events.map((e, i) => (
              <EventRow key={i} segment={e} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function EventRow({ segment }: { segment: Segment }) {
  const start = new Date(segment.start);
  return (
    <tr className="border-b border-ink-700/50 hover:bg-ink-700/40">
      <td className="px-3 py-1.5 font-mono text-gray-400">
        {start.toLocaleString("en-US", {
          month: "short",
          day: "numeric",
          hour: "2-digit",
          minute: "2-digit",
          hour12: false,
          timeZone: "UTC",
        })}
      </td>
      <td className="px-2 py-1.5">
        <span
          className={`inline-block px-1.5 py-0.5 rounded border text-[10px] font-semibold ${STATUS_COLORS[segment.status]}`}
        >
          {STATUS_LABEL[segment.status]}
        </span>
      </td>
      <td className="px-2 py-1.5 text-right font-mono text-gray-400">
        {segment.duration_h.toFixed(2)}h
      </td>
      <td className="px-3 py-1.5">
        <div className="text-gray-200">{segment.location}</div>
        {segment.note && <div className="text-gray-500 text-[11px]">{segment.note}</div>}
      </td>
    </tr>
  );
}
