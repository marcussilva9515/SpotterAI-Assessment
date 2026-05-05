from django.urls import path

from trips.views import generate_trip


urlpatterns = [
    path("trips/", generate_trip, name="generate_trip"),
]
