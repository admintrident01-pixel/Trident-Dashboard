# Trident interaction theme — “Deep Current”

Effective 14 November 2026. Every future UI change in this project must follow this
rule. The working implementation is `public/trident-ui-theme.css`; the older
`public/trident-theme.css` remains the layout/compatibility layer.

## Non-negotiable rules

- Use the shared tokens below. Do not add one-off button colours, radii, shadows,
  focus rings, hover lifts or animation timings in component CSS.
- Every interactive element must define hover, keyboard focus-visible, pressed and
  disabled states. Card-like buttons must keep their own padding and height.
- Use the hierarchy: primary (navy), accent (amber for create/book/confirm),
  secondary (white), quiet (transparent text/icon), danger (red text on white).
- Keep compact schedule controls compact. Standard controls are 34px high, dense
  schedule controls 32px, touch/mobile controls 44px. Inputs are 36px.
- Preserve all existing behaviour, labels, keyboard support, data and online state.
- Use the supplied Feather icons at 16–20px with `currentColor`; draw any missing
  icon in the same 24px, 2px rounded-outline style.
- Respect `prefers-reduced-motion`. Motion must explain a change, not decorate.
- The portal header gradient starts at the logo asset's own black (`#202020`, sampled
  from `public/trident-logo.png`) and holds across the logo before deepening through
  `#060c13` to `--td-ink` and `--td-navy`. Matching the asset exactly removes the
  rectangular seam; do not start at pure `#000`.

## Tokens

| Token | Value | Use |
| --- | --- | --- |
| `--td-ink` | `#0b2239` | Body text, darkest header stop |
| `--td-navy` | `#12395c` | Primary actions, headings, active tabs |
| `--td-navy-2` | `#1b4e78` | Primary gradient top, hover |
| `--td-navy-3` | `#245f8f` | Primary hover top |
| `--td-teal` | `#0e7c86` | Focus, selection, live state |
| `--td-teal-deep` | `#0a5c66` | Teal text and links |
| `--td-teal-soft` | `#e8f4f4` | Selected rows, soft highlights |
| `--td-teal-line` | `#9fcdd1` | Selected/hover borders |
| `--td-amber` | `#e08a34` | Create/book/confirm accent |
| `--td-amber-2` | `#f2a64e` | Accent gradient top |
| `--td-amber-soft` | `#fdf3e5` | Pending/warning surfaces |
| `--td-bg` | `#eef3f8` | App background |
| `--td-surface` | `#ffffff` | Cards, fields, dialogs |
| `--td-surface-2` | `#f6f9fc` | Field hover, secondary surfaces |
| `--td-surface-3` | `#edf3f9` | Table headers, tab tracks |
| `--td-line` | `#d3dfea` | Dividers and resting borders |
| `--td-line-strong` | `#aec2d5` | Control borders |
| `--td-muted` | `#5c7187` | Secondary text |
| `--td-danger` | `#b42318` | Destructive actions |
| `--td-success` | `#1d7a46` | Success/live state |

Geometry: `7px` compact, `9px` standard, `14px` cards/dialogs, `999px` pills.

Elevation: `--td-shadow-1` resting, `--td-shadow-2` hover, `--td-shadow-3` dialog.

Motion: `140ms` colour/press, `220ms` transform/dialog, ease
`cubic-bezier(.2,.75,.3,1)`.

## Component rules

### Buttons

- Base: white surface, `1px` strong line, `9px` radius, 34px high, navy text,
  `--td-shadow-1`.
- Hover: `surface-2`, teal-leaning border, `--td-shadow-2`, `translateY(-1px)`.
- Pressed: no lift, `scale(.985)`, inset shadow.
- Focus-visible: `2px` solid teal, `2px` offset, `--td-ring`. On the dark portal
  header, use the amber focus ring so it stays visible.
- Disabled: 55% opacity, `not-allowed`, no transform or shadow.
- Primary: navy gradient, white text. Accent: amber gradient, dark text. Danger:
  white with red text, red-tinted hover. Quiet: transparent, text only.

