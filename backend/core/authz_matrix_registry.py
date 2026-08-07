"""OpenAPI authz matrix registry: coverage or explicit deferral per write op."""

from __future__ import annotations

# Tenant-mutating write operations that must appear as covered or deferred.
# Public auth / self-service auth are excluded from the critical gate.
CRITICAL_TENANT_WRITES = [
    'studentCheckInAttendance',
    'confirmAttendance',
    'createBodyAssessment',
    'updateBodyAssessment',
    'deleteBodyAssessment',
    'createBooking',
    'cancelBooking',
    'uploadClassMediaFile',
    'createClassMedia',
    'updateClassMedia',
    'deleteClassMedia',
    'createClassRecord',
    'updateClassRecord',
    'completeClassRecord',
    'unlinkClassRecordPlan',
    'batchCreateClassRecords',
    'createClassTemplate',
    'updateClassTemplate',
    'deleteClassTemplate',
    'createCompany',
    'updateCompany',
    'deleteCompany',
    'createCourseTemplate',
    'updateCourseTemplate',
    'deleteCourseTemplate',
    'createFeedback',
    'markReminderRead',
    'dismissReminder',
    'createRoom',
    'updateRoom',
    'deleteRoom',
    'createSchedule',
    'updateSchedule',
    'deleteSchedule',
    'bookSchedule',
    'cancelScheduleBooking',
    'createStore',
    'updateStore',
    'deleteStore',
    'createStudent',
    'updateStudent',
    'updateStudentMembership',
    'createTrainingPlan',
    'updateTrainingPlan',
    'deleteTrainingPlan',
    'completeTrainingPlan',
    'pauseTrainingPlan',
    'usersCreate',
    'usersUpdate',
    'usersResetPassword',
]

TENANT_WRITES_MODULE = (
    'core/tests/test_authz_tenant_writes.py'
)

