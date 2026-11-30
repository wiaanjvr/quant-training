# QUANTUM: Visual Direction and Design System

**Identity:** Lamplight Ledger
**Read with:** [Game design](01-game-design.md) · [First playable](10-first-playable.md)

## 1. Direction

After hours at a private bank. The trading day is over, the floor is dark, and the only light comes from desk lamps and the monitors of whoever is still working. Surfaces are deep ink, text is the cream of good paper, and the one metal in the room is brass: door plaques, lamp stems, the hairline rule under a heading.

References, in words rather than images:

- An engraved share certificate: fine rules, corner ornaments, small capitals, generous margins.
- A bound ledger: ruled columns, figures aligned on the decimal point.
- A banker's lamp on a dark desk: a pool of warm light with a soft edge, everything else receding.
- An architect's model at night: simple solid forms, lit from within.
- A research terminal used by someone who chose their own colours.

What it is not: a SaaS dashboard with cards and gradients, a neon cyberpunk terminal, a pastel learning app, or anything with glowing brains, robots or circuit patterns.

The identity has to hold two registers at once. The **terminal** register (dense, precise, monospaced, quiet) carries the work. The **game** register (warm light, characters, objects that appear, a seal stamped on mastered work) carries the reward. Brass is the bridge between them.

## 2. Colour

### 2.1 Tokens

| Token | Hex | Use |
|---|---|---|
| ink-900 | `#0B0E13` | page background |
| ink-800 | `#11151C` | panels |
| ink-700 | `#182029` | raised surfaces |
| ink-600 | `#232D39` | borders, rules |
| paper | `#E9E3D5` | primary text |
| paper-dim | `#A5ADB8` | secondary text |
| paper-faint | `#6E7885` | tertiary text |
| brass | `#C9A45C` | primary accent, progress, XP |
| brass-bright | `#E6C680` | highlights |
| verdigris | `#4FA89A` | success, data |
| claret | `#C4574E` | errors, losses |
| amber | `#D9903D` | warnings |

Track colours: A `#6C9BD2`, B `#B58BD6`, C `#C9A45C`, D `#4FA89A`, E `#D97B66`, F `#8FA3B8`.

### 2.2 Usage rules

- **Ink does the work.** At least 85% of any screen is ink-900, ink-800 and ink-700. Depth is expressed by stepping up one ink level, never by drop shadows on panels.
- **Brass is scarce.** It marks the one primary action on a screen, progress, XP, mastery and the player's own result on a chart. If more than about 5% of a screen is brass, something is over-emphasised.
- **One accent per environment.** Inside the workstation the track colour replaces brass for structural accents (active tab, stage stepper, first chart series). Brass keeps its meanings (primary action, XP, mastery) everywhere.
- **Semantic colours are reserved.** Verdigris means passed or gain, claret means failed or loss, amber means caution. They are never decorative. Track D shares the verdigris hue, so inside ML screens a passed state always carries its icon and word (section 9).
- **No pure white and no pure black** anywhere, including charts and the editor.
- **No gradients** on surfaces, with two exceptions: lamp pools in the world, and the area under an equity curve at 12% opacity.

### 2.3 Contrast

Ratios computed with the WCAG 2 formula, rounded.

| Foreground | On ink-900 | On ink-800 | Guidance |
|---|---|---|---|
| paper | 15.1 | 14.3 | All text sizes |
| paper-dim | 8.5 | 8.1 | All text sizes |
| paper-faint | 4.3 | 4.1 | Below 4.5: captions, placeholders and disabled states only. Never the only carrier of information needed to act. |
| brass | 8.2 | 7.8 | All text sizes |
| brass-bright | 11.7 | 11.1 | All text sizes |
| verdigris | 6.8 | 6.4 | All text sizes |
| amber | 7.4 | 7.0 | All text sizes |
| claret | 4.4 | 4.2 | Icons, borders and text at 16px semibold or larger. Error body text is set in paper beside a claret marker. |
| Track colours | 6.4 or more | 6.1 or more | All text sizes |

## 3. Typography

| Family | Role | Why |
|---|---|---|
| **Fraunces** | Display: titles, names, ticket subjects, plaques | A soft, characterful serif that reads as engraved rather than corporate |
| **IBM Plex Sans** | Interface and lesson prose | Neutral, legible at small sizes, sits well beside a monospace |
| **JetBrains Mono** | Code, console, figures, tables | Comfortable for hours; unambiguous `0O 1lI`; tabular by nature |

Fonts are bundled locally so the game looks the same offline.

