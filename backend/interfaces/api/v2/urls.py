from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .auth_views import (
    V2LoginView,
    V2PasswordView,
    V2ProfileView,
    V2TokenObtainPairView,
)
from .account_views import V2UserCollectionView
from .organization_views import (
    V2CompanyCollectionView, V2CompanyDetailView,
    V2RoomCollectionView, V2RoomDetailView,
    V2StoreCollectionView, V2StoreDetailView,
)
from .course_template_views import V2CourseTemplateCollectionView, V2CourseTemplateDetailView
from .student_views import V2MembershipChangeCollectionView, V2StudentCollectionView, V2StudentDetailView
from .assessment_views import V2AssessmentCollectionView, V2AssessmentDetailView
from .media_views import (
    V2LocalMediaContentView,
    V2MediaAccessView,
    V2MediaCollectionView,
)
from .scheduling_views import (
    V2AttendanceBatchView,
    V2AttendanceCollectionView,
    V2AttendanceCorrectionView,
    V2AttendanceStatsView,
    V2BookingCancelView,
    V2BookingCollectionView,
    V2StudentCheckInView,
    V2ScheduleCancelView,
    V2ScheduleCollectionView,
    V2ScheduleCompleteView,
    V2ScheduleDetailView,
    V2SchedulePublishView,
)
from .registration_views import (
    V2RegistrationApplicationCollectionView,
    V2RegistrationApplicationDetailView,
    V2RegistrationApprovalView,
    V2RegistrationEntryView,
    V2RegistrationRejectionView,
    V2RegistrationResultView,
)
from .root_views import V2ApiRootView
from .class_record_views import (
    V2BatchClassRecordView,
    V2ClassMediaCollectionView,
    V2ClassMediaDetailView,
    V2ClassRecordCollectionView,
    V2ClassRecordDetailView,
    V2ClassRecordUnlinkPlanView,
    V2ClassTemplateCollectionView,
    V2ClassTemplateDetailView,
)
from .training_plan_views import (
    V2TrainingPlanCollectionView,
    V2TrainingPlanCompleteView,
    V2TrainingPlanDetailView,
    V2TrainingPlanPauseView,
    V2TrainingPlanResumeView,
)
from .feedback_report_views import (
    V2StageReportCollectionView,
    V2StageReportDetailView,
    V2StageReportPreviewView,
    V2StageReportPublishView,
    V2StageReportRefreshView,
    V2StudentFeedbackCollectionView,
    V2StudentFeedbackDetailView,
)
from .analytics_views import (
    V2AlertCollectionView,
    V2AlertIgnoreView,
    V2AlertReadAllView,
    V2AlertReadView,
    V2DashboardView,
)


app_name = "v2"

