from django.urls import path

from .views import (
    CoachAssignmentView,
    CoachCredentialsView,
    CoachDetailView,
    CoachListView,
    MemberDetailView,
    MemberListView,
    MemberTrainingProfileView,
)
from .registration_views import (
    MemberRegistrationApplicationApprovalView,
    MemberRegistrationApplicationCollectionView,
    MemberRegistrationApplicationRejectionView,
)


app_name = "people"

urlpatterns = [
    path(
        "member-registration-applications",
        MemberRegistrationApplicationCollectionView.as_view(),
        name="member-registration-application-list",
    ),
    path(
        "member-registration-applications/<int:application_id>/approval",
        MemberRegistrationApplicationApprovalView.as_view(),
        name="member-registration-application-approval",
    ),
    path(
        "member-registration-applications/<int:application_id>/rejection",
        MemberRegistrationApplicationRejectionView.as_view(),
        name="member-registration-application-rejection",
    ),
    path("coaches", CoachListView.as_view(), name="coach-list"),
    path("coaches/<int:coach_id>", CoachDetailView.as_view(), name="coach-detail"),
    path("coaches/<int:coach_id>/credentials", CoachCredentialsView.as_view(), name="coach-credentials"),
    path("members", MemberListView.as_view(), name="member-list"),
    path("members/<int:member_id>", MemberDetailView.as_view(), name="member-detail"),
    path("members/<int:member_id>/training-profile", MemberTrainingProfileView.as_view(), name="member-training-profile"),
    path("members/<int:member_id>/coach-assignment", CoachAssignmentView.as_view(), name="coach-assignment"),
]
