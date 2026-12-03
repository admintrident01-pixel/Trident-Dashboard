# Trident Dashboard — UI interaction map

Generated 14 November 2026 and extended after the professional-polish and schedule
overlap review on 30 November 2026 from the local preview at
`http://127.0.0.1:18780/`.
The crawl covered all 12 portal screens plus the embedded quote builder and time
sheet. It recorded 714 rendered interactive nodes; after removing the shared shell
and nested SVG/text nodes, that is 377 page-level native controls plus the card,
row, drag and resize targets listed below.

The visual rule for every item in this map is documented in `THEME-RULE.md` and
implemented in `public/trident-ui-theme.css`.

## Shared shell (every screen)

| Object | Behaviour | Themed treatment |
| --- | --- | --- |
| Skip to page content | Keyboard skip link | Visible only on focus, teal focus ring |
| Trident logo / home | Returns to the role home | Black-to-navy header field, soft opacity lift |
| 13 navigation tabs | My day, Quotes, Tech schedule, On call, Time sheet, Leave forms, Labour payables, Vehicle checks, Stock, Settings, Shared resources, Reminders | Active tab has a white wash and amber underline; hover reveals a partial amber rule |
| Unpin / Pin | Toggles persistent navigation | Amber-tinted pressed state, ghost white button |
| Hide navigation | Collapses the header | Ghost icon button, chevron-up |
| Sign out | Ends the session | Ghost outlined button |
| Account label | Email and role | Hidden below 1600px to protect the last navigation tab |
| Local-development notice | Environment message | Amber dot, warm strip |

The header gradient begins at `#202020`, the exact background sampled from
`public/trident-logo.png`, holds across the logo, then deepens through `#060c13`
to ink and navy. Matching the asset removes the rectangular seam around the logo.

## Screen map

| Screen | Page-level controls | Main interactive objects | Theme notes |
| --- | ---: | --- | --- |
| My day | 21 | Refresh, previous/next day, date field, Today, Day summary, Finish day, Custom job, reminder rows, history sort headers, pagination, preview email | Reminder rows use a teal hover wash and a nudging chevron; Finish day is the primary action. Below 700px, admin reminders become labelled cards with a full-width action |
| Reminders | 10 | Refresh deadlines, rows-per-page, pagination, four sort headers, preview email | Compact table controls, teal sort triangles; reminder rows reflow to cards below 700px without losing sorting |
| Quotes (dashboard) | 19 | Quote dashboard, New quote, All/Drafts/Completed filters, search, five sort headers, pagination, Open draft, Delete, Quote dashboard | Amber New quote; pill filters; navy active filter with amber inset |
| Quotes (editor) | 20+ form fields, line editors | Quote details/Calculate labour tabs, quote type, number/date/by, customer and client fields, job details, equipment/vehicle, wording, line items, Add item, notes, Save draft, Load draft, Email quote, Finalise & save PDF, Delete draft | Ghost actions on the navy toolbar; amber Finalise; navy active tab with amber rule |
| Tech schedule | 30 | Search, schedule checks disclosure, cancelled checkbox, previous/next day, date, compact first-name technician filter, weekday buttons with undo/redo pinned at the right of Friday, sync refresh, Book appointment, eight technician swap selects, eight appointment tracks, appointment cards, zoom controls. Bulk Move/Book/Unbook/Optional/Delete stay in the block context menu | 32px dense buttons; amber Book appointment; teal selection and drop states; 13px block checkboxes centred in the colour rail; travel labels clipped to 9px/10px icon so they cannot bleed into neighbouring blocks. Appointments, notes, lunch and manual/saved travel share side-by-side overlap lanes without changing saved times; approved leave is the only hard conflict |
| On call | 11 | Previous/next week, This week, Hand over, Release to pool, Resend email, Recent activity, Resend, Edit order | Teal avatar rings, navy Hand over, quiet text actions |
| Time sheet | 117 | Back to My day, history search/sort/pagination, refresh, New time sheet dialog, technician/week fields, seven day rows (work/leave, entry method, direct hours, start/finish AM/PM, lunch, notes), signature, on-call radios, Save draft, New sheet, Generate PDF, Sign and submit, Download, history actions | Standard fields; compact time geometry; amber Sign and submit; white secondary actions; the embedded form reflows into stacked day cards at mobile width, and history actions become a single vertical stack below 560px |
| Leave forms | 17 | Back to My day, leave type, dates, day editor, timed leave fields, reason, submit, status pills, detail/review actions | Semantic status pills; teal focus and row hover; filtered empty results use the shared informative empty state instead of an empty table |
| Labour payables | 79 | Week/date fields, 56 numeric hour cells, submit, weekly history, sort headers, export actions | Dense numeric grid; table header wash and teal sort |
| Vehicle checks | 15 | Back to My day, refresh, Manage vehicles, New vehicle check, history vehicle select, check form fields, matrix actions | Navy primary; consistent compact controls; existing red/amber/green status colours retained |
| Stock & assets | 24 visible + product tree | Start stock take, refresh, Export, Movement history, Stock settings, five metric tiles, flow filters (including Retired stock), search, Add product, Edit / delete catalogue manager, Custom move, Review supplied workbook, product/asset toggles, asset moves. Product rows expose Edit product and Delete product; retired rows expose Select, View / history and Delete, with Select all retired, Clear selection and Delete selected. Catalogue edits keep product IDs and linked assets; unused products can be removed with a required reason. Stocktakes exclude allocated, delivered and retired stock, and pick up catalogue edits/additions on a fresh count. | Metric tiles lift on hover; flow filters use teal selection and a labelled directional scroll strip when they exceed the viewport; product rows use a teal wash; destructive stock actions use the shared red danger treatment |
| Settings | 31 on Staff & vehicles | Six-section rail, Staff/vehicle and Dashboard tabs, Refresh, Add staff member, Add vehicle, search/filter, Edit, More actions, pagination, forms, save/delete, reminder controls | Rail items get a teal left inset; active top tab is navy with amber rule; table header wash; the settings rail becomes a keyboard-focusable, labelled directional scroll strip when it cannot fit |
| Shared resources | 12 | Search, Upload files, Folder, All files, view/size selects, Trash, Copy/Cut/Paste/Clear, file rows, Reset layout, divider, eight resize edges | Teal row inset; pale splitter with a small grip; resize handles tint teal |

