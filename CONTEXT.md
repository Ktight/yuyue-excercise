# NewYoga Studio Operations

NewYoga manages private-studio identities, people profiles, course delivery, and the controlled onboarding of new members.

## Language

**Registration Application**:
A prospective member's pending request to join the studio; it is not an account and cannot authenticate.
_Avoid_: Pending account, unapproved member

**Member Account**:
An approved login identity carrying the member role and bound to exactly one member profile.
_Avoid_: Registration, applicant

**Registration Review**:
The owner's decision to approve or reject a pending registration application.
_Avoid_: Notification handling, account activation

**Current Coach Assignment**:
The present operational relationship that determines which coach may manage a member and schedule courses for them.
_Avoid_: Permanent coach, course coach

**Member Training Record**:
The teaching record for one participating member in one delivered course. A group course therefore has one independently editable record per participant, while media remains attached to that member's record.
_Avoid_: Course-wide record, shared class record
