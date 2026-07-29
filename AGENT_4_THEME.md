# AGENT 4 — THE WEB AND THE LOOK

Read `AGENT_0_CONTRACT.md` first. You own `frontend/components/web/`, `frontend/components/ui/`, `frontend/styles/`, and `tailwind.config.ts`.

You do not touch `frontend/app/` or `frontend/lib/` — agent 3 owns structure and data. You own every colour, font, border and pixel, plus the timetable grid itself, which is the centrepiece of the product.

---

## The design brief

The reference is **cheap Silver Age comic newsprint** — Ben-Day halftone dots, hard black panel rules, and the slight colour-plate misregistration you get from a fast four-colour press. It is not a superhero pastiche and it is not glossy. Think of a printed page that has yellowed a bit.

Do not build a dark-mode neon UI, and do not build a soft SaaS dashboard with rounded corners and blurred shadows. The whole point is that this looks like nothing else in the room.

**Use no Marvel artwork, logos, characters, costumes, or trademarked phrases anywhere.** The spider motif here is a web — geometric radial lines and connecting threads — which is public domain geometry and reads instantly without borrowing anyone's IP.

### Tokens

```css
--ink:        #14110F;   /* borders, body text — warm black, never #000 */
--newsprint:  #EDE6D6;   /* page background — aged pulp, yellower than cream */
--paper-2:    #E0D7C3;   /* card fill */
--web-red:    #B31E28;   /* primary — printed brick red, not fire-engine */
--web-blue:   #1D3F8C;   /* secondary — deep printed cobalt */
--tangle:     #E8A317;   /* violations, warnings — the CMYK yellow plate */
```

Type — load from Google Fonts in `layout.tsx` (coordinate with agent 3, it's their file, put the request in `NOTES.md`):

- **Anton** — display. Uppercase, `letter-spacing: -0.01em`. Headers and caption boxes only, never body.
- **Inter** — body. Weights 400 and 500 only.
- **IBM Plex Mono** — every number, ID, time, and grid cell. Mono is not decorative here; timetable columns must align vertically or the grid is unreadable.

### The signature: misregistration

Every panel is a hard-bordered rectangle with a 3px offset colour ghost behind it. No blur. No gradient. No `box-shadow` with a blur radius anywhere in this codebase.

```css
.panel   { background: var(--paper-2); border: 2px solid var(--ink);
           box-shadow: 3px 3px 0 var(--web-red); }
.panel--b { box-shadow: 3px 3px 0 var(--web-blue); }
```

Alternate red and blue ghosts across the layout. Border radius is `0` everywhere except buttons, which get `2px`.

### Halftone

One reusable CSS class, applied sparingly — the page background and the header only, never behind text-dense areas:

```css
.halftone { background-image: radial-gradient(var(--ink) 1px, transparent 1px);
            background-size: 6px 6px; opacity: 0.10; }
```

### Caption boxes

Section headers are comic caption boxes: `--tangle` fill, 2px `--ink` border, Anton uppercase in `--ink`, slight negative rotation (`transform: rotate(-1deg)`), overlapping the top-left corner of the panel they label. This is the one place you may break the grid alignment, and it should look deliberately off.

---

## THE WEB — the timetable grid

`components/web/TheWeb.tsx`. Props: `{ plan, problem, selectedSection, hoveredCourse, onHover, onMove }`.

Layout: rows are days (Mon–Fri), columns are periods 0–7. Header row in Anton uppercase, day labels in the left gutter. Period 4 gets a subtly different background so the lunch slot is visible even when empty.

Each **thread** (a scheduled class) is a cell block:

```
┌──────────────┐
│ CS201        │  course code, Anton, 13px
│ Dr Rao · R2  │  faculty · room, mono, 10px
└──────────────┘
```

Colour threads by course kind: lectures `--web-blue`, labs `--web-red`, both as a 2px border with a `--paper-2` fill and dark text. Never white text on a saturated fill at this size — it disappears on a projector.

A lab has `duration: 2` and must render as **one block spanning two columns**, not two adjacent blocks. Get this right early; retrofitting spans into a grid is painful.

A thread involved in a violation gets a `--tangle` border and a small dot marker in the corner.

### The signature interaction

**On hover, shoot web-lines from the hovered thread to every related cell.** Same faculty, same section, same room. Thin `--ink` lines at 0.5px, drawn in an absolutely positioned SVG overlay sized to the grid.

This is the one bold thing in the app and the reason the theme is not decoration: it makes constraint linkage visible. Hovering a class instantly shows you everything that class is entangled with, which is exactly what a planner needs and exactly what a spider web looks like. Spend your effort here.

Implementation: measure cell positions with `getBoundingClientRect` on a ref map, or — much simpler — compute them arithmetically from the grid's fixed cell dimensions. Take the arithmetic route; you do not have time to debug layout measurement.

Wrap the effect in `@media (prefers-reduced-motion: no-preference)` if you animate the line draw. A 150ms `stroke-dashoffset` transition is enough. Do not add more motion than that.

### Drag to move

`react-dnd` and friends are too heavy for the time you have. Use HTML5 native drag events — `draggable`, `onDragStart`, `onDragOver`, `onDrop`. On drop, call `onMove(course_id, day, period, room_id)` and let agent 3 hit the API.

If a move returns conflicts, flash the thread border `--tangle` for 800ms and show the conflict detail in a small inline note under the grid. Do not use a modal or a toast library.

---

## UI kit

`components/ui/` — the primitives agent 3 imports by name. Keep it to exactly these, no more:

`Panel`, `CaptionBox`, `Button`, `Slider`, `Badge`, `StatNumber`

`Button` has one variant (`--web-red` fill, `--ink` border, white Anton uppercase text, 3px offset ghost that collapses to `1px` on `:active` so it visibly presses). `StatNumber` is a big IBM Plex Mono number with a small uppercase label under it.

---

## Definition of done

1. The page reads as a printed comic panel at a glance, on a projector, from three metres away
2. Zero blurred shadows, zero gradients, zero border-radius above 2px in the whole codebase
3. Every colour comes from a token; no hex literals outside `styles/tokens.css`
4. The grid renders agent 3's fixture plan correctly with labs spanning two columns
5. Hovering a thread draws web-lines to every related class
6. A thread can be dragged to an empty slot and fires `onMove`
7. Nothing breaks below 1280px — this is a demo on a laptop, do not spend time on mobile

Check point 1 with an actual screenshot and actually look at it. If it reads as a normal dashboard with red accents, you have not gone far enough — push the caption boxes, the misregistration, and the newsprint tone harder.