## Control families

| Family | Examples | Shared treatment |
| --- | --- | --- |
| Primary | Finish day, Start stock take, Hand over, New vehicle check | Navy gradient, white text, stronger shadow |
| Accent | Book appointment, New quote, Finalise & save PDF, Sign and submit | Amber gradient, dark text, used only for create/book/confirm |
| Secondary | Refresh, Today, Add vehicle, Save draft, Generate PDF | White surface, strong border, hover lift |
| Quiet / text | On-call Resend, Recent activity, text links | Transparent, teal text, underline on hover |
| Danger | Delete selected, Delete draft, Delete quote, staff delete | White with red text, red-tinted hover |
| Icon-only | Search, pin, hide, more actions, previous/next, refresh, zoom | Square/round 28–34px controls with accessible labels |
| Tabs | Settings rail, Staff/Dashboard tabs, quote editor tabs | Navy/white active state, amber underline or teal inset |
| Filters / segmented | Quote filters, schedule weekday selection, AM/PM | Pills or compact segmented controls; selected state teal or navy |
| Status pills | Leave approved/pending/declined/cancelled | Semantic fills retained, 999px radius |
| Fields | Text, date, search, number, select, textarea | 36px, 9px radius, teal focus ring, shared select chevron |
| Check / radio | Vehicle checklist, schedule cancelled, on-call yes/no | Teal accent; 44px labels where the form is touch-oriented |
| Sort headers | History, reports, stock, settings | Transparent, teal hover, up/down triangles |
| Cards / rows | Module cards, My day jobs, stock metrics, office rows, on-call cards | 14px radius, resting shadow, hover lift |
| Dialogs | Schedule appointment, My day, vehicle, stock, office, settings, quote | 14px radius, blurred navy backdrop, short entrance |
| Drag / resize | Appointment cards, schedule selection, office divider, eight edges | Teal drag preview, teal selected ring, teal-tinted handles |
| Disclosure | Schedule checks, time-sheet help, reminder secondary rules | Pointer cursor, teal hover, rotating chevron |
| Empty state | Leave history, quote history, time-sheet history, reminders, stock and report collections | Dashed outline, teal icon tile, short navy title, one muted explanation, announced with `role="status"` |
| Scroll region | Wide tables, fleet history, settings rail, stock workflow filters | Thin teal scrollbar; keyboard focus and region label only while overflow exists; fade only toward remaining content |

## Responsive and state contracts

| Area | Desktop | Narrow / mobile | State rule |
| --- | --- | --- | --- |
| Portal header | 56px with inline module navigation | Module selector below 1340px; two-row 110px header below 660px | Keep the brand, account actions and current module visible without document overflow |
| Page heading actions | Right-aligned beside the title | Own full-width row at 900px; time-sheet history actions stack below 560px | Preserve the primary action and compact schedule density |
| Data tables | Table with visible header and actions | Reminder tables become labelled cards below 700px; other wide tables use contained horizontal scrolling | Never allow page-level overflow; apply directional fades and keyboard scroll regions only while a table actually overflows |
| Schedule blocks | Side-by-side overlap lanes | Same lanes at mobile width; the toolbar wraps to keep Book appointment visible | Saved start and duration never change to resolve an overlap; only approved leave is a hard conflict |
| Empty results | Shared empty state replaces the empty collection | Same state with tighter padding and icon tile | Explain what will appear and never leave an unexplained blank region |

## Arrow and icon map