### Inputs, selects and textareas

- `36px` minimum height, `9px` radius, `#c8d7e6` border, white surface.
- Hover border `#9fb9ce`; focus border teal plus `--td-ring`; disabled grey.
- Selects use the shared 12px chevron; search fields are pill-shaped.
- Checkbox/radio use `accent-color: var(--td-teal)`.
- Tiny time controls (`AM`/`PM`, digit fields) keep their compact 18/38px geometry.

### Tabs, filters and pills

- Tab tracks use `surface-3`; inactive tabs are quiet; active tabs are navy with an
  amber bottom inset, or a white rail item with a teal left inset.
- Filter buttons are pills. Selected filters are navy with an amber underline inset.
- Status pills keep their semantic green/amber/red/grey fills and use 999px radius.

### Tables and sorting

- Header cells use `surface-3` with navy text.
- Sort headers are transparent and quiet. Hover turns them teal. The active
  triangular arrow uses teal; both triangles remain visible.
- Row hover uses a very light teal wash.
- Below `700px`, reminder tables become stacked cards with labelled values and a
  full-width emailable action. Keep the four sort controls above the cards and do
  not reintroduce a clipped five-column table.

### Empty states

- Use the shared `EmptyState` component and `.td-empty-state` treatment for an
  empty collection, list or filter result. Do not leave a bare table shell or a
  sentence fragment where a complete empty state belongs.
- Keep the state informative: one Feather icon in a soft-teal tile, a short navy
  title, and one muted line explaining what will appear or what to do next.
- The wrapper exposes `role="status"` so the state is announced without stealing
  focus. Use the smallest icon and padding that still preserves the hierarchy.

### Responsive shell and action bars

- The desktop portal header is 56px high. The logo sits on a white tile so the
  asset's black background never creates a seam against the dark header.
- Below 1340px, replace the full desktop navigation with the labelled module
  selector. Below 660px, use the deliberate two-row 110px header with the brand,
  account actions and a full-width module selector. Do not compress the nav back
  into an unreadable strip.
- The module selector opens as a two-column white menu with 44px touch rows,
  clear active and focus states, and a bounded height. Its chevron rotates when
  open.
- Page-level action groups stay beside the heading while space allows. At 900px
  they move to their own full-width row; at 560px the time-sheet history actions
  become a single vertical stack. Keep the primary action visible and do not
  introduce document-level horizontal overflow.

### Cards, rows and schedule blocks

- Cards use `14px` radius, resting shadow, and a 2–3px hover lift.
- Clickable rows use a teal inset bar on hover/focus, not a full colour fill.
- Booking blocks keep their status fills and gain a `7px` radius, a resting
  shadow, and the shared card-hover effect: a quick `140ms`, `2px` vertical zoom
  at both the top and bottom edges, no tilt or upward shift, diagonal light
  sweep, inset top light, soft inner depth and a teal halo. Paint the surface,
  border and sweep on a pseudo-layer so the card moves without transforming or
  blurring its text. Keep a teal selected ring and clear drag/drop states.
- On hover or keyboard focus, every block except travel expands in place after
  `--td-schedule-expand-delay` (`90ms`) over
  `--td-schedule-expand-time` (`260ms`) using
  `--td-schedule-expand-ease` (`var(--td-ease)`). The card measures its own
  content and grows only enough to fit it — there is no fixed expanded height.
  `--td-schedule-expand-max-height` (`340px`) is a safety cap; longer content
  scrolls inside the card. A block never shrinks below its scheduled height.
  Cards narrower than `--td-schedule-expand-width-threshold` (`355px`) also grow
  horizontally to `--td-schedule-expand-width` (`355px`) on
  hover/focus, using the same delay and timing. The expanded card stays inside
  the visible schedule viewport and may open leftward when there is not enough
  room on the right.
  Expanded cards reveal address, booking tags, total duration and type, notes and
  team in the same surface instead of a browser tooltip or floating detail
  overlay. Drag-source blocks stay compact. The optional
  `--td-schedule-expand-scale` (`1`) adds a subtle zoom; keep it at `1` for
  sharp text. Expanded cards rise to `--td-schedule-expand-z` (`8`).
