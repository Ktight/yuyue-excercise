from django.urls import path

from .views import (
    CoachAssignmentView,
    CoachDetailView,
    CoachListView,
    MemberDetailView,
    MemberListView,
    MemberTrainingProfileView,
)


app_name = "people"

urlpatterns = [
    path("coaches", CoachListView.as_view(), name="coach-list"),
    path("coaches/<int:coach_id>", CoachDetailView.as_view(), name="coach-detail"),
    path("members", MemberListView.as_view(), name="member-list"),
    path("members/<int:member_id>", MemberDetailView.as_view(), name="member-detail"),
    path("members/<int:member_id>/training-profile", MemberTrainingProfileView.as_view(), name="member-training-profile"),
    path("members/<int:member_id>/coach-assignment", CoachAssignmentView.as_view(), name="coach-assignment"),
]