| Style | Family | Size / line height | Weight | Use |
|---|---|---|---|---|
| display-xl | Fraunces | 44 / 48 | 500 | Title screen, stage sign-off |
| display-l | Fraunces | 30 / 36 | 500 | Screen titles, lesson titles |
| display-m | Fraunces | 22 / 28 | 500 | Ticket subjects, speaker names, module names |
| display-s | Fraunces | 18 / 24 | 500 | Panel headings |
| prose | IBM Plex Sans | 16 / 26 | 400 | Lesson text. Maximum line length 72 characters. |
| body | IBM Plex Sans | 14 / 22 | 400 | Interface text |
| label | IBM Plex Sans | 11 / 16 | 600 | Uppercase, letter-spacing 0.12em: section labels, table headers, status chips |
| code | JetBrains Mono | 14 / 22 | 400 | Editor and console (adjustable 12 to 18) |
| data | JetBrains Mono | 13 / 20 | 400 | Tables, variable inspector, chart ticks; tabular figures |

Rules: Fraunces is never used below 18px or for running text. Numbers that will be compared are always in JetBrains Mono and right-aligned or aligned on the decimal point. Italic Fraunces is reserved for a colleague's spoken words in ticket cards.

## 4. Space, shape and depth

| Property | Values |
|---|---|
| Spacing scale | 4, 8, 12, 16, 24, 32, 48, 64 px |
| Radius | 2px for controls and chips, 4px for panels and overlays, 0 for tables and rules. Nothing is pill-shaped except the XP bar. |
| Borders | 1px ink-600. Emphasis is a 1px brass hairline at 60% opacity, never a thicker border. |
| Depth | Panels: border and a 1px inner top highlight at 4% paper. Overlays above the world: `0 12px 40px rgba(0,0,0,0.5)` and a 60% ink-900 scrim. |
| Density | Workstation is dense (8 and 12px rhythm). Dialogue, tickets and title screens are spacious (24 and 32px). |

## 5. Motifs

Four motifs carry the identity. Each has one job; none is used as wallpaper.

| Motif | Form | Where |
|---|---|---|
| **Brass hairline** | 1px rule, brass at 60%, often ending 24px short of the panel edge | Under screen titles, above primary actions, around the active ticket |
| **Ledger rules** | 1px ink-600 horizontal rules at the line height; a faint vertical margin rule | Tables, the work queue, the console gutter, lesson prose margins |
| **Engraved corner ticks** | Two 10px brass strokes meeting at each corner of a frame, 1px, inset 6px | Ticket cards, the dialogue box, plaques, the mastery seal. Signals "this is a document of the firm". |
| **Small-caps labels** | The `label` style | Every section header, chip and column heading |

The **mastery seal** is the single ornamental element: a circular brass stamp with the lesson id in Fraunces and a ring of fine ticks, pressed onto a ticket when its lesson is mastered.

## 6. Components

