# Admin training-record hierarchy design QA

- Source visual truth: `C:\Users\82759\xwechat_files\wxid_k769pwlnh4q922_75d7\temp\RWTemp\2026-08\9e20f478899dc29eb19741386f9343c8\30720491908ef9a5572cc0272132274c.png`
- Related member-detail reference: `C:\Users\82759\xwechat_files\wxid_k769pwlnh4q922_75d7\temp\RWTemp\2026-08\9e20f478899dc29eb19741386f9343c8\3ce8df5a277451e6e9012540c79b086a.png`
- Implementation: `http://127.0.0.1:4174/courses/2` and `http://127.0.0.1:4174/training-records/1`
- Viewport: in-app browser default desktop viewport; full-page captures reviewed.
- State: authenticated owner, finished private course, one associated member training record, no uploaded media.

## Full-view comparison evidence

The course detail keeps the established sidebar, header, white cards, light-gray canvas, compact type scale, bordered panels and rounded corners. The training-record region now matches the reference hierarchy: a titled index panel with count, media thumbnail, date, member, record excerpt, venue/coach metadata and a clear detail affordance. It no longer expands the full record inside the course page.

The independent detail route preserves the same visual system and presents record identity, member, coach, venue, time, five content fields and media in one focused page.

## Focused region comparison evidence

The record card was compared against the supplied `COURSE RECORDS` crop. Width is capped at 365px, the media area is 170px tall, content is separated by a border, and the footer provides a right-aligned record-detail affordance. No new raster asset was required because the visible state is the intentional no-media empty state and uses the existing Phosphor upload icon.

## Required fidelity surfaces

- Fonts and typography: existing Manrope/Inter hierarchy retained; uppercase eyebrow, Chinese heading, metadata and body weights match the current admin system.
- Spacing and layout rhythm: existing 18px section gap, 24px record grid padding, 13px grid gap and 12px card radius retained; thumbnail height aligned more closely to the reference.
- Colors and tokens: existing `--line`, white panels, gray canvas and muted metadata colors reused without introducing a new palette.
- Image quality and assets: record media uses the actual signed image/video URL; the empty state uses the existing icon library rather than a placeholder illustration.
- Copy and content: course page explicitly labels the area as member training-record indexes; card CTA says “查看记录”; record details live only on the independent route.

## Interaction verification

- Member detail record card navigates to `/training-records/1`.
- Independent record page renders the complete record and links back to `/courses/2`.
- Course detail renders only the record-card index and its card navigates to the independent record page.
- Browser console errors: none.
- Production build: `npm.cmd run build --workspace @newyoga/admin` passed.

## Findings

No actionable P0/P1/P2 visual or interaction mismatch remains for the requested hierarchy. The current backend fixture has one member per private course, while the UI index accepts and renders multiple record entries so it can display different members when the data model exposes them.

## Comparison history

- Earlier implementation expanded one complete training record directly below course details and routed member thumbnails to the course.
- Fixed by introducing a reusable record-card index, an independent record-detail route, and card navigation by record ID.
- Post-fix browser evidence confirms the requested member card → record detail and course → member record indexes flows.

final result: passed
