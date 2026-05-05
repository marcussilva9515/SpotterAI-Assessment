import { useEffect } from "react";
import { MapContainer, TileLayer, Polyline, CircleMarker, Tooltip, useMap } from "react-leaflet";
import L from "leaflet";
import type { TripPlan } from "../api/types";

interface Props {
  plan: TripPlan;
}

const STOP_COLORS: Record<string, string> = {
  current: "#60a5fa",  // blue
  pickup: "#34d399",   // green
  dropoff: "#f87171",  // red
};

export function MapPanel({ plan }: Props) {
  // Build polylines from route geometry. Geometry is [lon, lat]; Leaflet wants [lat, lon].
  const leg1Latlngs: L.LatLngTuple[] = plan.route.leg_to_pickup.geometry.map(
    ([lon, lat]) => [lat, lon],
  );
  const leg2Latlngs: L.LatLngTuple[] = plan.route.leg_to_dropoff.geometry.map(
    ([lon, lat]) => [lat, lon],
  );

  const allBounds: L.LatLngTuple[] = plan.stops.map((s) => [s.lat, s.lon]);

  return (
    <div className="bg-ink-800 border border-ink-700 rounded-lg overflow-hidden h-[460px]">
      <MapContainer
        bounds={L.latLngBounds(allBounds).pad(0.2)}
        className="h-full w-full"
        scrollWheelZoom={true}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{y}/{x}.png"
        />
        <FitBounds bounds={allBounds} />

        <Polyline positions={leg1Latlngs} pathOptions={{ color: "#34d399", weight: 4, opacity: 0.85 }} />
        <Polyline positions={leg2Latlngs} pathOptions={{ color: "#f87171", weight: 4, opacity: 0.85 }} />

        {plan.stops.map((stop) => (
          <CircleMarker
            key={stop.role}
            center={[stop.lat, stop.lon]}
            radius={9}
            pathOptions={{
              color: "#0f141b",
              weight: 2,
              fillColor: STOP_COLORS[stop.role],
              fillOpacity: 1,
            }}
          >
            <Tooltip permanent direction="top" offset={[0, -10]} className="map-tooltip">
              <div className="text-xs">
                <div className="font-bold uppercase tracking-wider text-amber">{stop.role}</div>
                <div>{stop.label}</div>
              </div>
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>

      <style>{`
        .leaflet-tooltip.map-tooltip {
          background: #161c25;
          border: 1px solid #2a3340;
          color: #e7ecf2;
          box-shadow: 0 4px 14px rgba(0,0,0,0.45);
        }
        .leaflet-tooltip.map-tooltip::before { display: none; }
      `}</style>
    </div>
  );
}

function FitBounds({ bounds }: { bounds: L.LatLngTuple[] }) {
  const map = useMap();
  useEffect(() => {
    if (bounds.length === 0) return;
    map.fitBounds(L.latLngBounds(bounds).pad(0.2));
  }, [map, bounds]);
  return null;
}
