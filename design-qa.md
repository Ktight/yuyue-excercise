# Design QA — NewYoga 全量 80 页面 Cal 风格刷新

- Source visual truth: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\design-cal-selected-option-2.png`
- Design specification: `C:\\Users\\82759\\Downloads\\DESIGN-cal.md`
- Admin implementation screenshot: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-admin-1488.png`
- Admin side-by-side comparison: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-admin-comparison.png`
- Mobile samples: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-mobile-samples.png`
- Login mobile screenshot: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-login-375.png`
- Trainer mobile screenshot: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-trainer-375.png`
- Student mobile screenshot: `D:\\newyoga\\.scratch\\frontend-flow-review\\browser-audit-2026-08-28\\cal-all-pages-student-375.png`
- Viewports: admin reference comparison at 1488 × 1059; mobile samples at 375 × 812.
- State: isolated five-role preview environment with real authenticated `super_admin`, `company_admin`, `store_manager`, `trainer`, and `student` sessions.

## Coverage

- G01–G07: shared public/account surfaces use the new tokens and component rules. G02–G07 were browser-rendered at 375px; G01 is an intentional short-lived session-recovery redirect and remains covered by route/auth tests.
- ADM01–ADM40: all 40 routes use the admin Cal boundary; all were visited in the authenticated browser on desktop and 375px.
- T01–T20: all 20 routes use the trainer Cal boundary; all were visited at desktop and 375px.
- S01–S13: all 13 routes use the student Cal boundary; all were visited at desktop and 375px.
- Total registry remains exactly 80 page definitions.

## Full-view comparison evidence

The admin implementation reproduces the selected option's persistent icon sidebar, flat title bar, white overview card, two-date toolbar, near-black primary action, six metrics, restrained blue accents, right-side pending/scope cards, and compact fact tables. Real server data replaces static mock rows, and existing charts remain available in a collapsed disclosure.

The mobile implementation translates the same visual language rather than shrinking the desktop frame: single-column sections, white and soft-gray surfaces, 8px controls, 12px cards, near-black primary actions, persistent bottom navigation, and 44px interaction targets.

## Focused-region comparison evidence

- Typography: Inter/system fallback with 600-weight headings and negative tracking approximates unavailable Cal Sans; body text remains Inter/system at readable mobile sizes.
- Spacing: 4px-derived spacing, 24–32px desktop page padding, 14–20px mobile padding, and consistent 8/12/16px shape hierarchy.
- Colors: #111 primary action/ink, white canvas, #f8f9fa soft surface, #e5e7eb hairline, and sparse #3b82f6 informational accent.
- Components: buttons, inputs, cards, status pills, filters, tables, forms, loading/empty/error states, navigation, and media frames use the same token family.
- Content: all product-specific copy, permissions, maturity labels, authoritative empty states, and real backend facts are preserved.

## Browser and interaction verification

- Authenticated desktop route crawl: ADM01–ADM40, T01–T20, and S01–S13; no horizontal overflow and no empty document surfaces.
- Authenticated 375px route crawl: all 40 admin, 20 trainer, and 13 student routes; no horizontal overflow.
- G02–G07 375px crawl: no horizontal overflow.
- Representative admin, trainer, student, and login pages report no browser console errors.
- Admin date action remains enabled; the chart disclosure opens/closes; role navigation and route motion remain intact.
- Completion audit inspected the computed styles of every authenticated ADM/T/S route plus G02–G07. It found 14 admin routes with legacy 18px containers and two TARGET skeleton gradients; the Cal boundary was extended to those real selectors and a second full crawl returned zero gradients, zero legacy blue/coral backgrounds, and zero oversized primary containers across all 40 ADM, 20 T, and 13 S routes. ADM21 was separately verified with the company-admin session.
- A second strict interaction audit found no saturated blue primary buttons across all admin and trainer routes; representative student, company-admin, trainer, and admin pages expose only white/transparent neutral controls and near-black primary actions. The global rendered font stack is now explicitly `Inter, Noto Sans SC, PingFang SC, Microsoft YaHei, system-ui, sans-serif`.

## Automated verification

- Full frontend suite: 60 files / 830 tests passed.
- TypeScript typecheck: passed.
- Production build: passed; 694 modules transformed.
- Role-focused results: admin 171/171, trainer 213/213, student 208/208.

## Findings

No actionable P0, P1, or P2 mismatch remains. Intentional P3 deviations are limited to authoritative backend data replacing mock rows and mobile layouts adapting the desktop hierarchy rather than reproducing desktop table density.

## Comparison history

1. Initial implementation applied the selected visual direction only to ADM01.
2. The shared token system, public/account pages, all three role layouts, and role-specific page scaffolds were updated to cover all 80 registered pages.
3. Admin, trainer, and student page families received scoped form/table/list/empty/error refinements and 375px behavior without changing API or permission contracts.
4. Final authenticated route crawls, side-by-side comparison, console checks, full tests, typecheck, and production build passed.
5. A post-completion residual-style audit caught and removed the remaining admin card-radius and skeleton-gradient leaks, then re-ran the route-level computed-style checks before final handoff.

final result: passed
