# NewYoga Training Operations

NewYoga manages tenant-isolated yoga companies, their stores and training delivery, from published schedules and bookings through attendance, individual class records, feedback, and progress reports.

## Organization

**Company**:
The tenant boundary that owns stores, accounts, course offerings, and training data.
_Avoid_: Studio, organization, merchant

**Store**:
A company's operating location and the management boundary for a store manager.
_Avoid_: Venue, branch, campus

**Room**:
A capacity-constrained teaching space within one store.
_Avoid_: Store, venue, location

## People and Access

**User Account**:
A login identity with exactly one platform role and, except for a super administrator, exactly one company.
_Avoid_: Profile, person, multi-role account

**Student Registration Application**:
A tenant-scoped request for a new student identity that remains outside authentication until an authorized reviewer atomically approves it into an account, student profile, and membership entitlement.
_Avoid_: Disabled account, partially created student, self-approved registration

**Registration Tracking Credential**:
An unguessable proof held by an applicant to read the status of exactly one student registration application before a login identity exists.
_Avoid_: Login token, mobile-number lookup, reusable password

**Student Profile**:
The business record for a student, including home store, primary trainer, health context, training goals, and current membership entitlement.
_Avoid_: Student account, member account

**Primary Trainer Assignment**:
The current relationship granting one trainer responsibility for a student's planning and ongoing follow-up; it does not restrict the student's course choices.
_Avoid_: Exclusive trainer, course trainer, permanent trainer

**Membership Entitlement**:
The student's current time-based, count-based, or stored-value eligibility to attend courses.
_Avoid_: Payment, order, subscription account

**Membership Entitlement Change**:
An immutable audit fact recording one authorized renewal, card replacement, balance correction, attendance deduction, or deduction correction with before-and-after entitlement snapshots.
_Avoid_: Silent balance edit, payment order

**Body Assessment**:
A dated observation of one student's measurements, posture, flexibility, core strength, and private assessment images.
_Avoid_: Medical diagnosis, class record, live profile field

## Courses and Delivery

**Course Template**:
A reusable definition of what is taught, including category, default duration, capacity, difficulty, and entitlement cost.
_Avoid_: Course schedule, class record

**Course Schedule**:
One concrete occurrence of a course template at a specific store, room, time, and trainer.
_Avoid_: Course template, recurring series, booking

**Schedule Status Change**:
An immutable audit fact for one schedule publication, cancellation, or completion, including the actor or system source.
_Avoid_: Overwritten status timestamp, booking cancellation

**Course Booking**:
One student's active or cancelled intention to attend one course schedule.
_Avoid_: Course schedule, attendance

**Booking Status Change**:
An immutable audit fact for one booking creation, cancellation, restoration, or schedule-driven cancellation, including its entitlement-reservation change.
_Avoid_: Overwritten cancellation fields, attendance

**Attendance**:
The recorded outcome of one booking: present, late, absent, or on leave, including any membership deduction.
_Avoid_: Booking, check-in button

**Attendance Correction**:
An immutable audit fact describing an authorized change to an attendance outcome or its entitlement deduction.
_Avoid_: Attendance deletion, silent status edit

**Training Plan**:
A trainer-authored, time-bounded set of goals and focus areas for a student.
_Avoid_: Course template, class template, permanent plan

**Class Record**:
The individual training record for one student in one attended course schedule; a group course produces one independently editable record per participant.
_Avoid_: Shared class record, course-wide record, attendance

**Class Template**:
Reusable draft content for composing class records, owned by one trainer or shared within one company.
_Avoid_: Course template, class record

## Outcomes

**Student Feedback**:
The student's single subjective response to one completed class record.
_Avoid_: Trainer notes, attendance rating

**Progress Report**:
A published or draft snapshot summarizing one student's training outcomes over a defined period.
_Avoid_: Live dashboard, mutable aggregate

**Operational Alert**:
A derived, user-scoped warning about an actionable business condition such as an expiring membership or unfinished class record.
_Avoid_: Notification message, persisted business event
