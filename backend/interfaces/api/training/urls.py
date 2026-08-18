from django.urls import path, re_path

from .views import (
    CourseMemberTrainingRecordView,
    CourseTrainingRecordView,
    MemberTrainingPlanView,
    TrainingPlanListView,
    TrainingRecordDetailView,
    TrainingRecordListView,
    TrainingRecordMediaDetailView,
    TrainingRecordMediaListView,
    TrainingRecordMediaOrderView,
)


app_name = "training"

urlpatterns = [
    path(
        "training-records",
        TrainingRecordListView.as_view(),
        name="training-record-list",
    ),
    re_path(
        r"^training-records/(?P<record_id>[1-9][0-9]*)$",
        TrainingRecordDetailView.as_view(),
        name="training-record-detail",
    ),
    re_path(
        r"^courses/(?P<course_id>[1-9][0-9]*)/training-record$",
        CourseTrainingRecordView.as_view(),
        name="course-training-record",
    ),
    re_path(
        r"^courses/(?P<course_id>[1-9][0-9]*)/members/(?P<member_id>[1-9][0-9]*)/training-record$",
        CourseMemberTrainingRecordView.as_view(),
        name="course-member-training-record",
    ),
    re_path(
        r"^training-records/(?P<record_id>[1-9][0-9]*)/media$",
        TrainingRecordMediaListView.as_view(),
        name="training-record-media-list",
    ),
    re_path(
        r"^training-records/(?P<record_id>[1-9][0-9]*)/media-order$",
        TrainingRecordMediaOrderView.as_view(),
        name="training-record-media-order",
    ),
    re_path(
        r"^training-records/(?P<record_id>[1-9][0-9]*)/media/(?P<media_id>[1-9][0-9]*)$",
        TrainingRecordMediaDetailView.as_view(),
        name="training-record-media-detail",
    ),
    path(
        "training-plans",
        TrainingPlanListView.as_view(),
        name="training-plan-list",
    ),
    path(
        "members/<int:member_id>/training-plan",
        MemberTrainingPlanView.as_view(),
        name="member-training-plan",
    ),
]