# operation_id -> evidence string (test node id or module path)
COVERED = {
    'studentCheckInAttendance': (
        'apps/attendance/tests/test_workflow.py::'
        'test_other_company_student_cannot_check_in_attendance'
    ),
    'confirmAttendance': (
        'apps/attendance/tests/test_workflow.py::'
        'test_other_company_trainer_cannot_confirm_attendance'
    ),
    'createBodyAssessment': (
        'apps/members/tests.py::MemberTenantAPITests::'
        'test_other_company_trainer_cannot_create_body_assessment'
    ),
    'updateBodyAssessment': (
        f'{TENANT_WRITES_MODULE}::test_body_assessment_update_delete_cross_tenant'
    ),
    'deleteBodyAssessment': (
        f'{TENANT_WRITES_MODULE}::test_body_assessment_update_delete_cross_tenant'
    ),
    'createBooking': (
        'apps/courses/tests/test_booking.py::'
        'test_other_company_student_cannot_book_schedule'
    ),
    'cancelBooking': (
        f'{TENANT_WRITES_MODULE}::test_cancel_booking_cross_tenant_is_hidden'
    ),
    'bookSchedule': (
        'apps/courses/tests/test_booking.py::'
        'test_other_company_student_cannot_book_schedule'
    ),
    'cancelScheduleBooking': (
        f'{TENANT_WRITES_MODULE}::test_cancel_booking_cross_tenant_is_hidden'
    ),
    'createClassMedia': (
        'apps/training/tests/test_class_media_upload.py::'
        'test_trainer_cannot_attach_cross_company_upload'
    ),
    'uploadClassMediaFile': (
        f'{TENANT_WRITES_MODULE}::'
        'test_upload_class_media_stamps_uploader_company_only'
    ),
    'updateClassMedia': (
        f'{TENANT_WRITES_MODULE}::test_class_media_update_delete_cross_tenant'
    ),
    'deleteClassMedia': (
        f'{TENANT_WRITES_MODULE}::test_class_media_update_delete_cross_tenant'
    ),
    'createClassTemplate': (
        f'{TENANT_WRITES_MODULE}::test_class_template_write_cross_tenant'
    ),
    'updateClassTemplate': (
        f'{TENANT_WRITES_MODULE}::test_class_template_write_cross_tenant'
    ),
    'deleteClassTemplate': (
        f'{TENANT_WRITES_MODULE}::test_class_template_write_cross_tenant'
    ),
    'createCompany': (
        f'{TENANT_WRITES_MODULE}::test_company_write_authz_cross_tenant'
    ),
    'updateCompany': (
        f'{TENANT_WRITES_MODULE}::test_company_write_authz_cross_tenant'
    ),
    'deleteCompany': (
        f'{TENANT_WRITES_MODULE}::test_company_write_authz_cross_tenant'
    ),
    'createClassRecord': (
        'apps/training/tests/test_class_record.py::'
        'test_other_company_trainer_cannot_create_class_record'
    ),
    'updateClassRecord': (
        f'{TENANT_WRITES_MODULE}::test_class_record_update_complete_batch_cross_tenant'
    ),
    'completeClassRecord': (
        f'{TENANT_WRITES_MODULE}::test_class_record_update_complete_batch_cross_tenant'
    ),
    'unlinkClassRecordPlan': (
        f'{TENANT_WRITES_MODULE}::test_class_record_update_complete_batch_cross_tenant'
    ),
    'batchCreateClassRecords': (
        f'{TENANT_WRITES_MODULE}::test_class_record_update_complete_batch_cross_tenant'
    ),
    'createFeedback': (
        'apps/feedback/tests.py::PhaseTenAPITests::'
        'test_other_company_student_cannot_create_feedback'
    ),
    'markReminderRead': (
        f'{TENANT_WRITES_MODULE}::test_reminder_actions_cross_tenant'
    ),
    'dismissReminder': (
        f'{TENANT_WRITES_MODULE}::test_reminder_actions_cross_tenant'
    ),
    'createRoom': (
        'apps/companies/tests/__init__.py::'
        'OrganizationTenantAPITests::'
        'test_store_manager_cannot_create_room_for_other_company'
    ),
    'updateRoom': (
        f'{TENANT_WRITES_MODULE}::test_store_and_room_write_cross_tenant'
    ),
    'deleteRoom': (
        f'{TENANT_WRITES_MODULE}::test_store_and_room_write_cross_tenant'
    ),
    'createSchedule': (
        'apps/courses/tests/test_schedule_hardening.py::'
        'test_schedule_create_rejects_cross_tenant_trainer'
    ),
    'updateSchedule': (
        'apps/courses/tests/test_schedule_hardening.py::'
        'test_schedule_patch_rejects_cross_tenant_relations'
    ),
    'deleteSchedule': (
        f'{TENANT_WRITES_MODULE}::test_delete_schedule_cross_tenant_is_hidden'
    ),
    'createStore': (
        f'{TENANT_WRITES_MODULE}::test_store_and_room_write_cross_tenant'
    ),
    'updateStore': (
        'apps/companies/tests/test_contract_hardening.py::'
        'test_store_cannot_be_transferred_to_another_company'
    ),
    'deleteStore': (
        f'{TENANT_WRITES_MODULE}::test_store_and_room_write_cross_tenant'
    ),
    'createCourseTemplate': (
        f'{TENANT_WRITES_MODULE}::test_course_template_write_cross_tenant'
    ),
    'updateCourseTemplate': (
        f'{TENANT_WRITES_MODULE}::test_course_template_write_cross_tenant'
    ),
    'deleteCourseTemplate': (
        f'{TENANT_WRITES_MODULE}::test_course_template_write_cross_tenant'
    ),
    'updateStudentMembership': (
        'apps/members/tests.py::MemberTenantAPITests::'
        'test_other_company_manager_cannot_update_membership'
    ),
    'createTrainingPlan': (
        'apps/training/tests/__init__.py::PhaseEightAPITests::'
        'test_other_company_trainer_cannot_create_training_plan'
    ),
    'updateTrainingPlan': (
        f'{TENANT_WRITES_MODULE}::test_training_plan_mutations_cross_tenant'
    ),
    'deleteTrainingPlan': (
        f'{TENANT_WRITES_MODULE}::test_training_plan_mutations_cross_tenant'
    ),
    'completeTrainingPlan': (
        f'{TENANT_WRITES_MODULE}::test_training_plan_mutations_cross_tenant'
    ),
    'pauseTrainingPlan': (
        f'{TENANT_WRITES_MODULE}::test_training_plan_mutations_cross_tenant'
    ),
    'usersUpdate': (
        'apps/accounts/tests/test_users.py::'
        'UserAdminAPITests::test_cross_tenant_detail_is_hidden_as_not_found'
    ),
    'usersResetPassword': (
        'apps/accounts/tests/test_users.py::'
        'UserAdminAPITests::test_reset_password_hides_cross_tenant_user'
    ),
    'usersCreate': (
        'apps/accounts/tests/test_users.py::'
        'UserAdminAPITests::test_super_admin_cannot_assign_store_from_another_tenant'
    ),
    'createStudent': (
        'apps/members/tests.py::MemberTenantAPITests::'
        'test_other_company_trainer_cannot_read_student_or_assessments'
    ),
    'updateStudent': (
        f'{TENANT_WRITES_MODULE}::test_update_student_cross_tenant'
    ),
}

# Explicit deferrals for critical tenant writes that cannot yet be covered.
# Keep empty when the matrix is complete; retain the dict for the audit gate.
DEFERRED = {}
