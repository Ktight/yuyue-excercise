# Cal Refresh — Student S01–S13

Status: source-complete / awaiting-total-browser-qa

## Ownership and source truth

- Scope was limited to `frontend/src/views/student/**` and `frontend/src/components/student/**`.
- Visual truth: `C:/Users/82759/Downloads/DESIGN-cal.md` and `D:/newyoga/.scratch/frontend-flow-review/browser-audit-2026-08-28/design-cal-selected-option-2.png`.
- No router, API, contract, shared layout, global style, maturity, domain document, or backend change was made.
- LIVE/TARGET semantics, permissions, API calls, route motion, loading/empty/error states, and all existing interaction logic were preserved.

## Files changed

- `frontend/src/components/student/StudentPageScaffold.vue`
- `frontend/src/components/student/StudentTargetPage.vue`
- `frontend/src/views/student/AssessmentHistory.vue`
- `frontend/src/views/student/Membership.vue`

## Coverage strategy

- S01–S08 and S10–S12 all render through `StudentPageScaffold`; its tokenized Cal-style surface now covers page headers, cards, metric grids, list rows, pill tabs, filters, inputs, textareas, black primary buttons, disabled/focus states, empty/error notices, course/media cards, timelines and mobile wrapping.
- TARGET pages rendered through `StudentTargetPage` retain truthful “暂未开放” behavior while using the same flat title hierarchy, blue accent, thin hairlines, compact 10–12px cards, and neutral status notice.
- S09 `AssessmentHistory` and S13 `Membership` do not use the shared scaffold, so their local visual layers were independently aligned: flat headers, compact white cards, blue metrics, structured filters, status pills, private-media aspect ratio, and 375px stacking.
- Mobile rules explicitly cover 375px/390px widths: 12–14px page gutters, two-column metrics where readable, single-column forms/filter bars, full-width CTAs, 64px media thumbnails, scroll-safe pill tabs, and `overflow-x:hidden`.
- Old coral gradients, 18–22px generic rounded cards, and coral primary accents were removed or overridden within the student-owned layer. Blue is used as an informational accent; primary actions are black.

## Verification

- Student regression command:
  `npm.cmd test -- --run tests/student-pages.test.ts tests/student-booking-flow.test.ts tests/student-cancel-booking-flow.test.ts tests/student-self-check-in-flow.test.ts tests/student-records-feedback-flow.test.ts tests/student-plans-assessments-reports-flow.test.ts tests/student-personal-training-data-flow.test.ts tests/student-membership-profile-flow.test.ts`
- Result: **8 files / 208 tests passed**.
- `npm.cmd run typecheck`: **passed**.
- No new test warning was introduced; existing Vant/router mount warnings remain non-failing.

## Browser QA handoff

- Existing authenticated student preview was inspected at `375 × 812` before container rebuild.
- Evidence path: `D:/newyoga/.scratch/frontend-flow-review/browser-audit-2026-08-28/cal-student-home-375x812.png`.
- The running `8095` frontend was still the previous image (`26px` heading, `18px` panel radius, coral gradient), confirming that a unified frontend container rebuild is required before judging the new CSS.
- No horizontal overflow existed in the pre-rebuild capture (`scrollWidth 360` within `innerWidth 375`) and browser console errors were empty.
- Source writes are now stopped. Total controller owns the unified container rebuild and final S01–S13 browser/design-QA capture so concurrent windows are not packaged mid-write.

## Remaining verification

- After the total-controller rebuild, capture at least S01 dashboard, S02 filtered list, S03 detail/CTA, S04 tabs/history, S05 check-in, S07 media/form, S09 private-image cards, S11 report detail, and S13 membership at `375 × 812`.
- Confirm each route has no horizontal overflow, body copy does not clip, pills remain readable, main CTAs stay reachable, and console errors remain empty.
