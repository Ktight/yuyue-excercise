from django.urls import path

from .views import VenueDetailView, VenueListView


app_name = "venues"

urlpatterns = [
    path("venues", VenueListView.as_view(), name="venue-list"),
    path("venues/<int:venue_id>", VenueDetailView.as_view(), name="venue-detail"),
]

