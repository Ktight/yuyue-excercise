from django.urls import re_path

from .views import (
    CourseCancellationView, CourseDetailView, CourseListView,
    CourseMediaDetailView, CourseMediaListView,
    VenueAvailabilityView, VenueCourseListView,
)


app_name = "scheduling"

_ID = r"(?P<{}>[1-9][0-9]*)"

urlpatterns = [
    re_path(r"^courses$", CourseListView.as_view(), name="course-list"),
    re_path(rf"^courses/{_ID.format('course_id')}$", CourseDetailView.as_view(), name="course-detail"),
    re_path(rf"^courses/{_ID.format('course_id')}/cancellation$", CourseCancellationView.as_view(), name="course-cancellation"),
    re_path(rf"^courses/{_ID.format('course_id')}/media$", CourseMediaListView.as_view(), name="course-media-list"),
    re_path(rf"^courses/{_ID.format('course_id')}/media/{_ID.format('media_id')}$", CourseMediaDetailView.as_view(), name="course-media-detail"),
    re_path(rf"^venues/{_ID.format('venue_id')}/availability$", VenueAvailabilityView.as_view(), name="venue-availability"),
    re_path(rf"^venues/{_ID.format('venue_id')}/courses$", VenueCourseListView.as_view(), name="venue-course-list"),
]
