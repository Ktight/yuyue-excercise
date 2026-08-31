# Cal Refresh — Admin ADM01–ADM40

Status: complete / ready-for-integration

## Scope

- Visual truth: `C:/Users/82759/Downloads/DESIGN-cal.md`
- Selected reference: `D:/newyoga/.scratch/frontend-flow-review/browser-audit-2026-08-28/design-cal-selected-option-2.png`
- Owned source: `frontend/src/views/admin/**`, `frontend/src/components/admin/**`, admin-only tests.
- Preserved: all role gates, literal API paths and request bodies, lifecycle/state-machine rules, LIVE/PARTIAL/TARGET maturity, route motion and router registration.

## Implementation

1. `frontend/src/views/admin/AdminPageRenderer.vue`
   - Added one `.admin-page-renderer[data-admin-page]` boundary around every ADM01–ADM40 renderer branch.
   - Kept the existing component map unchanged: ADM26 Schedule, ADM27/30 Booking, ADM28/29 ScheduleForm, and all remaining shared admin workspaces.
   - Loads the admin-only Cal refresh stylesheet; no global selector or route transition was added.

2. `frontend/src/views/admin/adminCalRefresh.css`
   - Uses the shared Cal tokens now defined by the total-control layer (`--color-primary`, text, surface, hairline, semantic colors, radii).
   - Unifies non-dashboard admin headers as a flat white title band with a hairline divider.
   - Unifies primary actions to near-black, secondary actions to white/hairline, and danger/success actions to existing semantic colors.
   - Normalizes filter/tool forms, editors, inputs, table shells, cards, empty/error/loading surfaces and status pills to 8/12px radii with no gradients or oversized elevation.
   - Covers shared organization, account, registration, student, assessment, membership, course-template, planning, class-record, shared-template, feedback and report workspaces.
   - Covers reused scheduling pages inside management routes without changing their training-side implementation.
   - Adds a 560px contract: one-column filters/forms/rows, collapsed detail grids, hidden dense table headers, two-column calendar cells and renderer-level horizontal clipping.

3. `frontend/tests/admin-cal-refresh.test.ts`
   - Proves exactly 40 admin page identities share the same visual boundary.
   - Freezes token usage, no-gradient Cal surface contract and the 560px no-overflow CSS contract.

## Verification

- `npm.cmd test -- --run tests/admin-cal-refresh.test.ts`
  - 1 file, 3/3 tests passed.
- Admin regression set:
  - `admin-workspaces`, `admin-phase8-workspaces`, `admin-course-scheduling-flow`, `admin-teaching-results-flow`, `admin-dashboard-targets-flow`, `account-list-create-flow`, `organization-lifecycle-flow`, `registration-review-flow`, `student-management-flow`
  - 9 files, 171/171 tests passed.
- Focused renderer/dashboard rerun:
  - `admin-cal-refresh`, `admin-workspaces`, `admin-dashboard-targets-flow`
  - 3 files, 49/49 tests passed after the test fixture correction.
- `npm.cmd run typecheck`: passed.
- `npm.cmd run build`: passed, Vite 693 modules transformed.

## Total-control integration / visual QA

- No edits were made to `AdminLayout.vue`, `AdminWorkspacePage.vue`, `AdminDashboardWorkspace.vue`, global styles, router, API/contracts, docs or maturity.
- The running Docker preview was intentionally not rebuilt from this execution window because Docker/frontend serving belongs to total control. Total control should rebuild/reload the shared preview after merging all role refreshes, then perform the final desktop and 375px browser sweep.
- Final browser QA should sample at least one page from each shape family: ADM02 list, ADM04 editor, ADM15 decision form, ADM19 detail, ADM21 media form, ADM26 calendar, ADM27 roster, ADM32 split detail, ADM34 media detail and ADM40 frozen report.
