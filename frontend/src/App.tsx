import { useState } from "react";
import toast, { Toaster } from "react-hot-toast";
import { isAxiosError } from "axios";
import { planTrip } from "./api/client";
import type { TripPlan, TripRequest } from "./api/types";
import { InputForm } from "./components/InputForm";
import { MapPanel } from "./components/MapPanel";
import { SummaryHeader } from "./components/SummaryHeader";
import { StopsList } from "./components/StopsList";
import { DayLogSheet } from "./components/DayLogSheet";

function App() {
  const [plan, setPlan] = useState<TripPlan | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(req: TripRequest) {
    setLoading(true);
    setPlan(null); // clear stale plan so a failure doesn't leave an old map on screen
    try {
      const result = await planTrip(req);
      setPlan(result);
      toast.success(`Plan ready: ${result.summary.total_days} day(s), ${result.summary.total_distance_mi.toFixed(0)} mi`);
    } catch (err: unknown) {
      const msg =
        isAxiosError(err) && err.response?.data?.detail
          ? String(err.response.data.detail)
          : err instanceof Error
            ? err.message
            : "Unknown error";
      toast.error(`Failed to plan trip: ${msg}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-ink-950 text-gray-100">
      <Toaster
        position="top-right"
        toastOptions={{
          style: { background: "#161c25", color: "#e7ecf2", border: "1px solid #2a3340" },
        }}
      />
      <header className="border-b border-ink-700 bg-ink-900">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded bg-amber text-ink-950 flex items-center justify-center font-black">
              ELD
            </div>
            <div>
              <div className="font-bold text-white tracking-tight">Trip Planner & Daily Log Generator</div>
              <div className="text-xs text-gray-500">FMCSA HOS-compliant · 70hr/8day property carrier</div>
            </div>
          </div>
          <a
            href="https://www.fmcsa.dot.gov/regulations/hours-of-service"
            target="_blank"
            rel="noreferrer"
            className="text-xs text-gray-500 hover:text-amber transition-colors"
          >
            FMCSA HOS reference ↗
          </a>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-[360px_1fr] gap-6">
          <InputForm onSubmit={handleSubmit} loading={loading} />
          {plan ? (
            <MapPanel plan={plan} />
          ) : (
            <EmptyMapState />
          )}
        </div>

        {plan && (
          <>
            <SummaryHeader plan={plan} />
            <div className="grid grid-cols-1 lg:grid-cols-[1fr_360px] gap-6">
              <div className="space-y-4">
                <h2 className="text-sm uppercase tracking-widest text-gray-400">
                  Daily logs ({plan.days.length})
                </h2>
                {plan.days.map((d) => (
                  <DayLogSheet key={d.date} day={d} />
                ))}
              </div>
              <StopsList plan={plan} />
            </div>
          </>
        )}
      </main>

      <footer className="text-center text-xs text-gray-600 py-6">
        Built for the Spotter AI assessment · Test data uses mock router when ORS_API_KEY is unset.
      </footer>
    </div>
  );
}

function EmptyMapState() {
  return (
    <div className="bg-ink-800 border border-dashed border-ink-700 rounded-lg h-[460px] flex items-center justify-center text-gray-500 text-sm">
      Plan a trip to see route, stops, and daily logs.
    </div>
  );
}

export default App;
