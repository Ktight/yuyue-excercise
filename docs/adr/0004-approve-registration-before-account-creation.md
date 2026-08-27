# Approve member registration before creating an account

Public registration creates a registration application containing a password hash, not a disabled or partially usable account. An owner review atomically creates and binds the member account and member profile only on approval; rejection creates neither. This keeps unapproved applicants outside authentication and avoids adding a third account lifecycle status solely for onboarding.