| Component | Specification |
|---|---|
| **Panel** | ink-800, 1px ink-600 border, 4px radius, 16px padding. Header in display-s or label with a ledger rule beneath. Raised state is ink-700. |
| **Button, primary** | Brass fill, ink-900 text, body 600, 2px radius, height 36. Hover brass-bright; pressed brass at 85%. At most one per view (Run or Submit, not both: Submit is primary, Run is secondary). |
| **Button, secondary** | Transparent, 1px ink-600 border, paper text. Hover border paper-dim. |
| **Button, quiet** | Text only, paper-dim; hover paper. For low-stakes actions such as "Reset code". |
| **Button, destructive** | Secondary with claret border and text; always confirms. |
| **Tabs** | Label style. Active tab: paper text with a 2px underline in the environment accent. Inactive: paper-dim. A count badge (failed checks, new hints) is a 2px-radius chip. |
| **Stage stepper** | Five nodes joined by a hairline: Understand, Explore, Implement, Apply, Master. States: locked (ink-600 ring, lock glyph), available (accent ring), current (accent fill, label in paper), complete (verdigris tick), mastered (brass seal on Master). Always shows the stage name, never the icon alone. |
| **Ticket card** | ink-800 with corner ticks. Label row: "FROM" and the colleague's name with their colour dot. Subject in display-m. Business reason in body, the colleague's words in italic. Footer: stage stepper in miniature and a status chip (New, In progress, Delivered, Mastered). |
| **Check result row** | One line: status icon and word (Passed, Failed, Hidden passed, Hidden failed, Not run), the check title, a category chip. Failed rows expand to show call, expected and actual in data style; hidden rows expand to concept feedback only. A 2px left border in verdigris or claret. |
| **Hint ladder** | Five rungs listed vertically, each with its level name ("Nudge", "Technique", "Approach", "Pseudocode", "Partial code"). Revealed rungs show text; the next rung shows its XP cost and a reveal button; later rungs are locked. On Master, rungs 4 and 5 read "Not available on Master". The solution reveal sits below, disabled with a reason until eligible. |
| **Error tutor card** | Raw traceback above in code style. Below, three labelled parts: What happened, The idea behind it, Where to look. Claret left border, paper text. |
| **Code review note** | A margin note in Tobias's colour with a line reference; body text in prose style at 14px. |
| **Toast** | Top right, ink-700, corner ticks, 320px wide. One line of body text and an optional label. Types: XP (brass), capability installed (brass with object icon), favour due (colleague colour), save (quiet). Stays 4 seconds; stacked, at most three. |
| **Dialogue box** | Bottom of the world view, 720px maximum, ink-800 at 96% with corner ticks. Speaker name in display-m with their colour dot, role in label style, text in prose style. "E to continue" prompt bottom right. |
| **HUD** | Top left: firm name in label style, rank in display-s, XP bar (4px, brass on ink-600) with figures in data style. Top right: work queue, skill tree, firm and menu buttons, each with its key hint. Bottom centre: the interaction prompt ("E  Talk to Dev"). The HUD never covers the player. |
| **Plaque** | Brass plate with corner ticks, text in Fraunces small capitals. Used on sealed doors in the world and as the header of locked modules in the skill tree. |
| **Skill tree node** | A module tile: track letter and colour bar, module name, a mastery ring (lessons mastered out of total), and markers for weak concepts and reviews due. Locked tiles are ink-800 with paper-faint text and a lock glyph; edges are hairlines that turn brass when the prerequisite is mastered. |
| **Quiz card** | Prompt in prose style, optional code block, options as secondary buttons that lock on answer. Explanation appears beneath after answering, right or wrong. |

## 7. Seven environments, one system

The layout, type, components and semantic colours never change. An environment changes exactly three things: the structural accent, a backdrop motif drawn at 3 to 5% opacity behind the workstation's brief pane and header, and chart styling.

| Environment | Used for | Accent | Backdrop motif | Chart styling |
|---|---|---|---|---|
| **Physical firm** | The office floor, dialogue, tickets, Firm panel | Brass, with lamplight | None in UI; the world itself | None |
| **Programming** | Track A | `#6C9BD2` | Graph-paper grid, 24px | Minimal: step and bar charts, sharp joins |
| **Data analysis** | Track B, and data challenges | `#B58BD6` | Ledger columns with decimal tab stops | Distributions and scatter plots with marginal rugs; reference lines in paper-faint |
| **Financial markets** | Track C | `#C9A45C` | Guilloche: fine interlaced curves as on a share certificate | Line charts with a right-hand price axis, drawdown shading in claret at 12%, log scale available |
| **ML experiments** | Track D | `#4FA89A` | Contour lines of a loss surface | Train and validation series always paired; a vertical rule marks the train and test boundary |
| **AI research** | Track E | `#D97B66` | A sparse lattice of points joined by hairlines | Trace timelines, token and latency bars, retrieval rank plots |
| **Cloud infrastructure** | Track F | `#8FA3B8` | Blueprint: dashed construction lines and dimension ticks | Architecture diagrams in blueprint line style; cost and latency as stepped series |

The world view is the seventh environment and the only one with atmosphere: light, shadow and movement.

## 8. World art direction

- **Technique.** Procedural vector art drawn in Phaser at run time. No bitmap assets. A 3/4 top-down view: furniture shows a top face and a darker front face; walls have thickness and a lit top edge.
- **Form.** Simple solids with rounded corners, like pieces of an architect's model. Detail comes from light, not texture. Floors carry a faint parquet or carpet pattern at low contrast.
- **Light.** The floor is dark. Each lamp casts a warm radial pool (additive, soft edge, low alpha). Monitors cast a cool glow tinted by what is on them. Objects sit on soft contact shadows. A slight vignette holds the frame.
- **Characters.** Small rounded figures with a head and shoulders, one identifying colour each (from `cast` in `meta.yaml`), a contact shadow, and a two-frame bob when walking. Names appear in label style when near. A colleague with work for you carries a small brass marker; a favour carries a marker in their own colour.
- **Sealed rooms.** Nearly black: outlines of furniture under dust sheets, no lamps, a closed door with a brass plaque that catches the atrium light. The contrast between lit and sealed rooms is the map of the game.
- **Growth.** A new capability object arrives with its own light source switching on. Rooms open with their lamps coming up in sequence.
- **Palette discipline.** The world uses only system colours and their darker tints. Wood is brass darkened; fabric is ink lightened.