| Icon | Where it appears | Interaction |
| --- | --- | --- |
| `chevron-left` / `chevron-right` | Day/week navigation, pagination | Nudges 2px in its direction on hover |
| `chevron-up` | Hide navigation | Collapses the header |
| `chevron-down` | Select fields, disclosures | Shared 12px select chevron; disclosure rotates 180° |
| `arrow-left` | Back to My day | Nudges left on hover |
| `arrow-right` | Recent activity, module links | Nudges right on hover |
| Up/down triangles | All sortable tables | Teal active arrow, quiet inactive arrow |
| `refresh-cw` | My day, vehicle dashboard, stock, schedule | Idle hover lift; spinning while syncing |
| `rotate-ccw` / `rotate-cw` | Schedule undo/redo | Standard secondary controls |
| `repeat` | Schedule hours view, On-call handover | Standard secondary controls |
| `plus` / `minus` | Schedule zoom | Compact zoom pair around the percentage reset |
| `search` | Schedule, stock, settings, office, quote search | Icon button or pill search field |
| `calendar` | My day, On-call This week, date fields | Teal hover and focus |
| `download` / `upload` | Stock export, shared resources | Standard secondary controls |
| `edit-2`, `more-horizontal`, `sliders` | Settings row actions, schedule order | Compact icon controls |
| `mail`, `users`, `truck`, `clock`, `clipboard`, `grid`, `tool`, `package`, `user-plus`, `folder-plus`, `copy`, `scissors`, `trash-2`, `alert-triangle`, `file-text` | Page-specific actions and status rows | 16–20px Feather outline, currentColor |

## Animation and motion map

| Motion | Where | Purpose |
| --- | --- | --- |
| `schedule-sync-spin` (existing) | Schedule sync refresh icon | Shows a live sync in progress |
| `td-dialog-in` (new) | All dialogs | Short opacity/scale/translate entrance |
| `td-fade-up` (new) | First paint of page content and quote dashboard | Soft orientation without delaying input |
| `td-sync-glow` (new) | Schedule sync button while syncing | Reinforces the spinning icon |
| `td-live-pulse` (new) | On-call activity dot | Quiet live indicator |
| `td-spin` (new) | Boot splash and every "Opening page…" / "Loading…" state | Teal ring spinner sized to the theme |
| Navigation underline | Header tabs | Amber rule scales from the centre |
| Card top rule | Module cards | Teal-to-amber rule expands on hover |
| Hover lift | Buttons, cards, stock metrics, appointment blocks | 1–3px lift with shadow increase |
| Press | Buttons | `scale(.985)` plus inset shadow |
| Arrow nudge | Directional icon buttons | 2px movement toward the destination |
| Disclosure rotation | Reminder/schedule/time-sheet summaries | 180° rotation when open |
| Drag states | Schedule appointments | Source fades, preview dashes, moving block lifts |
| Resize feedback | Office divider and resize edges | Pale teal tint and visible grip |

All non-essential motion is disabled under `prefers-reduced-motion: reduce`.

## Embedded workspaces

- `public/quote-builder.html` — body class `trident-quote`: navy toolbar with ghost
  actions, amber finalise, pill quote filters, navy editor tabs, shared fields,
  tables and line editors.
- `public/timesheet.html` — body class `trident-timesheet`: navy header, compact
  time controls, shared fields, white secondary actions and an amber submit action.
- Both documents load `/trident-ui-theme.css` after the base theme.

## Files changed for this pass

- `public/trident-ui-theme.css` — new shared interaction theme.
- `src/EmptyState.jsx` — shared informative empty-state component.
- `src/scrollRegions.js` — shared overflow measurement, labels and directional fades.
- `src/TechSchedule.jsx` and `src/scheduleMath.js` — side-by-side overlap lanes and the approved-leave-only conflict rule.
- `src/TechSchedule.css` and `src/scheduleWorkflow.css` — compact-lane and toolbar sizing support.
- `index.html` — loads the interaction theme after the base theme.
- `public/quote-builder.html` — loads the interaction theme last in the head.
- `public/timesheet.html` — loads the interaction theme after the time-entry styles.
- `THEME-RULE.md` — the rule future changes must follow.
- `outputs/UI-INTERACTION-MAP.md` — this inventory.

No business records, database values, API behaviour, credentials or online state
were changed.

## Verification

- Full crawl completed on all 12 screens and both embedded workspaces.
- Responsive sweep completed for all 12 modules at 1440, 1366, 1340, 1280,
  1200, 1100, 1024, 960, 807, 760, 700, 660, 650, 560 and 390px: 180 checks,
  zero document-level horizontal overflows.
- The embedded New time sheet history dialog was opened and closed without
  saving at 1440px and 390px; the quote editor and its Quote details/Calculate
  labour panels were also checked.
- The temporary overlap proof used an appointment, a note and manual travel at
  the same time. Three separate lanes were measured at 1440px and 390px. The
  proof records were then removed and the pre-proof local database restored.
- No browser console errors during the crawl.
- `npm run build` passed (117 modules); targeted ESLint passed.
- Repo-wide `npm run lint` still reports pre-existing errors from bundled copies
  under `.local-runtime`; those are not source files and were not modified.
