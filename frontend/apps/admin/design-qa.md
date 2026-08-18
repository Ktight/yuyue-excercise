# Admin UI Design QA

- Source visual truth: `C:/Users/82759/Downloads/DESIGN-cal.md`, the existing NewYoga admin shell, and `C:/Users/82759/xwechat_files/wxid_k769pwlnh4q922_75d7/temp/RWTemp/2026-08/9e20f478899dc29eb19741386f9343c8/8c5de94cb5fd125c787b64c488d7771c.png`.
- Rendered implementation: `D:/newyoga/design-qa-artifacts/admin-venue-detail.png`, `D:/newyoga/design-qa-artifacts/admin-course-detail.png`, and `D:/newyoga/design-qa-artifacts/admin-create-venue.png`.
- Side-by-side evidence: `D:/newyoga/design-qa-artifacts/venue-detail-comparison.png`.
- Viewport: in-app browser desktop viewport, 768px capture width.
- States checked: workbench, all four lists, all four detail routes, settings, four create drawers, course training-record state.

## Full-view comparison

The original NewYoga shell proportions, white/soft-gray surfaces, fixed sidebar, 8–16px radius hierarchy, monochrome actions, Manrope display headings, Inter UI text, and restrained status colors are preserved. The broken raw HTML-like detail content has been restored to the same card and spacing language as the workbench and list pages.

## Focused comparison

- Venue detail: entity hero, status, edit action, profile card, and usage history now align to the existing shell grid and card treatment.
- Course detail: course facts, lifecycle panel, and linked training-record section share the same layout rhythm and data hierarchy.
- Create drawer: 480px right sheet, blurred overlay, exact form spacing, rounded inputs, validation/help copy, and black primary action match the established UI.

## Required fidelity surfaces

- Fonts and typography: Manrope/Inter split, weights, hierarchy, and tracking preserved.
- Spacing and layout rhythm: 248px sidebar, 40px desktop content gutters, 12–16px cards, and existing responsive breakpoints preserved.
- Colors and tokens: existing `--ink`, `--muted`, `--line`, canvas, semantic badges, and near-black CTA retained.
- Image quality and assets: existing avatar/media URLs render directly; Phosphor remains the established icon library; no placeholder SVG or CSS icon art introduced.
- Copy and content: all restored pages use readable Simplified Chinese and backend object terminology.

## Interaction verification

- All ten routes loaded without a data error.
- All four create drawers opened with the correct object-specific fields.
- Detail-to-course navigation is keyboard accessible.
- Member selection in the course drawer is filtered by the selected current coach.
- Create/edit actions call the existing public APIs instead of reporting a fake success.
- Admin production build passed; no mojibake markers or old `WorkspaceView` reference remain.

## Comparison history

1. Earlier state: detail pages rendered as partially unstyled raw content and create/edit actions were lost or fake.
2. Fix: split the monolith into layout, shared components, and route-specific pages; restored existing visual tokens and connected real API mutations.
3. Post-fix evidence: venue detail, course detail, and create-drawer screenshots above show consistent structure and styling; all requested routes and drawer states were exercised in the browser.

## Findings

No actionable P0, P1, or P2 visual differences remain for the current admin UI target.

final result: passed
