from django.urls import path

from .views import (
    StudentClassRecordDetailView,
    StudentClassRecordListView,
    StudentHomeView,
    StudentProfileView,
    StudentTrainingPlanDetailView,
    StudentTrainingPlanListView,
)


urlpatterns = [
    path('home/', StudentHomeView.as_view(), name='student-home'),
    path('profile/', StudentProfileView.as_view(), name='student-profile'),
    path(
        'class-records/',
        StudentClassRecordListView.as_view(),
        name='student-class-record-list',
    ),
    path(
        'class-records/<int:record_id>/',
        StudentClassRecordDetailView.as_view(),
        name='student-class-record-detail',
    ),
    path(
        'training-plans/',
        StudentTrainingPlanListView.as_view(),
        name='student-training-plan-list',
    ),
    path(
        'training-plans/<int:plan_id>/',
        StudentTrainingPlanDetailView.as_view(),
        name='student-training-plan-detail',
    ),
]
