// AUTO-GENERATED — DO NOT EDIT
// Source: contracts/openapi.yaml

export interface paths {
  '/api/attendances/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Company-scoped attendance list. Students see only themselves; trainers see only schedules assigned to them; store managers see only their store. */
    get: operations['listAttendances'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/attendances/{attendance_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    /** @description Retrieve one attendance record within the same visibility rules as the list endpoint. */
    get: operations['retrieveAttendance'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/attendances/{attendance_id}/check-in/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The booked student records their own arrival during the configured check-in window. This changes pending to checked_in; it does not decide the final attendance result. */
    post: operations['studentCheckInAttendance'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/attendances/{attendance_id}/confirm/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The assigned trainer or scoped manager confirms the final attendance result. present and late require prior student check-in; absent and leave require a reason. */
    post: operations['confirmAttendance'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/attendances/stats/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Statistics include confirmed final attendance only. Students may request only their own student dimension and cannot request schedule statistics. */
    get: operations['getAttendanceStats'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/login/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['authLogin'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/refresh/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['authRefresh'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/logout/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['authLogout'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/me/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['authGetMe'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch: operations['authUpdateMe'];
    trace?: never;
  };
  '/api/auth/change-password/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['authChangePassword'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/body-assessments/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['listBodyAssessments'];
    put?: never;
    /** @description Trainers may create only for assigned students; managers for their store; admins for their company. Photos are read-only and uploads are deferred. */
    post: operations['createBodyAssessment'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/body-assessments/{assessment_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        assessment_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveBodyAssessment'];
    put?: never;
    post?: never;
    /** @description Physical delete is restricted to administrators. Phase 5 has no audit-log model; clients must confirm explicitly and no sensitive content may enter logs. Audit retention is required before broadening this operation. */
    delete: operations['deleteBodyAssessment'];
    options?: never;
    head?: never;
    patch: operations['updateBodyAssessment'];
    trace?: never;
  };
  '/api/students/{student_id}/body-assessment-trend/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveBodyAssessmentTrend'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/bookings/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Students see their own bookings; trainers see bookings for their schedules; managers and company administrators see company bookings. Results support server-side schedule, status and date filtering with stable ordering. */
    get: operations['listBookings'];
    put?: never;
    /** @description Student self-booking or staff proxy booking using schedule_id and optional student_id. */
    post: operations['createBooking'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/bookings/{booking_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        booking_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveBooking'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/bookings/{booking_id}/cancel/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        booking_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    post?: never;
    /** @description Cancels an active booking. Students may cancel only their own; trainers only bookings for their schedules. Count-card use is restored once. */
    delete: operations['cancelBooking'];
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/upload/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Trainers upload their own image or video up to 10MB, then attach the returned URL to one of their draft class records. Images receive a JPEG thumbnail bounded to 300x300 pixels. */
    post: operations['uploadClassMediaFile'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-records/{record_id}/media/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    get: operations['listClassMedia'];
    put?: never;
    /** @description The owning trainer attaches a previously uploaded file URL to a class record. */
    post: operations['createClassMedia'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-records/{record_id}/media/{media_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
        media_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveClassMedia'];
    put?: never;
    post?: never;
    /** @description Deletes the media metadata row. Uploaded-file lifecycle cleanup is deferred to the configured storage backend. */
    delete: operations['deleteClassMedia'];
    options?: never;
    head?: never;
    patch: operations['updateClassMedia'];
    trace?: never;
  };
  '/api/class-records/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Company-scoped history ordered by newest class date. Only super admins may select company_id. */
    get: operations['listClassRecords'];
    put?: never;
    /** @description Creates one draft record from a present/late attendance owned by the authenticated trainer. If plan is omitted, the student's active plan is linked and session_number becomes the existing linked-record count plus one. */
    post: operations['createClassRecord'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-records/{record_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveClassRecord'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    /** @description The owning trainer may edit a draft record. Completed records are immutable. */
    patch: operations['updateClassRecord'];
    trace?: never;
  };
  '/api/class-records/{record_id}/complete/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The owning trainer transitions a draft record to completed. Repeating the action returns conflict. */
    post: operations['completeClassRecord'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-records/{record_id}/unlink/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The owning trainer removes the TrainingPlan link while retaining the ClassRecord. This relationship-only operation is permitted for draft and completed records; an already-unlinked record returns conflict. */
    post: operations['unlinkClassRecordPlan'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/training/batch-records/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Atomically creates records for every present/late attendance in the trainer's schedule. Student overrides replace common values. */
    post: operations['batchCreateClassRecords'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-templates/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Trainers see company-shared templates and their own personal templates. Administrators see company templates. */
    get: operations['listClassTemplates'];
    put?: never;
    /** @description Company administrators create personal or company-shared templates for a trainer in the same company. */
    post: operations['createClassTemplate'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/class-templates/{template_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveClassTemplate'];
    put?: never;
    post?: never;
    delete: operations['deleteClassTemplate'];
    options?: never;
    head?: never;
    patch: operations['updateClassTemplate'];
    trace?: never;
  };
  '/api/companies/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['listCompanies'];
    put?: never;
    post: operations['createCompany'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/companies/{company_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        company_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveCompany'];
    put?: never;
    post?: never;
    delete: operations['deleteCompany'];
    options?: never;
    head?: never;
    patch: operations['updateCompany'];
    trace?: never;
  };
  '/api/course-templates/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Company-scoped templates only. Default ordering is category,name. Only active templates are eligible for new scheduling. */
    get: operations['listCourseTemplates'];
    put?: never;
    /** @description Company is derived from the authenticated user; super administrators must provide company_id. Private templates require max_capacity=1 and names are unique per company. */
    post: operations['createCourseTemplate'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/course-templates/{template_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveCourseTemplate'];
    put?: never;
    post?: never;
    /** @description Physical deletion is currently allowed because scheduling references are not implemented. Prefer PATCH status=inactive; future references will return 409. */
    delete: operations['deleteCourseTemplate'];
    options?: never;
    head?: never;
    /** @description PATCH status is idempotent. Inactive templates remain visible in history but cannot be selected for new schedules. */
    patch: operations['updateCourseTemplate'];
    trace?: never;
  };
  '/api/dashboards/admin/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Returns the management dashboard in Asia/Shanghai. Super administrators see global data, company administrators see their company, and store managers see only their assigned store. Trainer and student dashboards are explicitly deferred. */
    get: operations['getAdminDashboard'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/feedback/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Students see only their own feedback; trainers see feedback for classes they taught; store managers are limited to their store; company and super administrators have tenant-scoped reads. */
    get: operations['listFeedback'];
    put?: never;
    /** @description Creates immutable feedback for one completed ClassRecord owned by the authenticated Student User. One ClassRecord accepts one feedback. Photos are not supported in Phase 10. */
    post: operations['createFeedback'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/feedback/{feedback_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        feedback_id: number;
      };
      cookie?: never;
    };
    /** @description Uses the same role and tenant visibility as the feedback list. Out-of-scope objects return 404. */
    get: operations['retrieveFeedback'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/verification-codes/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Uniform acceptance response that never reveals whether the phone is registered. Codes are hashed, short-lived and rate-limited independently by IP, phone and device. */
    post: operations['requestStudentRegistrationVerificationCode'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/verification-codes/verify/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['verifyStudentRegistrationCode'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/auth/student-registration/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Consumes a one-time verified-phone token and creates an active student account that can log in immediately. Only password, display name and consent version are accepted; company, store, trainer and role are not client fields. */
    post: operations['registerStudent'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/reminders/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Lists current derived reminders for the authenticated management user. Dismissed reminders are excluded. Filtering is applied before pagination. The read may idempotently materialize per-user state; repeated reads do not change response semantics or counts. */
    get: operations['listReminders'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/reminders/{reminder_id}/read/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        reminder_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Idempotently marks one current reminder as read. Missing, expired or another user's reminder is hidden behind the same 404 response. */
    post: operations['markReminderRead'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/reminders/{reminder_id}/dismiss/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        reminder_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Idempotently dismisses one current reminder. Dismiss is one-way in version 1.9.0. Missing, expired or another user's reminder is hidden behind the same 404 response. */
    post: operations['dismissReminder'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/reports/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Computes a live, non-persistent report preview for an inclusive date range. Student IDs are accounts.User IDs. Phase 10 does not save, publish, export or share reports. */
    get: operations['previewStudentReport'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/rooms/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['listRooms'];
    put?: never;
    post: operations['createRoom'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/rooms/{room_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        room_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveRoom'];
    put?: never;
    post?: never;
    delete: operations['deleteRoom'];
    options?: never;
    head?: never;
    patch: operations['updateRoom'];
    trace?: never;
  };
  '/api/schedules/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Company-scoped schedules with active booking counts. Student requests are server-filtered to published, future, before-deadline schedules with remaining capacity, valid membership, no time conflict and no previous booking by the authenticated student. Personal booking status is intentionally read from GET /api/bookings/ and is not duplicated here. */
    get: operations['listSchedules'];
    put?: never;
    /** @description Creates one schedule, or all ISO weekdays across the requested number of weeks when schedule_mode=recurring. The operation is atomic. */
    post: operations['createSchedule'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/schedules/{schedule_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    /** @description Staff may retrieve any visible company schedule. Students may retrieve only schedules that satisfy the same discovery rules as the list endpoint. */
    get: operations['retrieveSchedule'];
    put?: never;
    post?: never;
    delete: operations['deleteSchedule'];
    options?: never;
    head?: never;
    patch: operations['updateSchedule'];
    trace?: never;
  };
  '/api/schedules/{schedule_id}/book/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description Student self-booking or staff proxy booking. Validates publication, deadline, capacity, student time conflicts, and membership; count cards consume one use atomically. */
    post: operations['bookSchedule'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/schedules/{schedule_id}/bookings/{booking_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
        booking_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    post?: never;
    /** @description Cancels an active booking and restores one use when the current membership is a count card. */
    delete: operations['cancelScheduleBooking'];
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/stores/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['listStores'];
    put?: never;
    post: operations['createStore'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/stores/{store_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        store_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveStore'];
    put?: never;
    post?: never;
    delete: operations['deleteStore'];
    options?: never;
    head?: never;
    patch: operations['updateStore'];
    trace?: never;
  };
  '/api/student/home/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Returns the authenticated student's dashboard only. Upcoming class means the student's earliest future published booking. */
    get: operations['getStudentHome'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/student/profile/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Returns a redacted archive for the authenticated student. Health notes, injury history, contraindications and assessment notes/photos are excluded. */
    get: operations['getStudentProfile'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/student/class-records/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Lists only completed records belonging to the authenticated student and company. Drafts are never visible. */
    get: operations['getStudentClassRecords'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/student/class-records/{record_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    /** @description Returns one own completed record. Internal trainer notes remain redacted until a student-visible note field exists. */
    get: operations['getStudentClassRecord'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/student/training-plans/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Lists plans belonging to the authenticated StudentProfile; no student selector is accepted. */
    get: operations['getStudentTrainingPlans'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/student/training-plans/{plan_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    /** @description Returns one plan belonging to the authenticated StudentProfile. Foreign and cross-tenant IDs return 404. */
    get: operations['getStudentTrainingPlan'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/students/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Super admins see all tenants; company admins see their company; store managers see their store; trainers see only students assigned as primary_trainer. Historical attendance expansion is deferred. */
    get: operations['listStudents'];
    put?: never;
    /** @description Creates a prebuilt unclaimed StudentProfile when password is omitted; no unusable/default account is created. An explicitly supplied password preserves the administrative claimed-account flow. Company and store are derived server-side. Trainers are automatically assigned when primary_trainer is omitted. */
    post: operations['createStudent'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/students/{student_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    /** @description Cross-tenant or out-of-role-scope access is hidden as 404. Sensitive fields are available only on this staff-only endpoint and must never be logged in error payloads. */
    get: operations['retrieveStudent'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    /** @description Health/profile fields may be updated by visible staff. Only super/company admins may transfer stores or reassign trainers. Membership fields use the membership endpoint. */
    patch: operations['updateStudent'];
    trace?: never;
  };
  '/api/students/{student_id}/membership/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    get: operations['retrieveStudentMembership'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    /** @description Status is computed, not submitted. Count cards use remaining_count; stored cards use balance_minor. Renewal, payment and consumption ledgers are outside Phase 5. */
    patch: operations['updateStudentMembership'];
    trace?: never;
  };
  '/api/students/{student_id}/eligibility/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    /** @description Current general membership eligibility only; no schedule/store parameters are evaluated in Phase 5. */
    get: operations['retrieveStudentEligibility'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/health/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Public liveness check. It does not expose database or infrastructure details. */
    get: operations['getHealth'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/readiness/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Public readiness check for database, cache and migration state. It never exposes connection details. */
    get: operations['getReadiness'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/startup/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Startup check that blocks initialization until database, cache and migrations are ready. */
    get: operations['getStartup'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/version/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description DRAFT：字段、权限边界和关键业务决策需在对应阶段冻结后方可联调。 */
    get: operations['getVersion'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/training-plans/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /** @description Company-scoped plans ordered by newest creation time. Trainers see only plans they created; only super admins may select company_id. */
    get: operations['listTrainingPlans'];
    put?: never;
    /** @description Creates a trainer-owned plan. Company and trainer are inferred from the authenticated user. A student may have at most one active plan. */
    post: operations['createTrainingPlan'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/training-plans/{plan_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    /** @description Returns plan progress and a paginated linked-record collection. Trainers can retrieve only their own plans. */
    get: operations['retrieveTrainingPlan'];
    put?: never;
    post?: never;
    /** @description Deletes a trainer-owned plan. Existing ClassRecords are retained and unlinked through the nullable foreign key. */
    delete: operations['deleteTrainingPlan'];
    options?: never;
    head?: never;
    /** @description Only the trainer who created the plan may update it. */
    patch: operations['updateTrainingPlan'];
    trace?: never;
  };
  '/api/training-plans/{plan_id}/complete/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The owning trainer changes an active or paused plan to completed. Repeating the action returns conflict. */
    post: operations['completeTrainingPlan'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/training-plans/{plan_id}/pause/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    /** @description The owning trainer changes an active plan to paused. Completed or already-paused plans return conflict. */
    post: operations['pauseTrainingPlan'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/users/': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations['usersList'];
    put?: never;
    /** @description company_id 由服务端权限范围确定；store_manager 必须有 store_id，trainer 可选，其余角色禁止非空 store_id。 */
    post: operations['usersCreate'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/users/{user_id}/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        user_id: number;
      };
      cookie?: never;
    };
    get: operations['usersRetrieve'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    /** @description 公司管理员只能管理 store_manager/trainer；超级管理员仅可在这两个租户员工角色之间转换。涉及公司归属、超级管理员或学员档案的角色转换必须使用专用业务流程。 */
    patch: operations['usersUpdate'];
    trace?: never;
  };
  '/api/users/{user_id}/reset-password/': {
    parameters: {
      query?: never;
      header?: never;
      path: {
        user_id: number;
      };
      cookie?: never;
    };
    get?: never;
    put?: never;
    post: operations['usersResetPassword'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
}
export type webhooks = Record<string, never>;
export interface components {
  schemas: {
    AdminDashboardMetrics: {
      /** @description Non-cancelled schedules on the current Asia/Shanghai date. */
      today_classes: number;
      /** @description Booked reservations on today's included schedules. */
      today_bookings: number;
      /** @description Enabled students with an enabled membership in its valid date range; count and stored-value memberships also require positive balance. */
      active_students: number;
      /** @description Current non-dismissed reminders that are unread for this user. */
      pending_items: number;
    };
    BookingTrendPoint: {
      /**
       * Format: date
       * @description Asia/Shanghai calendar date.
       */
      label: string;
      value: number;
    };
    TodaySchedule: {
      /** Format: int64 */
      id: number;
      time: string;
      course_name: string;
      trainer_name: string;
      room_name: string;
      booked: number;
      capacity: number;
    };
    AdminDashboardData: {
      /** Format: date-time */
      generated_at: string;
      /** @enum {string} */
      timezone: 'Asia/Shanghai';
      metrics: components['schemas']['AdminDashboardMetrics'];
      /** @description Seven consecutive calendar dates ending today; missing dates are zero. */
      booking_trend: components['schemas']['BookingTrendPoint'][];
      today_schedules: components['schemas']['TodaySchedule'][];
    };
    AdminDashboardSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['AdminDashboardData'];
    };
    /** @enum {string} */
    ReminderCategory: 'booking' | 'attendance' | 'membership' | 'training' | 'system';
    /** @enum {string} */
    ReminderPriority: 'high' | 'normal' | 'low';
    Reminder: {
      /** Format: int64 */
      readonly id: number;
      title: string;
      message: string;
      category: components['schemas']['ReminderCategory'];
      priority: components['schemas']['ReminderPriority'];
      /**
       * Format: date-time
       * @description Time the per-user state for this derived reminder was first materialized.
       */
      readonly created_at: string;
      is_read: boolean;
      is_dismissed: boolean;
      action_label?: string;
      /** @description Allowlisted internal route; external and arbitrary URLs are forbidden. */
      action_to?: string;
    };
    ReminderListData: {
      /** @description Ordered high, normal, low; then created_at descending; then ID descending. */
      items: components['schemas']['Reminder'][];
      page: number;
      page_size: number;
      total: number;
    };
    ReminderListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ReminderListData'];
    };
    ReminderSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Reminder'];
    };
    ReminderActionRequest: Record<string, never>;
    User: {
      /** Format: int64 */
      readonly id: number;
      phone: string;
      name: string;
      role: components['schemas']['UserRole'];
      /** Format: uri */
      avatar: string | null;
      /** Format: int64 */
      company_id: number | null;
      /** Format: int64 */
      store_id: number | null;
      is_active: boolean;
      account_status: components['schemas']['AccountStatus'];
    };
    LoginRequest: {
      phone: string;
      password: string;
    };
    TokenData: {
      access_token: string;
      refresh_token: string;
      /** @enum {string} */
      token_type: 'Bearer';
      /** @enum {integer} */
      expires_in: 1800;
      /** @enum {integer} */
      refresh_expires_in: 604800;
    };
    LoginData: {
      access_token: string;
      refresh_token: string;
      /** @enum {string} */
      token_type: 'Bearer';
      /** @enum {integer} */
      expires_in: 1800;
      /** @enum {integer} */
      refresh_expires_in: 604800;
      user: components['schemas']['User'];
    };
    LoginSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['LoginData'];
    };
    TokenRefreshRequest: {
      refresh_token: string;
    };
    TokenRefreshSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['TokenData'];
    };
    LogoutRequest: {
      refresh_token: string;
    };
    MeUpdateRequest: {
      name?: string;
      /** Format: uri */
      avatar?: string | null;
    };
    PasswordChangeRequest: {
      old_password: string;
      /** @description 同 Django 密码校验器规则 */
      new_password: string;
    };
    UserSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['User'];
    };
    UserCreateRequest: {
      phone: string;
      name: string;
      password: string;
      role: components['schemas']['UserRole'];
      /** Format: int64 */
      store_id?: number | null;
      /** @default true */
      is_active: boolean;
    };
    UserUpdateRequest: {
      name?: string;
      role?: components['schemas']['UserRole'];
      /** Format: int64 */
      store_id?: number | null;
      is_active?: boolean;
    };
    ResetPasswordRequest: {
      /** @description 当前管理员密码，用于执行敏感操作前重新认证 */
      admin_password: string;
      new_password: string;
    };
    UserListData: {
      items: components['schemas']['User'][];
      page: number;
      page_size: number;
      total: number;
    };
    UserListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['UserListData'];
    };
    ErrorResponse: {
      code: components['schemas']['ErrorCode'];
      message: string;
      errors: {
        [key: string]: string[];
      };
      request_id: string;
    };
    /** @enum {string} */
    ErrorCode:
      | 'VALIDATION_ERROR'
      | 'UNAUTHORIZED'
      | 'FORBIDDEN'
      | 'NOT_FOUND'
      | 'CONFLICT'
      | 'RATE_LIMITED'
      | 'INTERNAL_ERROR'
      | 'API_ERROR'
      | 'INVALID_CREDENTIALS'
      | 'ACCOUNT_DISABLED'
      | 'REFRESH_TOKEN_INVALID'
      | 'OLD_PASSWORD_INCORRECT'
      | 'PHONE_ALREADY_EXISTS'
      | 'USER_NOT_FOUND'
      | 'STORE_NOT_FOUND'
      | 'STORE_REQUIRED_FOR_ROLE'
      | 'STORE_NOT_ALLOWED_FOR_ROLE'
      | 'CROSS_TENANT_ACCESS_DENIED'
      | 'COURSE_TEMPLATE_NAME_CONFLICT'
      | 'PRIVATE_CAPACITY_INVALID'
      | 'STUDENT_PHONE_ALREADY_EXISTS'
      | 'STUDENT_STORE_INVALID'
      | 'STUDENT_TRAINER_INVALID'
      | 'MEMBERSHIP_COMBINATION_INVALID'
      | 'ASSESSMENT_VALUE_INVALID'
      | 'ASSESSMENT_DATE_IN_FUTURE'
      | 'MEDIA_UPLOAD_DEFERRED'
      | 'SCHEDULE_TIME_CONFLICT'
      | 'ROOM_TIME_CONFLICT'
      | 'TRAINER_TIME_CONFLICT'
      | 'SCHEDULE_NOT_BOOKABLE'
      | 'BOOKING_CAPACITY_FULL'
      | 'BOOKING_ALREADY_EXISTS'
      | 'MEMBERSHIP_EXPIRED'
      | 'MEMBERSHIP_BALANCE_INSUFFICIENT'
      | 'BOOKING_CANCELLATION_DEADLINE_PASSED'
      | 'ATTENDANCE_ALREADY_RECORDED'
      | 'ATTENDANCE_TOO_EARLY'
      | 'CLASS_RECORD_NOT_FOUND'
      | 'CLASS_RECORD_NOT_COMPLETED'
      | 'CLASS_RECORD_ALREADY_COMPLETED'
      | 'CLASS_RECORD_EDIT_FORBIDDEN'
      | 'FEEDBACK_ALREADY_EXISTS'
      | 'BULK_OPERATION_FAILED'
      | 'FILE_TYPE_NOT_ALLOWED'
      | 'FILE_TOO_LARGE'
      | 'UPLOAD_NOT_COMPLETED'
      | 'REPORT_NOT_READY'
      | 'EXPORT_IN_PROGRESS'
      | 'SHARE_LINK_EXPIRED'
      | 'SHARE_LINK_REVOKED'
      | 'SERVICE_NOT_READY';
    EmptySuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: unknown;
    };
    Health: {
      /** @enum {string} */
      status: 'healthy';
    };
    HealthSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Health'];
    };
    DependencyChecks: {
      /** @enum {string} */
      database: 'ready' | 'not_ready';
      /** @enum {string} */
      cache: 'ready' | 'not_ready';
      /** @enum {string} */
      migrations: 'ready' | 'not_ready';
    };
    DependencyProbe: {
      /** @enum {string} */
      status: 'ready';
      checks: components['schemas']['DependencyChecks'];
    };
    DependencyProbeSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['DependencyProbe'];
    };
    /** @description DRAFT 模块的资源结构由对应领域 Schema 细化；冻结前禁止真实联调。 */
    DraftResource: {
      [key: string]: unknown;
    };
    /** @description DRAFT 请求骨架；冻结时必须替换为模块专用 Create/Update Request。 */
    DraftWriteRequest: Record<string, never>;
    DraftSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['DraftResource'];
    };
    DraftListData: {
      items: components['schemas']['DraftResource'][];
      page: number;
      page_size: number;
      total: number;
    };
    DraftListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['DraftListData'];
    };
    PaginationMeta: {
      page: number;
      page_size: number;
      total: number;
    };
    /** Format: int64 */
    Id: number;
    Money: string;
    /** @enum {string} */
    ResourceStatus: 'active' | 'inactive';
    /** @enum {string} */
    UserRole: 'super_admin' | 'company_admin' | 'store_manager' | 'trainer' | 'student';
    /** @enum {string} */
    Gender: 'male' | 'female';
    UserSummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    CompanySummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    StoreSummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    RoomSummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    TrainerSummary: components['schemas']['UserSummary'];
    StudentSummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    CourseTemplateSummary: {
      id: components['schemas']['Id'];
      name: string;
    };
    ScheduleSummary: {
      id: components['schemas']['Id'];
      /** Format: date-time */
      starts_at: string;
      /** Format: date-time */
      ends_at: string;
    };
    MediaResource: {
      id: components['schemas']['Id'];
      /** @enum {string} */
      media_type: 'image' | 'video';
      /** Format: uri */
      url: string;
    };
    CourseTemplate: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      name: string;
      /** @enum {string} */
      category: 'private' | 'small_group' | 'group';
      /** @default 60 */
      duration_minutes: number;
      /** @default 1 */
      max_capacity: number;
      /** @enum {string} */
      difficulty: 'beginner' | 'intermediate' | 'advanced';
      /** @default  */
      description: string;
      /**
       * Format: uri
       * @description Upload is deferred; clients must not submit a server URL.
       * @default
       */
      readonly cover_image: string;
      status: components['schemas']['ResourceStatus'];
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    CourseTemplateCreateRequest: {
      /**
       * Format: int64
       * @description Required for super_admin; company administrators are always bound to their token company.
       */
      company_id?: number;
      name: string;
      /** @enum {string} */
      category: 'private' | 'small_group' | 'group';
      /** @default 60 */
      duration_minutes: number;
      /** @default 1 */
      max_capacity: number;
      /** @enum {string} */
      difficulty: 'beginner' | 'intermediate' | 'advanced';
      /** @default  */
      description: string;
      status?: components['schemas']['ResourceStatus'];
    };
    CourseTemplateUpdateRequest: {
      name?: string;
      /** @enum {string} */
      category?: 'private' | 'small_group' | 'group';
      duration_minutes?: number;
      max_capacity?: number;
      /** @enum {string} */
      difficulty?: 'beginner' | 'intermediate' | 'advanced';
      description?: string;
      status?: components['schemas']['ResourceStatus'];
    };
    CourseTemplateSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['CourseTemplate'];
    };
    CourseTemplateListData: {
      items: components['schemas']['CourseTemplate'][];
      page: number;
      page_size: number;
      total: number;
    };
    CourseTemplateListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['CourseTemplateListData'];
    };
    ClassTemplate: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /** Format: int64 */
      trainer: number;
      readonly trainer_name: string;
      name: string;
      /** @enum {string} */
      scope: 'personal' | 'company_shared';
      /** Format: int64 */
      course_template: number | null;
      readonly course_template_name: string | null;
      pose_sequence: components['schemas']['PoseSequence'];
      /** @default  */
      notes_template: string;
      /** @default true */
      is_active: boolean;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    ClassTemplateCreateRequest: {
      /** Format: int64 */
      trainer: number;
      name: string;
      /** @enum {string} */
      scope: 'personal' | 'company_shared';
      /** Format: int64 */
      course_template?: number | null;
      pose_sequence: components['schemas']['PoseSequence'];
      /** @default  */
      notes_template: string;
      /** @default true */
      is_active: boolean;
    };
    ClassTemplateUpdateRequest: {
      /** Format: int64 */
      trainer?: number;
      name?: string;
      /** @enum {string} */
      scope?: 'personal' | 'company_shared';
      /** Format: int64 */
      course_template?: number | null;
      pose_sequence?: components['schemas']['PoseSequence'];
      notes_template?: string;
      is_active?: boolean;
    };
    ClassTemplateSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassTemplate'];
    };
    ClassTemplateListData: {
      items: components['schemas']['ClassTemplate'][];
      page: number;
      page_size: number;
      total: number;
    };
    ClassTemplateListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassTemplateListData'];
    };
    FeedbackStudentSummary: {
      /**
       * Format: int64
       * @description accounts.User primary key.
       */
      id: number;
      name: string;
      /** Format: uri */
      avatar: string | null;
    };
    FeedbackTrainerSummary: {
      /** Format: int64 */
      id: number;
      name: string;
    };
    FeedbackClassRecordSummary: {
      /** Format: int64 */
      id: number;
      /** Format: date */
      class_date: string;
      theme: string;
      trainer: components['schemas']['FeedbackTrainerSummary'];
    };
    Feedback: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /**
       * Format: int64
       * @description ClassRecord primary key.
       */
      class_record: number;
      class_record_summary: components['schemas']['FeedbackClassRecordSummary'];
      /** @description Feedback owner; id is an accounts.User primary key and is inferred from authentication. */
      student: components['schemas']['FeedbackStudentSummary'];
      /** @enum {string} */
      feeling: 'easy' | 'moderate' | 'hard';
      improvement_note: string;
      comment: string;
      /** @description Always empty in Phase 10. Feedback photo upload and attachment are deferred. */
      readonly photos: string[];
      /**
       * @description Feedback is immutable after creation in Phase 10.
       * @enum {boolean}
       */
      readonly is_editable: false;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    FeedbackCreateRequest: {
      /**
       * Format: int64
       * @description Completed ClassRecord owned by the authenticated Student User.
       */
      class_record: number;
      /** @enum {string} */
      feeling: 'easy' | 'moderate' | 'hard';
      /** @default  */
      improvement_note: string;
      /** @default  */
      comment: string;
    };
    FeedbackSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Feedback'];
    };
    FeedbackListData: {
      items: components['schemas']['Feedback'][];
      page: number;
      page_size: number;
      total: number;
    };
    FeedbackListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['FeedbackListData'];
    };
    /** @enum {string} */
    AccountStatus: 'pending_verification' | 'pending_approval' | 'active' | 'disabled';
    /** @enum {string} */
    ProfileClaimStatus: 'unclaimed' | 'claimed' | 'conflict';
    /** @enum {string} */
    VerificationPurpose: 'student_registration';
    VerificationCodeRequest: {
      phone: string;
      purpose: components['schemas']['VerificationPurpose'];
      device_id?: string;
    };
    VerificationAcceptedData: {
      /** @enum {boolean} */
      accepted: true;
      retry_after: number;
      expires_in: number;
    };
    VerificationAcceptedResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['VerificationAcceptedData'];
    };
    VerificationCodeVerifyRequest: {
      phone: string;
      purpose: components['schemas']['VerificationPurpose'];
      code: string;
    };
    VerificationTokenData: {
      verification_token: string;
      expires_in: number;
    };
    VerificationTokenResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['VerificationTokenData'];
    };
    StudentRegistrationRequest: {
      verification_token: string;
      password: string;
      display_name: string;
      consent_version: string;
    };
    RegisteredStudent: {
      /** Format: int64 */
      readonly id: number;
      readonly phone: string;
      readonly name: string;
      /** @enum {string} */
      readonly role: 'student';
    };
    StudentRegistrationData: {
      registration_id: string;
      /** @enum {string} */
      account_status: 'active';
      user: components['schemas']['RegisteredStudent'];
      access_token: string;
      refresh_token: string;
      /** @enum {string} */
      token_type: 'Bearer';
      /** @enum {integer} */
      expires_in: 1800;
      /** @enum {integer} */
      refresh_expires_in: 604800;
    };
    StudentRegistrationResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentRegistrationData'];
    };
    Company: {
      /** Format: int64 */
      readonly id: number;
      name: string;
      contact_person: string;
      contact_phone: string;
      /** Format: date */
      contract_start: string;
      /** Format: date */
      contract_end: string;
      status: components['schemas']['ResourceStatus'];
      /** Format: date-time */
      readonly created_at: string;
    };
    CompanyCreateRequest: {
      name: string;
      contact_person: string;
      contact_phone: string;
      /** Format: date */
      contract_start: string;
      /** Format: date */
      contract_end: string;
      status?: components['schemas']['ResourceStatus'];
    };
    CompanyUpdateRequest: {
      name?: string;
      contact_person?: string;
      contact_phone?: string;
      /** Format: date */
      contract_start?: string;
      /** Format: date */
      contract_end?: string;
      status?: components['schemas']['ResourceStatus'];
    };
    CompanySuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Company'];
    };
    CompanyListData: {
      items: components['schemas']['Company'][];
      page: number;
      page_size: number;
      total: number;
    };
    CompanyListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['CompanyListData'];
    };
    Room: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      store: number;
      name: string;
      /** @default 10 */
      capacity: number;
      facilities: string[] | null;
      status: components['schemas']['ResourceStatus'];
    };
    RoomCreateRequest: {
      /** Format: int64 */
      store: number;
      name: string;
      /** @default 10 */
      capacity: number;
      facilities?: string[] | null;
      status?: components['schemas']['ResourceStatus'];
    };
    RoomUpdateRequest: {
      /** Format: int64 */
      store?: number;
      name?: string;
      capacity?: number;
      facilities?: string[] | null;
      status?: components['schemas']['ResourceStatus'];
    };
    RoomSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Room'];
    };
    RoomListData: {
      items: components['schemas']['Room'][];
      page: number;
      page_size: number;
      total: number;
    };
    RoomListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['RoomListData'];
    };
    Store: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      name: string;
      address: string;
      phone: string;
      /** @example 07:00-22:00 */
      business_hours: string;
      status: components['schemas']['ResourceStatus'];
      /** Format: date-time */
      readonly created_at: string;
      readonly rooms: components['schemas']['Room'][];
    };
    StoreCreateRequest: {
      /**
       * Format: int64
       * @description Required when the caller is a super administrator.
       */
      company?: number;
      name: string;
      address: string;
      phone: string;
      business_hours: string;
      status?: components['schemas']['ResourceStatus'];
    };
    StoreUpdateRequest: {
      name?: string;
      address?: string;
      phone?: string;
      business_hours?: string;
      status?: components['schemas']['ResourceStatus'];
    };
    StoreSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Store'];
    };
    StoreListData: {
      items: components['schemas']['Store'][];
      page: number;
      page_size: number;
      total: number;
    };
    StoreListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StoreListData'];
    };
    TrainingPlan: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /**
       * Format: int64
       * @description StudentProfile primary key, not accounts.User ID.
       */
      student: number;
      readonly student_name: string;
      /** Format: int64 */
      readonly trainer: number;
      readonly trainer_name: string;
      title: string;
      /**
       * Format: date
       * @description Inclusive first date used by progress calculations.
       */
      start_date: string;
      /**
       * Format: date
       * @description Inclusive last date; must not precede start_date.
       */
      end_date: string;
      /** @default 2 */
      target_frequency_per_week: number;
      goal_description: string;
      /** @default [] */
      focus_tags: string[];
      /** @enum {string} */
      status: 'active' | 'completed' | 'paused';
      /** @description Number of linked ClassRecords whose status is completed. */
      readonly completed_sessions_count: number;
      /**
       * Format: float
       * @description Completed sessions divided by ceil(inclusive days / 7) times weekly frequency, capped at 100 and rounded to two decimals.
       */
      readonly progress_percentage: number;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    TrainingPlanDetail: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /**
       * Format: int64
       * @description StudentProfile primary key, not accounts.User ID.
       */
      student: number;
      readonly student_name: string;
      /** Format: int64 */
      readonly trainer: number;
      readonly trainer_name: string;
      title: string;
      /** Format: date */
      start_date: string;
      /** Format: date */
      end_date: string;
      /** @default 2 */
      target_frequency_per_week: number;
      goal_description: string;
      focus_tags: string[];
      /** @enum {string} */
      status: 'active' | 'completed' | 'paused';
      readonly completed_sessions_count: number;
      /** Format: float */
      readonly progress_percentage: number;
      linked_records: components['schemas']['ClassRecordListData'];
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    TrainingPlanCreateRequest: {
      /**
       * Format: int64
       * @description StudentProfile primary key in the authenticated trainer's company.
       */
      student: number;
      title: string;
      /** Format: date */
      start_date: string;
      /** Format: date */
      end_date: string;
      /** @default 2 */
      target_frequency_per_week: number;
      goal_description: string;
      /** @default [] */
      focus_tags: string[];
      /** @enum {string} */
      status: 'active' | 'completed' | 'paused';
    };
    TrainingPlanUpdateRequest: {
      /**
       * Format: int64
       * @description StudentProfile primary key in the authenticated trainer's company.
       */
      student?: number;
      title?: string;
      /** Format: date */
      start_date?: string;
      /** Format: date */
      end_date?: string;
      target_frequency_per_week?: number;
      goal_description?: string;
      focus_tags?: string[];
      /** @enum {string} */
      status?: 'active' | 'completed' | 'paused';
    };
    TrainingPlanSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['TrainingPlan'];
    };
    TrainingPlanDetailSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['TrainingPlanDetail'];
    };
    TrainingPlanListData: {
      items: components['schemas']['TrainingPlan'][];
      page: number;
      page_size: number;
      total: number;
    };
    TrainingPlanListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['TrainingPlanListData'];
    };
    Attendance: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /** Format: int64 */
      readonly booking: number;
      /** Format: int64 */
      readonly schedule: number;
      /**
       * Format: int64
       * @description accounts.User primary key, not StudentProfile ID.
       */
      readonly student: number;
      readonly student_name: string;
      readonly schedule_name: string;
      /** Format: date-time */
      readonly check_in_time: string | null;
      /** @enum {string} */
      readonly status: 'pending' | 'checked_in' | 'present' | 'late' | 'absent' | 'leave';
      /** Format: int64 */
      readonly checked_by: number | null;
      readonly checked_by_name: string | null;
      /** Format: date-time */
      readonly confirmed_at: string | null;
      /** Format: int64 */
      readonly confirmed_by: number | null;
      readonly confirmed_by_name: string | null;
      readonly confirmation_note: string;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    AttendanceSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Attendance'];
    };
    AttendanceListData: {
      items: components['schemas']['Attendance'][];
      page: number;
      page_size: number;
      total: number;
    };
    AttendanceListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['AttendanceListData'];
    };
    AttendanceConfirmationRequest: {
      /** @enum {string} */
      status: 'present' | 'late' | 'absent' | 'leave';
      /**
       * @description Required when status is absent or leave.
       * @default
       */
      note: string;
    };
    StudentAttendanceStats: {
      /**
       * Format: int64
       * @description accounts.User primary key, not StudentProfile ID.
       */
      student_id: number;
      total_count: number;
      attended_count: number;
      /** Format: float */
      attendance_rate: number;
      late_count: number;
      leave_count: number;
      consecutive_attendance: number;
    };
    CourseAttendanceStats: {
      /** Format: int64 */
      schedule_id: number;
      booking_count: number;
      arrived_count: number;
      /** Format: float */
      attendance_rate: number;
    };
    AttendanceStatsData: {
      student_stats?: components['schemas']['StudentAttendanceStats'];
      course_stats?: components['schemas']['CourseAttendanceStats'];
    };
    AttendanceStatsSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['AttendanceStatsData'];
    };
    PoseItem: {
      name: string;
      /** @description Minutes. */
      duration: number;
      /** @default  */
      notes: string;
      /** @default  */
      variations: string;
      /** @default  */
      assists: string;
    };
    PoseSequence: {
      warmup: components['schemas']['PoseItem'][];
      main: components['schemas']['PoseItem'][];
      cooldown: components['schemas']['PoseItem'][];
    };
    ClassMedia: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly class_record: number;
      /** @enum {string} */
      media_type: 'image' | 'video';
      /** Format: uri */
      file_url: string;
      /**
       * @description Empty when no thumbnail exists.
       * @default
       */
      thumbnail_url: string;
      /** @default  */
      caption: string;
      annotations: {
        [key: string]: unknown;
      } | null;
      /** @default 0 */
      sort_order: number;
    };
    ClassMediaCreateRequest: {
      /** @enum {string} */
      media_type: 'image' | 'video';
      /** Format: uri */
      file_url: string;
      /**
       * @description Empty when no thumbnail exists.
       * @default
       */
      thumbnail_url: string;
      /** @default  */
      caption: string;
      annotations?: {
        [key: string]: unknown;
      } | null;
      /** @default 0 */
      sort_order: number;
    };
    ClassMediaUpdateRequest: {
      /** @enum {string} */
      media_type?: 'image' | 'video';
      /** Format: uri */
      file_url?: string;
      /** @description Empty when no thumbnail exists. */
      thumbnail_url?: string;
      caption?: string;
      annotations?: {
        [key: string]: unknown;
      } | null;
      sort_order?: number;
    };
    ClassMediaSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassMedia'];
    };
    ClassMediaListData: {
      items: components['schemas']['ClassMedia'][];
      page: number;
      page_size: number;
      total: number;
    };
    ClassMediaListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassMediaListData'];
    };
    ClassRecordPlanSummary: {
      /** Format: int64 */
      readonly id: number;
      readonly title: string;
      /**
       * Format: float
       * @description Current plan progress percentage.
       */
      readonly progress: number;
    };
    ClassRecord: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /** Format: int64 */
      readonly attendance: number | null;
      /** @enum {string|null} */
      readonly attendance_status:
        'pending' | 'checked_in' | 'present' | 'late' | 'absent' | 'leave' | null;
      /** Format: int64 */
      readonly schedule: number | null;
      /** Format: int64 */
      readonly student: number;
      readonly student_name: string;
      /** Format: int64 */
      readonly trainer: number;
      readonly trainer_name: string;
      /** Format: int64 */
      readonly store: number;
      readonly plan: components['schemas']['ClassRecordPlanSummary'] | null;
      /** Format: date */
      readonly class_date: string;
      theme: string;
      readonly session_number: number;
      pose_sequence: components['schemas']['PoseSequence'];
      /** @default  */
      trainer_notes: string;
      /** @default  */
      homework: string;
      completion_rating: number | null;
      improvement_tags: string[];
      /** @default  */
      next_focus: string;
      /** @enum {string} */
      readonly status: 'draft' | 'completed';
      readonly media: components['schemas']['ClassMedia'][];
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    ClassRecordCreateRequest: {
      /** Format: int64 */
      attendance_id: number;
      /**
       * Format: int64
       * @description Optional TrainingPlan ID. Explicit null keeps the record unlinked.
       */
      plan?: number | null;
      theme: string;
      pose_sequence: components['schemas']['PoseSequence'];
      /** @default  */
      trainer_notes: string;
      /** @default  */
      homework: string;
      completion_rating?: number | null;
      /** @default [] */
      improvement_tags: string[];
      /** @default  */
      next_focus: string;
    };
    ClassRecordUpdateRequest: {
      theme?: string;
      pose_sequence?: components['schemas']['PoseSequence'];
      trainer_notes?: string;
      homework?: string;
      completion_rating?: number | null;
      improvement_tags?: string[];
      next_focus?: string;
    };
    ClassRecordSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassRecord'];
    };
    ClassRecordListData: {
      items: components['schemas']['ClassRecord'][];
      page: number;
      page_size: number;
      total: number;
    };
    ClassRecordListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ClassRecordListData'];
    };
    BatchStudentOverride: {
      completion_rating?: number;
      trainer_notes?: string;
      improvement_tags?: string[];
      homework?: string;
    };
    BatchClassRecordCommonData: {
      theme: string;
      pose_sequence: components['schemas']['PoseSequence'];
      /** @default  */
      trainer_notes: string;
      /** @default  */
      homework: string;
    };
    BatchClassRecordRequest: {
      /** Format: int64 */
      schedule_id: number;
      common_data: components['schemas']['BatchClassRecordCommonData'];
      student_overrides: {
        [key: string]: components['schemas']['BatchStudentOverride'];
      };
    };
    BatchClassRecordData: {
      created_count: number;
      items: components['schemas']['ClassRecord'][];
    };
    BatchClassRecordSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['BatchClassRecordData'];
    };
    FileUploadData: {
      /** Format: uri */
      file_url: string;
      /** @description Empty for videos. */
      thumbnail_url: string;
    };
    FileUploadSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['FileUploadData'];
    };
    ReportPersonSummary: {
      /**
       * Format: int64
       * @description accounts.User primary key.
       */
      id: number;
      name: string;
      /** Format: uri */
      avatar: string | null;
    };
    ReportRatingPoint: {
      /** Format: date */
      date: string;
      /** Format: int64 */
      class_record_id: number;
      rating: number;
    };
    ReportBodyAssessment: {
      /** Format: int64 */
      id: number;
      /** Format: date */
      date: string;
      height_cm: number | null;
      weight_kg: number | null;
      posture_spine: string;
      posture_pelvis: string;
      posture_shoulder: string;
      flexibility_score: number | null;
      core_strength_score: number | null;
      notes: string;
    };
    ReportBodyChanges: {
      height_cm: number | null;
      weight_kg: number | null;
      flexibility_score: number | null;
      core_strength_score: number | null;
    };
    ReportBodyComparison: {
      before: components['schemas']['ReportBodyAssessment'] | null;
      after: components['schemas']['ReportBodyAssessment'] | null;
      changes: components['schemas']['ReportBodyChanges'] | null;
      /** @enum {string|null} */
      reason:
        | 'NO_BODY_ASSESSMENTS'
        | 'NO_BASELINE_ASSESSMENT'
        | 'NO_END_ASSESSMENT'
        | 'SINGLE_BODY_ASSESSMENT'
        | null;
    };
    ReportFeedbackDistribution: {
      easy: number;
      moderate: number;
      hard: number;
    };
    ReportFeedbackComment: {
      /** Format: date */
      date: string;
      /** Format: int64 */
      class_record_id: number;
      improvement_note: string;
      comment: string;
    };
    ReportFeedbackSummary: {
      total: number;
      distribution: components['schemas']['ReportFeedbackDistribution'];
      representative_comments: components['schemas']['ReportFeedbackComment'][];
      /** @enum {string|null} */
      reason: 'NO_FEEDBACK_DATA' | null;
    };
    ReportTrainerComment: {
      /** Format: date */
      date: string;
      /** Format: int64 */
      class_record_id: number;
      /** Format: int64 */
      trainer_id: number;
      trainer_name: string;
      theme: string;
      comment: string;
    };
    ReportTrainingPlan: {
      /** Format: int64 */
      id: number;
      title: string;
      /** @enum {string} */
      status: 'active' | 'completed' | 'paused';
      /** Format: date */
      start_date: string;
      /** Format: date */
      end_date: string;
      target_frequency_per_week: number;
      focus_tags: string[];
      total_sessions: number;
      completed_sessions: number;
      progress_percentage: number;
    };
    ReportPreview: {
      student: components['schemas']['ReportPersonSummary'];
      trainer: components['schemas']['ReportPersonSummary'] | null;
      /** Format: date */
      range_start: string;
      /** Format: date */
      range_end: string;
      /** Format: date-time */
      generated_at: string;
      /** @description Completed ClassRecords in the inclusive report range. */
      total_sessions: number;
      /** @description Compatibility alias of total_sessions for the Phase 10 preview UI. */
      train_count: number;
      /** @description Present or late attendances divided by active-booking attendance records in range; null when no attendance exists. */
      attendance_rate: number | null;
      /** @description Mean ClassRecord completion rating; null when no ratings exist. */
      average_rating: number | null;
      rating_trend: components['schemas']['ReportRatingPoint'][];
      body_comparison: components['schemas']['ReportBodyComparison'];
      feedback_summary: components['schemas']['ReportFeedbackSummary'];
      trainer_comments: components['schemas']['ReportTrainerComment'][];
      training_plan: components['schemas']['ReportTrainingPlan'] | null;
      data_notes: (
        | 'NO_ATTENDANCE_DATA'
        | 'NO_RATING_DATA'
        | 'NO_FEEDBACK_DATA'
        | 'NO_BODY_ASSESSMENTS'
        | 'NO_BASELINE_ASSESSMENT'
        | 'NO_END_ASSESSMENT'
        | 'SINGLE_BODY_ASSESSMENT'
        | 'NO_TRAINING_PLAN'
      )[];
    };
    ReportPreviewSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ReportPreview'];
    };
    RecurringRule: {
      /** @description ISO weekday numbers where Monday is 1 and Sunday is 7. */
      weekdays: number[];
      weeks: number;
    };
    Schedule: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      /** Format: int64 */
      store: number;
      /** Format: int64 */
      room: number;
      /** Format: int64 */
      course_template: number;
      /** Format: int64 */
      trainer: number;
      /** Format: date */
      course_date: string;
      /** Format: time */
      start_time: string;
      /** Format: time */
      end_time: string;
      capacity: number;
      /** Format: date-time */
      booking_deadline?: string | null;
      /**
       * @default single
       * @enum {string}
       */
      schedule_mode: 'single' | 'recurring';
      recurring_rule?: components['schemas']['RecurringRule'] | null;
      /** @enum {string} */
      status: 'published' | 'cancelled' | 'completed';
      /** @description Number of active booked reservations; cancelled reservations are excluded. */
      readonly bookings_count: number;
      /** @description max(capacity - bookings_count, 0). */
      readonly remaining_capacity: number;
      readonly course_template_name: string;
      readonly trainer_name: string;
      readonly room_name: string;
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    ScheduleCreateRequest: {
      /** Format: int64 */
      store: number;
      /** Format: int64 */
      room: number;
      /** Format: int64 */
      course_template: number;
      /** Format: int64 */
      trainer: number;
      /** Format: date */
      course_date: string;
      /** Format: time */
      start_time: string;
      /** Format: time */
      end_time: string;
      capacity: number;
      /** Format: date-time */
      booking_deadline?: string | null;
      /**
       * @default single
       * @enum {string}
       */
      schedule_mode: 'single' | 'recurring';
      recurring_rule?: components['schemas']['RecurringRule'] | null;
      /**
       * Format: date
       * @description Optional inclusive cap for recurring creation.
       */
      end_date?: string;
      /** @enum {string} */
      status: 'published' | 'cancelled' | 'completed';
    };
    ScheduleUpdateRequest: {
      /** Format: int64 */
      store?: number;
      /** Format: int64 */
      room?: number;
      /** Format: int64 */
      course_template?: number;
      /** Format: int64 */
      trainer?: number;
      /** Format: date */
      course_date?: string;
      /** Format: time */
      start_time?: string;
      /** Format: time */
      end_time?: string;
      capacity?: number;
      /** Format: date-time */
      booking_deadline?: string | null;
      /** @enum {string} */
      schedule_mode?: 'single' | 'recurring';
      recurring_rule?: components['schemas']['RecurringRule'] | null;
      /** @enum {string} */
      status?: 'published' | 'cancelled' | 'completed';
    };
    ScheduleSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Schedule'];
    };
    RecurringScheduleCreateData: {
      created_count: number;
    };
    RecurringScheduleCreateSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['RecurringScheduleCreateData'];
    };
    ScheduleCreateSuccessResponse:
      | components['schemas']['ScheduleSuccessResponse']
      | components['schemas']['RecurringScheduleCreateSuccessResponse'];
    ScheduleListData: {
      items: components['schemas']['Schedule'][];
      page: number;
      page_size: number;
      total: number;
    };
    ScheduleListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['ScheduleListData'];
    };
    BookingScheduleBrief: {
      /**
       * Format: int64
       * @description accounts.User primary key, not StudentProfile ID.
       */
      id: number;
      course_template_name: string;
      trainer_name: string;
      room_name: string;
      /** Format: date */
      course_date: string;
      /** Format: time */
      start_time: string;
      /** Format: time */
      end_time: string;
      /** @enum {string} */
      status: 'published' | 'cancelled' | 'completed';
    };
    BookingStudentBrief: {
      /** Format: int64 */
      id: number;
      name: string;
      phone: string;
    };
    Booking: {
      /** Format: int64 */
      readonly id: number;
      /** Format: int64 */
      readonly company: number;
      schedule: components['schemas']['BookingScheduleBrief'];
      student: components['schemas']['BookingStudentBrief'];
      /** Format: date-time */
      readonly booking_time: string;
      /** @enum {string} */
      status: 'booked' | 'cancelled';
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    BookingCreateRequest: {
      /** Format: int64 */
      schedule_id: number;
      /**
       * Format: int64
       * @description accounts.User primary key, not StudentProfile ID. Required for staff proxy booking and omitted for student self-booking.
       */
      student_id?: number;
    };
    ScheduleBookingCreateRequest: {
      /**
       * Format: int64
       * @description accounts.User primary key, not StudentProfile ID. Required for staff proxy booking and omitted for student self-booking.
       */
      student_id?: number;
    };
    BookingSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Booking'];
    };
    BookingListData: {
      items: components['schemas']['Booking'][];
      page: number;
      page_size: number;
      total: number;
    };
    BookingListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['BookingListData'];
    };
    StudentClassRecordSummary: {
      id: components['schemas']['Id'];
      /** Format: date */
      class_date: string;
      theme: string;
      trainer_name: string;
      session_number: number;
      completion_rating: number | null;
      improvement_tags: string[];
      homework: string;
      has_feedback: boolean;
    };
    StudentPose: {
      name: string;
      duration_minutes: number;
      notes: string;
    };
    StudentClassMedia: {
      id: components['schemas']['Id'];
      /** @enum {string} */
      media_type: 'image' | 'video';
      /** Format: uri */
      file_url: string;
      thumbnail_url: string;
      caption: string;
    };
    StudentClassRecordDetail: {
      id: components['schemas']['Id'];
      /** Format: date */
      class_date: string;
      theme: string;
      trainer_name: string;
      session_number: number;
      completion_rating: number | null;
      improvement_tags: string[];
      homework: string;
      has_feedback: boolean;
      /** @description Reserved for future explicitly student-visible notes. Empty until the data model has a visibility flag; internal trainer notes are never exposed. */
      trainer_notes: string;
      next_focus: string;
      poses: components['schemas']['StudentPose'][];
      media: components['schemas']['StudentClassMedia'][];
    };
    StudentTrainingPlan: {
      id: components['schemas']['Id'];
      title: string;
      trainer_name: string;
      /** @enum {string} */
      status: 'active' | 'completed' | 'paused';
      /** Format: date */
      start_date: string;
      /** Format: date */
      end_date: string;
      target_frequency_per_week: number;
      completed_sessions_count: number;
      progress_percentage: number;
      goal_description: string;
      focus_tags: string[];
    };
    StudentNextClass: {
      schedule_id: components['schemas']['Id'];
      course_name: string;
      trainer_name: string;
      room_name: string;
      /** Format: date-time */
      start_at: string;
    };
    StudentHomeStats: {
      completed_sessions: number;
      /** @description Present-or-late booked attendances divided by all non-cancelled booked attendances. */
      attendance_rate: number;
      /** @description Consecutive distinct course dates with present-or-late status, stopping at the first missed attendance. */
      current_streak_days: number;
      active_plan_count: number;
    };
    StudentHome: {
      /** Format: date-time */
      generated_at: string;
      student_name: string;
      next_class: components['schemas']['StudentNextClass'] | null;
      stats: components['schemas']['StudentHomeStats'];
      active_plan: components['schemas']['StudentTrainingPlan'] | null;
      recent_record: components['schemas']['StudentClassRecordSummary'] | null;
    };
    StudentMembership: {
      type_label: string;
      /** @enum {string} */
      status: 'active' | 'expired' | 'frozen';
      /** Format: date */
      expires_at: string | null;
      remaining_sessions: number | null;
      balance_cents: number | null;
    };
    StudentLatestAssessment: {
      /** Format: date */
      assessed_at: string;
      weight_kg: number | null;
      /** @description Always null until a dedicated model field exists; the API does not infer health data. */
      body_fat_percentage: number | null;
      flexibility_score: number | null;
    };
    StudentProfileArchive: {
      student_name: string;
      phone: string;
      avatar_url: string | null;
      store_name: string;
      trainer_name: string;
      /** Format: date */
      joined_at: string;
      training_goals: string[];
      membership: components['schemas']['StudentMembership'] | null;
      latest_assessment: components['schemas']['StudentLatestAssessment'] | null;
    };
    StudentClassRecordListData: {
      items: components['schemas']['StudentClassRecordSummary'][];
      page: number;
      page_size: number;
      total: number;
    };
    StudentTrainingPlanListData: {
      items: components['schemas']['StudentTrainingPlan'][];
    };
    StudentHomeSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentHome'];
    };
    StudentClassRecordListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentClassRecordListData'];
    };
    StudentClassRecordSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentClassRecordDetail'];
    };
    StudentTrainingPlanListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentTrainingPlanListData'];
    };
    StudentTrainingPlanSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentTrainingPlan'];
    };
    StudentProfileArchiveSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentProfileArchive'];
    };
    StudentUser: {
      id: components['schemas']['Id'];
      name: string;
      phone: string;
      readonly avatar: string | null;
      is_active: boolean;
    };
    StudentAccountCreateRequest: {
      name: string;
      phone: string;
      /** Format: password */
      password: string;
    };
    MembershipStatusDetail: {
      /** @enum {string} */
      status: 'active' | 'expired' | 'suspended' | 'exhausted';
      is_valid: boolean;
      reason: string;
    };
    Membership: {
      /** @enum {string} */
      card_type: 'count' | 'month' | 'quarter' | 'year' | 'stored';
      /** @enum {string} */
      readonly status: 'active' | 'expired' | 'suspended' | 'exhausted';
      /** Format: date */
      starts_on: string | null;
      /** Format: date */
      expires_on: string | null;
      /** @description Non-null only for count cards. */
      remaining_count: number | null;
      /** @description Non-null only for stored cards; integer minor currency units. */
      balance_minor: number | null;
      active: boolean;
    };
    MembershipUpdateRequest: {
      /** @enum {string} */
      card_type?: 'count' | 'month' | 'quarter' | 'year' | 'stored';
      /** Format: date */
      starts_on?: string;
      /** Format: date */
      expires_on?: string;
      remaining_count?: number;
      balance_minor?: number;
      active?: boolean;
    };
    MembershipSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Membership'];
    };
    Student: {
      id: components['schemas']['Id'];
      user: components['schemas']['StudentUser'] | null;
      phone_normalized: string;
      display_name: string;
      claim_status: components['schemas']['ProfileClaimStatus'];
      company: components['schemas']['Id'] | null;
      home_store: components['schemas']['Id'] | null;
      /** Format: int64 */
      primary_trainer: number | null;
      /** @enum {string} */
      gender: '' | 'male' | 'female';
      /** Format: date */
      birth_date: string | null;
      emergency_contact: string;
      /** @enum {string} */
      member_card_type: 'count' | 'month' | 'quarter' | 'year' | 'stored';
      /** Format: date */
      member_card_start: string | null;
      /** Format: date */
      member_card_expire: string | null;
      member_card_balance: number;
      member_card_active: boolean;
      member_card_status: components['schemas']['MembershipStatusDetail'];
      /** @description Sensitive; returned only because this endpoint is restricted to authorized staff. */
      health_notes: string;
      /** @description Sensitive health data. */
      injury_history: string;
      /** @description Sensitive health data. */
      contraindications: string;
      training_goal: string;
      preferred_style: string;
      recent_assessment: components['schemas']['BodyAssessment'] | null;
      /** @enum {string} */
      status: 'active' | 'inactive' | 'unclaimed';
      /** Format: date-time */
      readonly created_at: string;
      /** Format: date-time */
      readonly updated_at: string;
    };
    StudentCreateRequest: {
      user: components['schemas']['StudentAccountCreateRequest'];
      home_store: components['schemas']['Id'];
      /** Format: int64 */
      primary_trainer?: number | null;
      /** @enum {string} */
      gender: 'male' | 'female';
      /** Format: date */
      birth_date?: string | null;
      emergency_contact: string;
      /** @enum {string} */
      member_card_type: 'count' | 'month' | 'quarter' | 'year' | 'stored';
      /** Format: date */
      member_card_start: string;
      /** Format: date */
      member_card_expire: string;
      /** @default 0 */
      member_card_balance: number;
      /** @default true */
      member_card_active: boolean;
      health_notes: string;
      injury_history: string;
      contraindications: string;
      training_goal: string;
      preferred_style: string;
    };
    StudentUpdateRequest: {
      home_store?: components['schemas']['Id'];
      /** Format: int64 */
      primary_trainer?: number | null;
      /** @enum {string} */
      gender?: 'male' | 'female';
      /** Format: date */
      birth_date?: string | null;
      emergency_contact?: string;
      health_notes?: string;
      injury_history?: string;
      contraindications?: string;
      training_goal?: string;
      preferred_style?: string;
    };
    StudentSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['Student'];
    };
    StudentListData: {
      items: components['schemas']['Student'][];
      page: number;
      page_size: number;
      total: number;
    };
    StudentListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentListData'];
    };
    StudentEligibility: {
      is_eligible: boolean;
      can_book: boolean;
      can_check_in: boolean;
      can_consume: boolean;
      /** @enum {string} */
      reason_code:
        'ELIGIBLE' | 'MEMBERSHIP_EXPIRED' | 'MEMBERSHIP_SUSPENDED' | 'MEMBERSHIP_EXHAUSTED';
      reason: string;
    };
    StudentEligibilitySuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['StudentEligibility'];
    };
    BodyAssessment: {
      id: components['schemas']['Id'];
      student: components['schemas']['Id'];
      /**
       * Format: date
       * @description Asia/Shanghai local calendar date; future dates are rejected.
       */
      assess_date: string;
      /**
       * Format: float
       * @description Centimetres.
       */
      height: number | null;
      /**
       * Format: float
       * @description Kilograms.
       */
      weight: number | null;
      posture_spine: string;
      posture_pelvis: string;
      posture_shoulder: string;
      flexibility_score: number | null;
      core_strength_score: number | null;
      /** @description Always an empty/read-only URL array in Phase 5; upload is deferred until the media contract is frozen. */
      readonly photos: string[];
      notes: string;
      /** Format: date-time */
      readonly created_at: string;
    };
    BodyAssessmentCreateRequest: {
      student: components['schemas']['Id'];
      /** Format: date */
      assess_date: string;
      /** Format: float */
      height?: number | null;
      /** Format: float */
      weight?: number | null;
      posture_spine?: string;
      posture_pelvis?: string;
      posture_shoulder?: string;
      flexibility_score?: number | null;
      core_strength_score?: number | null;
      notes?: string;
    };
    BodyAssessmentUpdateRequest: {
      /** Format: date */
      assess_date?: string;
      /** Format: float */
      height?: number | null;
      /** Format: float */
      weight?: number | null;
      posture_spine?: string;
      posture_pelvis?: string;
      posture_shoulder?: string;
      flexibility_score?: number | null;
      core_strength_score?: number | null;
      notes?: string;
    };
    BodyAssessmentSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['BodyAssessment'];
    };
    BodyAssessmentListData: {
      items: components['schemas']['BodyAssessment'][];
      page: number;
      page_size: number;
      total: number;
    };
    BodyAssessmentListSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['BodyAssessmentListData'];
    };
    BodyAssessmentTrendPoint: {
      assessment_id: components['schemas']['Id'];
      /** Format: date */
      assess_date: string;
      value: number;
    };
    BodyAssessmentTrend: {
      student_id: components['schemas']['Id'];
      /** @enum {string} */
      metric: 'height' | 'weight' | 'flexibility_score' | 'core_strength_score';
      /** @enum {string} */
      unit: 'cm' | 'kg' | 'score_1_10';
      /** @description False when fewer than two non-null points exist. */
      has_trend: boolean;
      /** @description Ascending by assess_date then id; missing values are omitted and never replaced by zero. */
      points: components['schemas']['BodyAssessmentTrendPoint'][];
    };
    BodyAssessmentTrendSuccessResponse: {
      /** @enum {string} */
      code: 'OK';
      message: string;
      data: components['schemas']['BodyAssessmentTrend'];
    };
  };
  responses: {
    /** @description 请求参数或业务校验失败 */
    BadRequest: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 未认证或令牌无效 */
    Unauthorized: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 权限不足 */
    Forbidden: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 资源不存在或为避免跨租户枚举而隐藏 */
    NotFound: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 唯一性或资源状态冲突 */
    Conflict: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 请求频率超过限制，响应包含 Retry-After 头 */
    RateLimited: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
    /** @description 内部错误，不泄露 traceback 或配置 */
    ServerError: {
      headers: {
        [name: string]: unknown;
      };
      content: {
        'application/json': components['schemas']['ErrorResponse'];
      };
    };
  };
  parameters: {
    PageParameter: number;
    PageSizeParameter: number;
    SearchParameter: string;
    OrderingParameter: string;
  };
  requestBodies: never;
  headers: never;
  pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
  listAttendances: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        schedule_id?: number;
        /** @description Super admin only. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Attendance list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AttendanceListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  retrieveAttendance: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Attendance detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AttendanceSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  studentCheckInAttendance: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student arrival recorded */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AttendanceSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  confirmAttendance: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        attendance_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['AttendanceConfirmationRequest'];
      };
    };
    responses: {
      /** @description Final attendance confirmed */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AttendanceSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  getAttendanceStats: {
    parameters: {
      query?: {
        /** @description accounts.User primary key, not StudentProfile ID. */
        student_id?: number;
        schedule_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student and/or schedule statistics */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AttendanceStatsSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  authLogin: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['LoginRequest'];
      };
    };
    responses: {
      /** @description 登录成功 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['LoginSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  authRefresh: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['TokenRefreshRequest'];
      };
    };
    responses: {
      /** @description 轮换成功，旧 Refresh Token 立即失效 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TokenRefreshSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  authLogout: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['LogoutRequest'];
      };
    };
    responses: {
      /** @description Refresh Token 已撤销 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  authGetMe: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 当前用户 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      500: components['responses']['ServerError'];
    };
  };
  authUpdateMe: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['MeUpdateRequest'];
      };
    };
    responses: {
      /** @description 更新后的当前用户 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  authChangePassword: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['PasswordChangeRequest'];
      };
    };
    responses: {
      /** @description 密码修改成功 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  listBodyAssessments: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        student_id?: number;
        ordering?: 'assess_date' | '-assess_date';
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Assessment list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BodyAssessmentListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createBodyAssessment: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['BodyAssessmentCreateRequest'];
      };
    };
    responses: {
      /** @description Created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BodyAssessmentSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveBodyAssessment: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        assessment_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BodyAssessmentSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteBodyAssessment: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        assessment_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Deleted */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateBodyAssessment: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        assessment_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['BodyAssessmentUpdateRequest'];
      };
    };
    responses: {
      /** @description Updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BodyAssessmentSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveBodyAssessmentTrend: {
    parameters: {
      query?: {
        metric?: 'height' | 'weight' | 'flexibility_score' | 'core_strength_score';
        date_from?: string;
        date_to?: string;
      };
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Trend */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BodyAssessmentTrendSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  listBookings: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        schedule_id?: number;
        status?: 'booked' | 'cancelled';
        date_from?: string;
        date_to?: string;
        ordering?: 'schedule_date' | '-schedule_date' | 'created_at' | '-created_at';
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Booking list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createBooking: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['BookingCreateRequest'];
      };
    };
    responses: {
      /** @description Booking created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveBooking: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        booking_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Booking detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  cancelBooking: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        booking_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Booking cancelled */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  uploadClassMediaFile: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'multipart/form-data': {
          /** Format: binary */
          file: string;
          /**
           * @description Optional when inferable from MIME type.
           * @enum {string}
           */
          media_type?: 'image' | 'video';
        };
      };
    };
    responses: {
      /** @description File stored */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['FileUploadSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
    };
  };
  listClassMedia: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
      };
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class media list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassMediaListSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  createClassMedia: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassMediaCreateRequest'];
      };
    };
    responses: {
      /** @description Media attached */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassMediaSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  retrieveClassMedia: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
        media_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Media detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassMediaSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteClassMedia: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
        media_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Media deleted */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  updateClassMedia: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
        media_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassMediaUpdateRequest'];
      };
    };
    responses: {
      /** @description Media updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassMediaSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  listClassRecords: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        student_id?: number;
        trainer_id?: number;
        schedule_id?: number;
        status?: 'draft' | 'completed';
        date_from?: string;
        date_to?: string;
        /** @description Comma-separated inclusive start and end dates. */
        date_range?: string;
        /** @description Super admin only. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class-record history */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createClassRecord: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassRecordCreateRequest'];
      };
    };
    responses: {
      /** @description Class record created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
    };
  };
  retrieveClassRecord: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class-record detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  updateClassRecord: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassRecordUpdateRequest'];
      };
    };
    responses: {
      /** @description Class record updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
    };
  };
  completeClassRecord: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class record completed */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
    };
  };
  unlinkClassRecordPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class record unlinked. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassRecordSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
    };
  };
  batchCreateClassRecords: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['BatchClassRecordRequest'];
      };
    };
    responses: {
      /** @description Batch created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BatchClassRecordSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
    };
  };
  listClassTemplates: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        scope?: 'personal' | 'company_shared';
        /** @description Super admin only. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class-template list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassTemplateListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createClassTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassTemplateCreateRequest'];
      };
    };
    responses: {
      /** @description Class template created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassTemplateSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveClassTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class-template detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassTemplateSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteClassTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Class template deleted */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateClassTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ClassTemplateUpdateRequest'];
      };
    };
    responses: {
      /** @description Class template updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ClassTemplateSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  listCompanies: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 公司列表 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CompanyListSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createCompany: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['CompanyCreateRequest'];
      };
    };
    responses: {
      /** @description 公司已创建 */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CompanySuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveCompany: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        company_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 公司详情 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CompanySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteCompany: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        company_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 公司已删除 */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateCompany: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        company_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['CompanyUpdateRequest'];
      };
    };
    responses: {
      /** @description 公司已更新 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CompanySuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  listCourseTemplates: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        search?: components['parameters']['SearchParameter'];
        ordering?: components['parameters']['OrderingParameter'];
        category?: 'private' | 'small_group' | 'group';
        difficulty?: 'beginner' | 'intermediate' | 'advanced';
        status?: components['schemas']['ResourceStatus'];
        /** @description Super admin only; other roles receive 403 when requesting another tenant. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Course template list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CourseTemplateListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createCourseTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['CourseTemplateCreateRequest'];
      };
    };
    responses: {
      /** @description Created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CourseTemplateSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveCourseTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CourseTemplateSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteCourseTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Deleted */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  updateCourseTemplate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        template_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['CourseTemplateUpdateRequest'];
      };
    };
    responses: {
      /** @description Updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['CourseTemplateSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  getAdminDashboard: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Management dashboard snapshot. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AdminDashboardSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      500: components['responses']['ServerError'];
    };
  };
  listFeedback: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        class_record_id?: number;
        /** @description accounts.User ID. Student visibility remains fixed to self. */
        student_id?: number;
        /** @description Super admin only. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Paginated feedback. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['FeedbackListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createFeedback: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['FeedbackCreateRequest'];
      };
    };
    responses: {
      /** @description Feedback created. */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['FeedbackSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveFeedback: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        feedback_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Feedback detail. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['FeedbackSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  requestStudentRegistrationVerificationCode: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['VerificationCodeRequest'];
      };
    };
    responses: {
      /** @description Delivery accepted */
      202: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['VerificationAcceptedResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      429: components['responses']['RateLimited'];
      /** @description SMS provider unavailable */
      503: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ErrorResponse'];
        };
      };
    };
  };
  verifyStudentRegistrationCode: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['VerificationCodeVerifyRequest'];
      };
    };
    responses: {
      /** @description One-time registration token */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['VerificationTokenResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      429: components['responses']['RateLimited'];
    };
  };
  registerStudent: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['StudentRegistrationRequest'];
      };
    };
    responses: {
      /** @description Registered and login-ready */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentRegistrationResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  listReminders: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        /** @description Return only reminders whose per-user state is unread. */
        unread_only?: boolean;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Paginated reminders ordered by priority, creation time and ID. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ReminderListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      500: components['responses']['ServerError'];
    };
  };
  markReminderRead: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        reminder_id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        'application/json': components['schemas']['ReminderActionRequest'];
      };
    };
    responses: {
      /** @description Complete updated reminder. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ReminderSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  dismissReminder: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        reminder_id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        'application/json': components['schemas']['ReminderActionRequest'];
      };
    };
    responses: {
      /** @description Complete updated reminder. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ReminderSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  previewStudentReport: {
    parameters: {
      query: {
        /** @description accounts.User primary key. */
        student_id: number;
        /** @description Inclusive range start. */
        start: string;
        /** @description Inclusive range end; cannot be in the future and the inclusive range cannot exceed 366 calendar days. */
        end: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Live report preview. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ReportPreviewSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  listRooms: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 场地列表 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['RoomListSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createRoom: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['RoomCreateRequest'];
      };
    };
    responses: {
      /** @description 场地已创建 */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['RoomSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveRoom: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        room_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 场地详情 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['RoomSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteRoom: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        room_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 场地已删除 */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateRoom: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        room_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['RoomUpdateRequest'];
      };
    };
    responses: {
      /** @description 场地已更新 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['RoomSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  listSchedules: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        date_from?: string;
        date_to?: string;
        store_id?: number;
        trainer_id?: number;
        course_type?: 'private' | 'small_group' | 'group';
        difficulty?: 'beginner' | 'intermediate' | 'advanced';
        /** @description Matches course-template name or trainer name. */
        search?: string;
        status?: 'published' | 'cancelled' | 'completed';
        /** @description Super admin only; other roles receive 403 for another tenant. */
        company_id?: number;
        ordering?:
          | 'course_date'
          | '-course_date'
          | 'start_time'
          | '-start_time'
          | 'created_at'
          | '-created_at';
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Schedule list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ScheduleListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createSchedule: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ScheduleCreateRequest'];
      };
    };
    responses: {
      /** @description Single schedule or recurring creation count */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ScheduleCreateSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveSchedule: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Schedule detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ScheduleSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteSchedule: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Deleted */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  updateSchedule: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ScheduleUpdateRequest'];
      };
    };
    responses: {
      /** @description Updated schedule */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ScheduleSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  bookSchedule: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
      };
      cookie?: never;
    };
    requestBody?: {
      content: {
        'application/json': components['schemas']['ScheduleBookingCreateRequest'];
      };
    };
    responses: {
      /** @description Booking created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  cancelScheduleBooking: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        schedule_id: number;
        booking_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Booking cancelled */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['BookingSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  listStores: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 门店列表 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StoreListSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createStore: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['StoreCreateRequest'];
      };
    };
    responses: {
      /** @description 门店已创建 */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StoreSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveStore: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        store_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 门店详情 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StoreSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteStore: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        store_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 门店已删除 */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateStore: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        store_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['StoreUpdateRequest'];
      };
    };
    responses: {
      /** @description 门店已更新 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StoreSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  getStudentHome: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student home. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentHomeSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  getStudentProfile: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student profile archive. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentProfileArchiveSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  getStudentClassRecords: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        date_from?: string;
        date_to?: string;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Completed class-record history. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentClassRecordListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  getStudentClassRecord: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        record_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student class-record detail. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentClassRecordSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  getStudentTrainingPlans: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student training plans. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentTrainingPlanListSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  getStudentTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student training-plan detail. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentTrainingPlanSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  listStudents: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        search?: components['parameters']['SearchParameter'];
        ordering?: components['parameters']['OrderingParameter'];
        status?: components['schemas']['ResourceStatus'];
        membership_status?: 'valid' | 'expired' | 'insufficient';
        store_id?: number;
        trainer_id?: number;
        expiring_days?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Student list */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createStudent: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['StudentCreateRequest'];
      };
    };
    responses: {
      /** @description Created */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveStudent: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Detail */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  updateStudent: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['StudentUpdateRequest'];
      };
    };
    responses: {
      /** @description Updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveStudentMembership: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Membership */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['MembershipSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  updateStudentMembership: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['MembershipUpdateRequest'];
      };
    };
    responses: {
      /** @description Updated */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['MembershipSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveStudentEligibility: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        student_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Eligibility */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['StudentEligibilitySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  getHealth: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 成功 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['HealthSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      500: components['responses']['ServerError'];
    };
  };
  getReadiness: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description All required dependencies are ready. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['DependencyProbeSuccessResponse'];
        };
      };
      /** @description One or more required dependencies are not ready. */
      503: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ErrorResponse'];
        };
      };
    };
  };
  getStartup: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Startup dependencies are ready. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['DependencyProbeSuccessResponse'];
        };
      };
      /** @description Startup dependencies are not ready. */
      503: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['ErrorResponse'];
        };
      };
    };
  };
  getVersion: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 成功 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['DraftSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      500: components['responses']['ServerError'];
    };
  };
  listTrainingPlans: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        /** @description StudentProfile primary key. */
        student_id?: number;
        trainer_id?: number;
        status?: 'active' | 'completed' | 'paused';
        /** @description Super admin only. */
        company_id?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Training-plan list. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
    };
  };
  createTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['TrainingPlanCreateRequest'];
      };
    };
    responses: {
      /** @description Training plan created. */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      429: components['responses']['RateLimited'];
    };
  };
  retrieveTrainingPlan: {
    parameters: {
      query?: {
        linked_records_page?: number;
        linked_records_page_size?: number;
      };
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Training-plan detail. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanDetailSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
    };
  };
  deleteTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Training plan deleted. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  updateTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['TrainingPlanUpdateRequest'];
      };
    };
    responses: {
      /** @description Training plan updated. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
    };
  };
  completeTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Training plan completed. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  pauseTrainingPlan: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        plan_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Training plan paused. */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['TrainingPlanSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
    };
  };
  usersList: {
    parameters: {
      query?: {
        page?: components['parameters']['PageParameter'];
        page_size?: components['parameters']['PageSizeParameter'];
        search?: components['parameters']['SearchParameter'];
        role?: components['schemas']['UserRole'];
        is_active?: boolean;
        store_id?: number;
        ordering?: 'name' | '-name' | 'id' | '-id';
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 分页用户 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserListSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      500: components['responses']['ServerError'];
    };
  };
  usersCreate: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['UserCreateRequest'];
      };
    };
    responses: {
      /** @description 用户创建成功 */
      201: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      409: components['responses']['Conflict'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  usersRetrieve: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        user_id: number;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description 用户详情 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserSuccessResponse'];
        };
      };
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      500: components['responses']['ServerError'];
    };
  };
  usersUpdate: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        user_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['UserUpdateRequest'];
      };
    };
    responses: {
      /** @description 更新后的用户 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['UserSuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
  usersResetPassword: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        user_id: number;
      };
      cookie?: never;
    };
    requestBody: {
      content: {
        'application/json': components['schemas']['ResetPasswordRequest'];
      };
    };
    responses: {
      /** @description 密码已重置 */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['EmptySuccessResponse'];
        };
      };
      400: components['responses']['BadRequest'];
      401: components['responses']['Unauthorized'];
      403: components['responses']['Forbidden'];
      404: components['responses']['NotFound'];
      429: components['responses']['RateLimited'];
      500: components['responses']['ServerError'];
    };
  };
}
