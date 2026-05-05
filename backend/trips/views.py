from datetime import datetime, timezone

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from trips import routing
from trips.hos import Leg, plan_trip, split_by_day
from trips.models import Trip
from trips.serializers import TripRequestSerializer


@api_view(["POST"])
def generate_trip(request):
    serializer = TripRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    payload = serializer.validated_data

    start_time = payload.get("start_time") or datetime.now(timezone.utc)

    # Geocode all three locations.
    try:
        current_geo = routing.geocode(payload["current_location"])
        pickup_geo = routing.geocode(payload["pickup_location"])
        dropoff_geo = routing.geocode(payload["dropoff_location"])
    except routing.RoutingError as e:
        return Response({"detail": f"Geocoding failed: {e}"}, status=status.HTTP_400_BAD_REQUEST)

    # Two route legs: current -> pickup, pickup -> dropoff.
    try:
        leg1 = routing.route([current_geo, pickup_geo])
        leg2 = routing.route([pickup_geo, dropoff_geo])
    except routing.RoutingError as e:
        return Response({"detail": f"Routing failed: {e}"}, status=status.HTTP_502_BAD_GATEWAY)

    segments = plan_trip(
        start_time=start_time,
        current_location=current_geo.label,
        pickup_location=pickup_geo.label,
        dropoff_location=dropoff_geo.label,
        cycle_hours_used=payload["cycle_hours_used"],
        leg_to_pickup=Leg(
            origin=current_geo.label,
            destination=pickup_geo.label,
            distance_mi=leg1.distance_mi,
            duration_h=leg1.duration_h,
        ),
        leg_to_dropoff=Leg(
            origin=pickup_geo.label,
            destination=dropoff_geo.label,
            distance_mi=leg2.distance_mi,
            duration_h=leg2.duration_h,
        ),
    )
    days = split_by_day(segments)

    plan = {
        "summary": {
            "total_distance_mi": round(leg1.distance_mi + leg2.distance_mi, 1),
            "total_drive_h": round(leg1.duration_h + leg2.duration_h, 2),
            "total_segments": len(segments),
            "total_days": len(days),
            "cycle_hours_used_at_start": payload["cycle_hours_used"],
        },
        "stops": [
            {"role": "current", "label": current_geo.label, "lon": current_geo.lon, "lat": current_geo.lat},
            {"role": "pickup", "label": pickup_geo.label, "lon": pickup_geo.lon, "lat": pickup_geo.lat},
            {"role": "dropoff", "label": dropoff_geo.label, "lon": dropoff_geo.lon, "lat": dropoff_geo.lat},
        ],
        "route": {
            "leg_to_pickup": {
                "distance_mi": round(leg1.distance_mi, 1),
                "duration_h": round(leg1.duration_h, 2),
                "geometry": leg1.geometry,
            },
            "leg_to_dropoff": {
                "distance_mi": round(leg2.distance_mi, 1),
                "duration_h": round(leg2.duration_h, 2),
                "geometry": leg2.geometry,
            },
        },
        "segments": [s.to_dict() for s in segments],
        "days": [d.to_dict() for d in days],
    }

    Trip.objects.create(
        current_location=current_geo.label,
        pickup_location=pickup_geo.label,
        dropoff_location=dropoff_geo.label,
        cycle_hours_used=payload["cycle_hours_used"],
        start_time=start_time,
        plan=plan,
    )

    return Response(plan)