- Keep the booking time/client name and address on one heading row. Place the
  address immediately after the client name, never stretched to the card's far
  edge. Truncate it safely when space is tight. The address must never move to a
  separate line below the client name, including while the card is expanded.
- Paint the booking status rail, card fill and selected ring on that same
  expanding surface, so the rail and selection edge zoom with the card and the
  ring sits flush against the card edge without an inset gap.
- Widen the status rail by the same `2px` during the hover/focus zoom so its
  movement remains legible against the card edge, then return it to `18px` at
  rest and under reduced-motion preferences.
- Position block-select checkboxes at the vertical centre of a 15-minute block
  and keep that fixed top offset for every longer duration.
- Travel blocks stay completely flat in every interaction state: no tilt, lift,
  shadow, glow, filter or internal gradient. Leave, lunch and note blocks keep
  their existing flat fills but expand in place like other non-travel blocks.
- Appointments, appointment-type notes, recurring notes, lunch and manual or
  saved travel may overlap. Render coincident blocks side by side in as many
  lanes as that overlap group needs, without changing any saved start time or
  duration. Touching blocks remain full width. Do not stack cards over one
  another or silently hide one block.
- Approved leave is the only hard schedule conflict. Pending leave may be shown
  beneath an appointment, note or travel block and does not block scheduling.
  Automatic travel remains limited to a real gap; manual travel may overlap and
  is flagged only when it exceeds the gap, crosses approved leave or leaves the
  day bounds.
- Resize handles turn teal on hover; the office splitter uses a pale tint plus a
  small grip, never a full-height saturated stripe.

### Data-region scrolling

- Run `enhanceScrollRegions()` from the shared app shell so overflowing
  `.table-scroll`, `.fleet-scroll`, `.history-table-wrap`, `.settings-tabs` and
  `.stock-filter-strip` regions are discoverable without adding permanent
  clutter.
- Only while a region can actually scroll, add `tabindex="0"`, a useful region
  label, the shared focus ring and the directional classes
  `.is-scroll-start` / `.is-scroll-end`. Clear those attributes and classes when
  the region fits again.
- Directional edge fades show the direction that still contains content. Use the
  theme teal-tinted thin scrollbar and keep overscroll contained. Never use a
  permanent fade that implies content when there is none.

### Dialogs and motion

- Dialogs use `14px` radius, strong shadow, blurred navy backdrop, and a short
  `td-dialog-in` entrance.
- First paint of a page uses `td-fade-up` (opacity/translate only). Live sync uses
  the existing spin plus `td-sync-glow`; live activity dots use `td-live-pulse`.
- Arrow buttons nudge 2px toward their direction on hover. Disclosure chevrons
  rotate 180 degrees when open.
- All of the above is disabled under `prefers-reduced-motion`.

### Loading

- The first paint shows the `.td-boot` splash: a 30px teal ring on the app
  background tint with "Loading Trident…". It fades out as soon as React mounts.
- Every in-flight message uses `.module-loading`, which pairs the same 16px teal
  spinner ring with the existing status text. Never show a bare "Loading…".
- Keep spinners on `td-spin` (720ms linear); do not invent skeleton colours or a
  second accent for loading.

## Ownership and review

- Add reusable visual rules to `public/trident-ui-theme.css`; component CSS should
  describe structure and layout only.
- Keep the stylesheet linked after every base stylesheet in `index.html`,
  `public/quote-builder.html` and `public/timesheet.html` (`trident-theme.css`,
  `timesheet-form.css`, `time-entry.css`). Base CSS owns layout and geometry; it
  must consume the `--td-*` tokens, never hard-code a colour that the theme would
  then have to fight.
- Before release, review the full interaction map in
  `outputs/UI-INTERACTION-MAP.md`, test keyboard focus on every screen, verify
  mobile layouts at 390px, and confirm no business data was changed.
