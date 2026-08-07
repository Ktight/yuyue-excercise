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
    'createBooking': (
        'apps/courses/tests/test_booking.py::'
        'test_other_company_student_cannot_book_schedule'
    ),
    'bookSchedule': (
        'apps/courses/tests/test_booking.py::'
        'test_other_company_student_cannot_book_schedule'
    ),
    'createClassMedia': (
        'apps/training/tests/test_class_media_upload.py::'
        'test_trainer_cannot_attach_cross_company_upload'
    ),
    'createClassRecord': (
        'apps/training/tests/test_class_record.py::'
        'test_other_company_trainer_cannot_create_class_record'
    ),
    'createFeedback': (
        'apps/feedback/tests.py::PhaseTenAPITests::'
        'test_other_company_student_cannot_create_feedback'
    ),
    'createRoom': (
        'apps/companies/tests/__init__.py::'
        'OrganizationTenantAPITests::'
        'test_store_manager_cannot_create_room_for_other_company'
    ),
    'createSchedule': (
        'apps/courses/tests/test_schedule_hardening.py::'
        'test_schedule_create_rejects_cross_tenant_trainer'
    ),
    'updateSchedule': (
        'apps/courses/tests/test_schedule_hardening.py::'
        'test_schedule_patch_rejects_cross_tenant_relations'
    ),
    'updateStore': (
        'apps/companies/tests/test_contract_hardening.py::'
        'test_store_cannot_be_transferred_to_another_company'
    ),
    'updateStudentMembership': (
        'apps/members/tests.py::MemberTenantAPITests::'
        'test_other_company_manager_cannot_update_membership'
    ),
    'createTrainingPlan': (
        'apps/training/tests/__init__.py::PhaseEightAPITests::'
        'test_other_company_trainer_cannot_create_training_plan'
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
}

# Explicit deferrals keep the matrix complete without blocking release on every op.
DEFERRED = {
    'updateBodyAssessment': 'shared student-scope queryset; write negative pending',
    'deleteBodyAssessment': 'company-admin destroy path; cross-tenant pending',
    'cancelBooking': 'covered indirectly via booking tenant filter; dedicated pending',
    'uploadClassMediaFile': 'uploader company-scoped; cross-tenant pending',
    'updateClassMedia': 'same-record ownership; cross-tenant pending',
    'deleteClassMedia': 'same-record ownership; cross-tenant pending',
    'updateClassRecord': 'trainer-owned draft edits; cross-tenant pending',
    'completeClassRecord': 'object get_queryset tenant filter; dedicated pending',
    'unlinkClassRecordPlan': 'object get_queryset tenant filter; dedicated pending',
    'batchCreateClassRecords': 'schedule trainer/company validate; dedicated pending',
    'createClassTemplate': 'serializer company checks; dedicated pending',
    'updateClassTemplate': 'serializer company checks; dedicated pending',
    'deleteClassTemplate': 'tenant queryset; dedicated pending',
    'createCompany': 'super_admin-only create; isolation via other resources',
    'updateCompany': 'super_admin-only; dedicated pending',
    'deleteCompany': 'super_admin-only; dedicated pending',
    'createCourseTemplate': 'company scoped create; dedicated pending',
    'updateCourseTemplate': 'company scoped update; dedicated pending',
    'deleteCourseTemplate': 'company scoped delete; dedicated pending',
    'markReminderRead': 'analytics reminder tenant filter; dedicated pending',
    'dismissReminder': 'analytics reminder tenant filter; dedicated pending',
    'updateRoom': 'store-scope validate; dedicated pending',
    'deleteRoom': 'store-scope validate; dedicated pending',
    'deleteSchedule': 'tenant queryset; dedicated pending',
    'cancelScheduleBooking': 'alias of cancelBooking path; dedicated pending',
    'createStore': 'company scoped create; dedicated pending',
    'deleteStore': 'company scoped; dedicated pending',
    'updateStudent': 'visible_students_for scope; dedicated pending',
    'updateTrainingPlan': 'serializer student company check; dedicated pending',
    'deleteTrainingPlan': 'tenant queryset; dedicated pending',
    'completeTrainingPlan': 'tenant queryset; dedicated pending',
    'pauseTrainingPlan': 'tenant queryset; dedicated pending',
}