urlpatterns = [
    path("", V2ApiRootView.as_view(), name="api-root"),
    path("token/", V2TokenObtainPairView.as_view(), name="token"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/login/", V2LoginView.as_view(), name="login"),
    path("auth/profile/", V2ProfileView.as_view(), name="profile"),
    path("auth/password/", V2PasswordView.as_view(), name="password"),
    path("registration-entries/<slug:registration_slug>/", V2RegistrationEntryView.as_view(), name="registration-entry"),
    path("registration-applications/", V2RegistrationApplicationCollectionView.as_view(), name="registration-applications"),
    path("registration-applications/<int:application_id>/", V2RegistrationApplicationDetailView.as_view(), name="registration-application-detail"),
    path("registration-applications/<int:application_id>/result/", V2RegistrationResultView.as_view(), name="registration-application-result"),
    path("registration-applications/<int:application_id>/approve/", V2RegistrationApprovalView.as_view(), name="registration-application-approve"),
    path("registration-applications/<int:application_id>/reject/", V2RegistrationRejectionView.as_view(), name="registration-application-reject"),
    path("media/images/", V2MediaCollectionView.as_view(), name="media-images"),
    path("media/content/", V2LocalMediaContentView.as_view(), name="media-content"),
    path("media/access/", V2MediaAccessView.as_view(), name="media-access"),
    path("users/", V2UserCollectionView.as_view(), name="users"),
    path("companies/", V2CompanyCollectionView.as_view(), name="companies"),
    path("companies/<int:company_id>/", V2CompanyDetailView.as_view(), name="company-detail"),
    path("stores/", V2StoreCollectionView.as_view(), name="stores"),
    path("stores/<int:store_id>/", V2StoreDetailView.as_view(), name="store-detail"),
    path("rooms/", V2RoomCollectionView.as_view(), name="rooms"),
    path("rooms/<int:room_id>/", V2RoomDetailView.as_view(), name="room-detail"),
    path("course-templates/", V2CourseTemplateCollectionView.as_view(), name="course-templates"),
    path("course-templates/<int:template_id>/", V2CourseTemplateDetailView.as_view(), name="course-template-detail"),
    path("students/", V2StudentCollectionView.as_view(), name="students"),
    path("students/<int:student_id>/", V2StudentDetailView.as_view(), name="student-detail"),
    path("students/<int:student_id>/membership-changes/", V2MembershipChangeCollectionView.as_view(), name="membership-changes"),
    path("students/<int:student_id>/assessments/", V2AssessmentCollectionView.as_view(), name="assessments"),
    path("students/<int:student_id>/assessments/<int:assessment_id>/", V2AssessmentDetailView.as_view(), name="assessment-detail"),
    path("schedules/", V2ScheduleCollectionView.as_view(), name="schedules"),
    path("schedules/<int:schedule_id>/", V2ScheduleDetailView.as_view(), name="schedule-detail"),
    path("schedules/<int:schedule_id>/publish/", V2SchedulePublishView.as_view(), name="schedule-publish"),
    path("schedules/<int:schedule_id>/cancel/", V2ScheduleCancelView.as_view(), name="schedule-cancel"),
    path("schedules/<int:schedule_id>/complete/", V2ScheduleCompleteView.as_view(), name="schedule-complete"),
    path("schedules/<int:schedule_id>/attendance/batch/", V2AttendanceBatchView.as_view(), name="attendance-batch"),
    path("bookings/", V2BookingCollectionView.as_view(), name="bookings"),
    path("bookings/<int:booking_id>/cancel/", V2BookingCancelView.as_view(), name="booking-cancel"),
    path("bookings/<int:booking_id>/check-in/", V2StudentCheckInView.as_view(), name="student-check-in"),
    path("attendance/", V2AttendanceCollectionView.as_view(), name="attendance"),
    path("attendance/stats/", V2AttendanceStatsView.as_view(), name="attendance-stats"),
    path("attendance/<int:attendance_id>/correct/", V2AttendanceCorrectionView.as_view(), name="attendance-correct"),
    path("class-records/", V2ClassRecordCollectionView.as_view(), name="class-records"),
    path("class-records/batch/", V2BatchClassRecordView.as_view(), name="class-records-batch"),
    path("class-records/<int:record_id>/", V2ClassRecordDetailView.as_view(), name="class-record-detail"),
    path("class-records/<int:record_id>/unlink-plan/", V2ClassRecordUnlinkPlanView.as_view(), name="class-record-unlink-plan"),
    path("class-records/<int:record_id>/media/", V2ClassMediaCollectionView.as_view(), name="class-media"),
    path("class-records/<int:record_id>/media/<int:media_id>/", V2ClassMediaDetailView.as_view(), name="class-media-detail"),
    path("class-templates/", V2ClassTemplateCollectionView.as_view(), name="class-templates"),
    path("class-templates/<int:template_id>/", V2ClassTemplateDetailView.as_view(), name="class-template-detail"),
    path("training-plans/", V2TrainingPlanCollectionView.as_view(), name="training-plans"),
    path("training-plans/<int:plan_id>/", V2TrainingPlanDetailView.as_view(), name="training-plan-detail"),
    path("training-plans/<int:plan_id>/pause/", V2TrainingPlanPauseView.as_view(), name="training-plan-pause"),
    path("training-plans/<int:plan_id>/resume/", V2TrainingPlanResumeView.as_view(), name="training-plan-resume"),
    path("training-plans/<int:plan_id>/complete/", V2TrainingPlanCompleteView.as_view(), name="training-plan-complete"),
    path("student-feedbacks/", V2StudentFeedbackCollectionView.as_view(), name="student-feedbacks"),
    path("student-feedbacks/<int:feedback_id>/", V2StudentFeedbackDetailView.as_view(), name="student-feedback-detail"),
    path("stage-reports/", V2StageReportCollectionView.as_view(), name="stage-reports"),
    path("stage-reports/preview/", V2StageReportPreviewView.as_view(), name="stage-report-preview"),
    path("stage-reports/<int:report_id>/", V2StageReportDetailView.as_view(), name="stage-report-detail"),
    path("stage-reports/<int:report_id>/refresh/", V2StageReportRefreshView.as_view(), name="stage-report-refresh"),
    path("stage-reports/<int:report_id>/publish/", V2StageReportPublishView.as_view(), name="stage-report-publish"),
    path("dashboard/", V2DashboardView.as_view(), name="dashboard"),
    path("alerts/", V2AlertCollectionView.as_view(), name="alerts"),
    path("alerts/read-all/", V2AlertReadAllView.as_view(), name="alerts-read-all"),
    path("alerts/<str:alert_key>/read/", V2AlertReadView.as_view(), name="alert-read"),
    path("alerts/<str:alert_key>/ignore/", V2AlertIgnoreView.as_view(), name="alert-ignore"),
]