## 9. Charts

Charts teach, so their rules are strict.

- Transparent background on ink-800. Horizontal gridlines only, 1px ink-600. No chart border.
- Axis text in data style, paper-dim. Units are always stated in the axis title ("Return, % per year"), never implied.
- First series takes the environment accent. Further series use the remaining track colours in a fixed order. More than six series becomes small multiples.
- Brass is reserved for the player's own result or the benchmark they are being compared against.
- Gains and losses use verdigris and claret, and always a second cue: a sign, an arrow or position relative to a zero line.
- Bars start at zero. Truncated axes are marked with a break.
- Line weight 1.5px; markers only where points are sparse. No smoothing that invents data.
- Numbers: returns to one decimal place in percent, spreads in basis points, currency with thousands separators and the currency code.
- Interactive Plotly charts and widgets share one template. Figures produced by the player's own matplotlib code should use a matching style sheet shipped in the sandbox, so that the player's charts look like they belong (target: Milestone 2).

## 10. Motion

Motion explains a change of state or rewards an achievement. It never decorates and never delays.

| Class | Duration | Use |
|---|---|---|
| Micro | 120 ms | Hover, press, focus |
| Standard | 200 ms | Tabs, hint reveal, row expand |
| Large | 320 ms | Workstation open and close, stage change, overlays |
| Ceremonial | 600 to 900 ms | Mastery seal, capability installed, room opening |

Easing: `cubic-bezier(0.2, 0.8, 0.2, 1)` for entrances and changes, `cubic-bezier(0.4, 0, 1, 1)` for exits. No bounce, no overshoot, no springs.

| Animates | Must not animate |
|---|---|
| Check rows resolving in sequence (40 ms stagger) | The editor's text area |
| XP bar filling | Console output (it appears at once) |
| The mastery seal pressing onto a ticket | Anything while the player is typing |
| A lamp switching on when a capability is installed | Workstation layout (no shifts when results arrive) |
| Dialogue text typing out (skippable) | Anything in a loop to attract attention |
| Camera easing after the player | Charts on every re-run (only on first draw) |

No animation blocks input for more than 400 ms; ceremonial animations can be skipped with any key. With `prefers-reduced-motion`, all transitions become 120 ms cross-fades, dialogue appears whole and the camera snaps.

## 11. Editor comfort

The player will spend most of their time here. Comfort over hours takes priority over visual interest.

- JetBrains Mono, 14px default, adjustable from 12 to 18. Line height 1.6. Ligatures off.
- Background ink-800, text paper. Current line ink-700. Selection brass at 18% alpha. Cursor brass.
- Syntax colours are few and muted: keywords `#6C9BD2`, strings verdigris, numbers brass-bright, function names paper, operators paper-dim. **Comments are paper-dim italic, not paper-faint**, because starter-code comments carry instructions.
- Errors are a claret wavy underline and a gutter marker, never a filled background.
- No minimap. Line numbers in paper-faint. Indentation guides in ink-600. Soft wrap off; horizontal scroll only when needed.
- The editor keeps focus after Run and Submit. Results arriving never move or resize it.
- The pane widths are adjustable and remembered per profile.
- Autosave is indicated by a quiet "Saved" in label style that fades; there are no modal confirmations while coding.
- The console uses the same font and size as the editor, so output lines up with code.

## 12. Accessibility

| Area | Rule |
|---|---|
| Contrast | Body text at least 7:1 (paper, paper-dim). No essential text in paper-faint or small claret (section 2.3). |
| Never colour alone | Passed and failed carry an icon and the word. Gains and losses carry a sign. Tracks carry their letter. Locked items carry a lock glyph and a stated reason. Weak concepts carry a marker and the text "Needs revision". |
| Keyboard | Every interface action is reachable by keyboard. Focus is a 2px brass-bright ring with 2px offset, always visible. Esc closes the topmost overlay. Game keys are inactive while the editor has focus; the editor's own toggle releases Tab so focus can leave it. |
| Motion | `prefers-reduced-motion` is honoured (section 10). Nothing flashes. |
| Text size | Interface scale 90 to 130%; editor font size independent of it. |
| World | Movement keys are rebindable (Milestone 2). A staff directory that walks the player to a colleague is planned for Milestone 2, so that the world is never a barrier to the work. |
| Language | British spelling; plain sentences; error explanations avoid jargon that the lesson has not introduced. |
