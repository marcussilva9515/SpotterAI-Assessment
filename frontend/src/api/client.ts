import axios from "axios";
import type { TripPlan, TripRequest } from "./types";

const baseURL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export const apiClient = axios.create({
  baseURL,
  timeout: 30_000,
});

export async function planTrip(req: TripRequest): Promise<TripPlan> {
  const { data } = await apiClient.post<TripPlan>("/api/trips/", req);
  return data;
}
