from django.db import models


class Trip(models.Model):
    """Persists each trip request + the computed plan, useful for debugging and replay."""
    created_at = models.DateTimeField(auto_now_add=True)
    current_location = models.CharField(max_length=255)
    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)
    cycle_hours_used = models.FloatField()
    start_time = models.DateTimeField()
    plan = models.JSONField(default=dict, blank=True)

    def __str__(self) -> str:
        return f"Trip #{self.pk}: {self.current_location} -> {self.pickup_location} -> {self.dropoff_location}"
