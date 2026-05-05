export type DutyStatus = "OFF" | "SLEEPER" | "DRIVING" | "ON_DUTY";

export interface TripRequest {
  current_location: string;
  pickup_location: string;
  dropoff_location: string;
  cycle_hours_used: number;
  start_time?: string; // ISO 8601, optional
}

export interface Stop {
  role: "current" | "pickup" | "dropoff";
  label: string;
  lon: number;
  lat: number;
}

export interface RouteLeg {
  distance_mi: number;
  duration_h: number;
  geometry: [number, number][]; // [lon, lat] pairs
}

export interface Segment {
  start: string; // ISO datetime
  end: string;
  status: DutyStatus;
  location: string;
  note: string;
  duration_h: number;
  miles: number;
}

export interface DayLog {
  date: string; // ISO date "YYYY-MM-DD"
  segments: Segment[];
  totals_h: Record<DutyStatus, number>;
  miles: number;
}

export interface TripPlan {
  summary: {
    total_distance_mi: number;
    total_drive_h: number;
    total_segments: number;
    total_days: number;
    cycle_hours_used_at_start: number;
  };
  stops: Stop[];
  route: {
    leg_to_pickup: RouteLeg;
    leg_to_dropoff: RouteLeg;
  };
  segments: Segment[];
  days: DayLog[];
}
