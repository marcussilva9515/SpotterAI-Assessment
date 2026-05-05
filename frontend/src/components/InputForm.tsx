import { useState, type FormEvent } from "react";
import type { TripRequest } from "../api/types";

interface Props {
  onSubmit: (req: TripRequest) => void;
  loading: boolean;
}

const SAMPLES: TripRequest[] = [
  {
    current_location: "Chicago, IL",
    pickup_location: "Indianapolis, IN",
    dropoff_location: "Atlanta, GA",
    cycle_hours_used: 10,
  },
  {
    current_location: "Los Angeles, CA",
    pickup_location: "Phoenix, AZ",
    dropoff_location: "Denver, CO",
    cycle_hours_used: 32,
  },
  {
    current_location: "Seattle, WA",
    pickup_location: "Portland, OR",
    dropoff_location: "Boise, ID",
    cycle_hours_used: 0,
  },
];

export function InputForm({ onSubmit, loading }: Props) {
  const [current, setCurrent] = useState("Chicago, IL");
  const [pickup, setPickup] = useState("Indianapolis, IN");
  const [dropoff, setDropoff] = useState("Atlanta, GA");
  const [cycle, setCycle] = useState(10);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit({
      current_location: current,
      pickup_location: pickup,
      dropoff_location: dropoff,
      cycle_hours_used: cycle,
    });
  };

  const loadSample = (s: TripRequest) => {
    setCurrent(s.current_location);
    setPickup(s.pickup_location);
    setDropoff(s.dropoff_location);
    setCycle(s.cycle_hours_used);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-ink-800 border border-ink-700 rounded-lg p-5 space-y-4"
    >
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-white">Trip details</h2>
        <div className="flex gap-1.5">
          {SAMPLES.map((s, i) => (
            <button
              key={i}
              type="button"
              onClick={() => loadSample(s)}
              className="text-xs px-2 py-1 rounded bg-ink-700 hover:bg-ink-600 text-gray-300 transition-colors"
              title={`${s.current_location} → ${s.pickup_location} → ${s.dropoff_location}`}
            >
              Sample {i + 1}
            </button>
          ))}
        </div>
      </div>

      <Field label="Current location">
        <input
          type="text"
          required
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
          placeholder="e.g. Chicago, IL"
          className="input"
        />
      </Field>

      <Field label="Pickup location">
        <input
          type="text"
          required
          value={pickup}
          onChange={(e) => setPickup(e.target.value)}
          placeholder="e.g. Indianapolis, IN"
          className="input"
        />
      </Field>

      <Field label="Dropoff location">
        <input
          type="text"
          required
          value={dropoff}
          onChange={(e) => setDropoff(e.target.value)}
          placeholder="e.g. Atlanta, GA"
          className="input"
        />
      </Field>

      <Field label={`Current cycle used (hrs out of 70): ${cycle}`}>
        <input
          type="range"
          min={0}
          max={70}
          step={0.5}
          value={cycle}
          onChange={(e) => setCycle(Number(e.target.value))}
          className="w-full accent-amber"
        />
        <div className="flex justify-between text-xs text-gray-500 mt-1">
          <span>0</span>
          <span>35</span>
          <span>70</span>
        </div>
      </Field>

      <button
        type="submit"
        disabled={loading}
        className="w-full py-2.5 rounded bg-amber text-ink-950 font-semibold hover:bg-amber/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {loading ? "Planning trip..." : "Plan trip"}
      </button>

      <style>{`
        .input {
          width: 100%;
          background: #0f141b;
          border: 1px solid #2a3340;
          color: #e7ecf2;
          border-radius: 4px;
          padding: 8px 10px;
          font-size: 14px;
          outline: none;
          transition: border-color 0.15s;
        }
        .input:focus {
          border-color: #f5b400;
        }
      `}</style>
    </form>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="block text-xs uppercase tracking-wide text-gray-400 mb-1.5">{label}</span>
      {children}
    </label>
  );
}
