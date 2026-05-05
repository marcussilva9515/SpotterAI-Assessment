from rest_framework import serializers


class TripRequestSerializer(serializers.Serializer):
    current_location = serializers.CharField(max_length=255)
    pickup_location = serializers.CharField(max_length=255)
    dropoff_location = serializers.CharField(max_length=255)
    cycle_hours_used = serializers.FloatField(min_value=0.0, max_value=70.0)
    start_time = serializers.DateTimeField(required=False)

    def validate(self, attrs):
        for field in ("current_location", "pickup_location", "dropoff_location"):
            if not attrs[field].strip():
                raise serializers.ValidationError({field: "must not be empty"})
        return attrs
