---
name: OweNest
description: Shared-household expense splitting for Turkey; one honest balance per screen, settled by IBAN.
colors:
  ground: "#f5f6f8"
  surface: "#ffffff"
  surface-sunken: "#eef0f3"
  hairline: "#e1e4e9"
  ink: "#0c111c"
  ink-secondary: "#4b5466"
  ink-tertiary: "#5f6778"
  ledger-blue: "#3550dc"
  ledger-blue-deep: "#2a43c2"
  ledger-blue-ink: "#ffffff"
  brand-panel: "#2a43c2"
  brand-panel-ink: "#ffffff"
  brand-panel-ink-2: "#d5dcfb"
  ledger-blue-wash: "#ebeefd"
  owed-green: "#067a54"
  owed-green-wash: "#e3f5ec"
  owe-coral: "#bf2a2f"
  owe-coral-wash: "#fce9e9"
  caution-amber: "#a35400"
  caution-amber-wash: "#fff1dc"
  dark-ground: "#0b0e14"
  dark-surface: "#131720"
  dark-surface-sunken: "#1b2130"
  dark-hairline: "#262d3d"
  dark-ink: "#eef1f6"
  dark-ink-secondary: "#a9b1c1"
  dark-ink-tertiary: "#8a93a5"
  dark-ledger-blue: "#7b90ff"
  dark-ledger-blue-deep: "#95a6ff"
  dark-ledger-blue-ink: "#0b0e14"
  dark-brand-panel: "#17204a"
  dark-brand-panel-ink-2: "#b9c3ee"
  dark-ledger-blue-wash: "#1c2347"
  dark-owed-green: "#3ccb8b"
  dark-owed-green-wash: "#10291f"
  dark-owe-coral: "#ff7a7a"
  dark-owe-coral-wash: "#34181b"
  dark-caution-amber: "#f5a524"
  dark-caution-amber-wash: "#2d2210"
typography:
  display:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "-0.025em"
  title:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.55
  section:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.5
  body:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  body-input:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1.43
  caption:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1.4
  money:
    fontFamily: "Geist Variable, ui-sans-serif, system-ui, sans-serif"
    fontWeight: 600
    fontFeature: "\"tnum\" 1"
rounded:
  focus: "6px"
  sm: "8px"
  control: "12px"
  panel: "16px"
  sheet: "20px"
  pill: "9999px"
spacing:
  gutter-mobile: "16px"
  gutter-desktop: "40px"
  panel-pad: "16px"
  panel-pad-lg: "24px"
  row-y: "14px"
  section-gap: "32px"
  sidebar: "17rem"
components:
  button-primary:
    backgroundColor: "{colors.ledger-blue}"
    textColor: "{colors.ledger-blue-ink}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
    typography: "{typography.body}"
  button-primary-hover:
    backgroundColor: "{colors.ledger-blue-deep}"
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-secondary-hover:
    backgroundColor: "{colors.surface-sunken}"
  button-ghost:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-soft:
    backgroundColor: "{colors.ledger-blue-wash}"
    textColor: "{colors.ledger-blue}"
    rounded: "{rounded.control}"
    height: "44px"
  button-danger:
    backgroundColor: "{colors.owe-coral}"
    textColor: "{colors.surface}"
    rounded: "{rounded.control}"
    height: "44px"
  button-sm:
    rounded: "{rounded.sm}"
    padding: "0 12px"
    height: "36px"
  icon-button:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.control}"
    size: "44px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 14px"
    height: "44px"
    typography: "{typography.body-input}"
  segmented:
    backgroundColor: "{colors.surface-sunken}"
    rounded: "{rounded.control}"
    padding: "4px"
  segmented-option-active:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "36px"
  panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.panel}"
    padding: "{spacing.panel-pad}"
  tab-bar-item-active:
    textColor: "{colors.ledger-blue}"
    backgroundColor: "{colors.ledger-blue-wash}"
    rounded: "{rounded.pill}"
    height: "28px"
    width: "56px"
  sidebar-link:
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: "0 12px"
    height: "40px"
  sidebar-link-active:
    backgroundColor: "{colors.surface-sunken}"
    textColor: "{colors.ink}"
---

# Design System: OweNest

## Overview

**Creative North Star: "The Settled Ledger"**

OweNest is the category-standard expense splitter executed with more care. Every screen leads with one honest answer, your balance, then shows which group it comes from, then the exact transfer that settles it. The look is a quiet bank-grade ledger: a cool grey ground, white panels with hairline borders, near-black ink, and one deep blue that only ever means "act here" or "you are here". Colour beyond that blue is semantic money and nothing else: green is money owed to you, coral is money you owe.

Density is calm, not sparse. Panels group related rows with dividers instead of breaking content into many floating cards. Mobile and desktop are two distinct shells, not one layout stretched: the phone gets a bottom tab bar and bottom sheets, the desktop gets a 17rem sidebar that lists every group with its net, and side drawers. Both shells draw on the same tokens and components, and both have a full dark theme that follows the system or a manual toggle.

The world deliberately refuses the cheerful mint-and-orange splitter template and card soup.

**Key Characteristics:**
- One accent (deep blue) for action and selection; green and coral reserved for money direction.
- Geist Variable, self-hosted, with tabular figures on every amount.
- 12px controls, 16px panels, 20px sheet tops; hairline borders everywhere.
- Soft, low ambient shadows; flat-by-default panels lifted only one step.
- Distinct mobile shell (tab bar + sheets) and desktop shell (sidebar + drawers) over one overlay component.
- Full light and dark themes driven by the same token names.
- Turkish UI copy, sentence case, direct second person ("Alacağın", "Borcun", "Sen").

## Colors

A cool, near-neutral grey ledger with one deep blue accent and two strictly semantic money hues; every token has a dark-theme counterpart under the same CSS variable.

### Primary
- **Ledger Blue** (`--brand`): primary buttons, active tab, focus ring, caret, selected states, empty-state icon tiles. Hover deepens to **Ledger Blue Deep** (`--brand-hover`). Text on it is **Ledger Blue Ink** (`--brand-ink`, white in light, near-black in dark).
- **Brand Panel** (`--panel`, `--panel-ink`, `--panel-ink-2`): the deep blue band of the auth screens only (desktop left panel, mobile top band behind a rising form sheet). Deep navy in dark mode, never the bright dark-mode Ledger Blue. Not used inside the app.
- **Ledger Blue Wash** (`--brand-soft`): the tinted pill behind the active mobile tab, the soft button, input focus rings, text selection.

### Secondary (semantic money)
- **Owed Green** (`--pos`, wash `--pos-soft`): amounts others owe you, positive nets, success toasts, the "all settled" icon tile.
- **Owe Coral** (`--neg`, wash `--neg-soft`): amounts you owe, negative nets, the danger button, field errors, error toasts, and the 30%-alpha border on a transfer you must pay.

### Tertiary
- **Caution Amber** (`--warn`, wash `--warn-soft`): declared in both themes as the reserved warning tone; no shipped component consumes it yet.

### Neutral
- **Ground** (`--bg`): the page background behind everything; also the mobile sticky header fill.
- **Surface** (`--surface`): panels, sidebar, tab bar, sheets, drawers, inputs, toasts.
- **Surface Sunken** (`--surface-2`): hover and active row fills, segmented track, IBAN well, icon tiles, skeletons in the main column.
- **Hairline** (`--line`): every border and divider, scrollbar thumb, sheet grabber, and the skeleton bars in the desktop sidebar.
- **Ink** (`--ink`): headings, values, primary text.
- **Ink Secondary** (`--ink-2`): body copy, descriptions, field labels, inactive nav.
- **Ink Tertiary** (`--ink-3`): metadata, table headers, placeholders, quiet icons, inactive tabs.

### Named Rules
**The One Blue Rule.** Ledger Blue means "act" or "selected" (buttons, the mobile add button, text links, active tab, checked chips, focus). Its only non-interactive use is identity: the brand mark and the desktop sign-in brand panel. It never colours money.

**The Money Has Direction Rule.** Green appears only on money owed to you, coral only on money you owe. Zero is plain ink. A neutral amount never borrows either hue. Balances show no plus or minus sign: direction is carried by colour and a word together (borçlusun / alacaklısın, borcun / alacağın, borç / alacak), never by colour alone. Only ledger entries keep a sign.

## Typography

**Display Font:** Geist Variable (with ui-sans-serif, system-ui, sans-serif), self-hosted via @fontsource-variable/geist
**Body Font:** Geist Variable
**Label/Mono Font:** none distinct; figures switch to tabular numerals instead

**Character:** One neo-grotesk family across every role, carried by weight (400/500/600) and tight tracking on headings. Calm, precise and numerical rather than expressive.

### Hierarchy
- **Display** (600, 28px, 1.25, -0.025em): desktop page titles. Net balance heroes run larger at the same weight and tracking: 30px mobile / 36px desktop on the home summary, 32px in a group's balance panel. The desktop auth panel uses a one-off 34px headline.
- **Headline** (600, 22px, 1.25, -0.025em): mobile sticky page title.
- **Title** (600, 18px): overlay, sheet, drawer and confirm dialog titles.
- **Section** (600, 15px): headings above a list or a settings panel ("Grupların").
- **Body** (400, 15px, 1.5): row text, dialog body, toasts, table cells. Inputs use 16px so iOS never zooms.
- **Label** (500, 14px): field labels, secondary metadata, small buttons.
- **Caption** (500, 13px): desktop table headers, sidebar group heading, sidebar nets.

### Named Rules
**The Tabular Money Rule.** Every amount renders through the money component with tabular numerals and Turkish locale currency formatting. Body text keeps proportional figures (`tnum` off by default); tabular is opt-in per amount and IBAN.

**The Sentence Case Rule.** No uppercase labels, no letter-spaced eyebrows. Headings and labels are sentence case Turkish; the only widened tracking is the grouped IBAN.

## Layout

Two shells chosen at 1024px.

- **Mobile (< 1024px):** full-width content with a 16px side gutter, a sticky header on the ground colour (22px title, optional back chevron and up to two icon actions), and a fixed bottom tab bar on Surface (68px items, three tabs: Gruplar, Cüzdan, Profil) that respects the safe-area inset. Content pads its bottom to clear the bar. Overlays rise as bottom sheets. A mobile header holds only the screen's primary action (home: "Grup kur", 44px); a secondary action moves beside the section heading as a ghost button ("Koda katıl" on the "Grupların" row).
- **Desktop (>= 1024px):** a two-column grid with a 17rem sticky sidebar (brand, primary nav, the group list with each group's net in its money colour, profile and theme toggle pinned at the bottom) and a fluid main column with a 40px gutter. The page header aligns title and primary action on one baseline row. Lists become tables. Overlays slide in as right-side drawers (default 30rem wide).
- **Rhythm:** panels pad 16px (20px for summary cells, 24px on desktop settings panels); list rows are 14px vertical; sections are separated by 32px; settings sections pair a 16rem description column with the panel on desktop.
- **Content width:** settings and ledger cap at max-w-5xl/4xl on desktop; empty-state text caps at 24rem.

## Elevation & Depth

Hybrid, flat-leaning. Depth comes primarily from tonal layering (Ground → Surface → Surface Sunken) plus hairline borders; shadows are soft, low and ambient, never hard or offset as a graphic device.

### Shadow Vocabulary
- **Rest** (`--shadow-1`): panels, the primary button, the active segmented option. Barely-there lift that separates white from grey ground.
- **Float** (`--shadow-2`): sheets, drawers, confirm dialog, toasts, the auth preview card. Anything above the page plane.

In dark theme both shadows deepen to black at higher alpha; the tonal steps do most of the work.

### Named Rules
**The Two Shadows Rule.** There are exactly two elevations: resting on the page and floating above it. Do not invent a third.

## Shapes

Gently rounded, consistent by role: 8px for small controls and sidebar links, 12px for every standard control (buttons, inputs, selects, segmented track, icon buttons, toasts, icon tiles), 16px for panels, list containers, transfer cards and the confirm dialog, 20px for the top corners of mobile sheets, and full pills for avatars, the active-tab wash and the sheet grabber. Borders are always 1px Hairline; the focus ring is a 2px Ledger Blue outline offset 2px. Empty containers use a dashed hairline border. Avatars sit inside a 2px Surface ring; member stacks sit side by side with a 4px gap rather than overlapping.

## Components

### Buttons
Confident and quiet; a 0.98 press scale on every tappable control.
- **Shape:** 12px radius at 44px tall (md) and 52px (lg); 8px radius at 36px (sm).
- **Primary:** Ledger Blue fill, Ledger Blue Ink text, Rest shadow, 500 weight, 15px; hover deepens.
- **Secondary:** Surface fill, hairline border, Ink text; hover to Surface Sunken.
- **Ghost:** no fill, Ink Secondary text; hover fills Surface Sunken and darkens text.
- **Soft:** Ledger Blue Wash fill, Ledger Blue text.
- **Danger:** Owe Coral fill, Surface text (white in light, near-black in dark); hover fades to 90%.
- **Loading / Disabled:** a spinning Lucide loader replaces the leading icon; disabled drops to 50% opacity.
- **Icon button:** 44px square, 12px radius, Ink Secondary icon at 20px; label carried by aria-label and title.

### Mobile add button
On mobile, the screen's main create action (add expense, add ledger entry) is a fixed button bottom-right above the tab bar: 56px tall, 16px radius, Ledger Blue fill, 600 weight label with a leading icon, Float shadow, press scale.

### Chips
Selectable participant chips: 40px tall, 12px radius, hairline border, 15px text. Checked state turns the border Ledger Blue over a Ledger Blue Wash fill with blue text.

### Inputs / Fields
- **Style:** 44px, 12px radius, Surface fill, hairline border, 16px text, label above in 14px/500 Ink Secondary; optional suffix in Ink Tertiary.
- **Hover / Focus:** border darkens to Ink Tertiary on hover; focus turns the border Ledger Blue with a 3px Ledger Blue Wash ring.
- **Error:** Owe Coral border and coral help text beneath.
- **Select:** same box with a Lucide chevron at the right.

### Segmented control
A Surface Sunken track (12px radius, 4px padding) holding equal-width 36px options; the selected option becomes a Surface chip with the Rest shadow and Ink text. Used for binary and small-set choices (theme, kind, type).

### Panels and lists
- **Corner Style:** 16px.
- **Background:** Surface on Ground, 1px hairline border, Rest shadow.
- **Balance summary:** the first panel on home states the net as a sentence: a 14px Ink Secondary "Toplamda" label, then the unsigned net in its money colour at hero size followed by an 18-20px Ink Secondary verdict ("borçlusun", "alacaklısın", "ödeşmişsin"). "Alacakların" and "Borçların" follow as small untoned supporting figures (13px Ink Tertiary term, 15px/500 Ink value), beneath on mobile and right-aligned on desktop. One row per currency; a fully settled user sees a single green-tile sentence instead.
- **Internal:** rows divided by hairlines rather than separate cards; rows show a 44px Surface Sunken icon tile, a 16px/500 name, 14px Ink Tertiary meta, and a right-aligned unsigned money value in its direction colour with a 12px Ink Tertiary word beneath ("borcun", "alacağın", "ödeşmiş").
- **Desktop tables:** 13px Ink Tertiary headers, 15px cells, 20px cell padding, row hover to Surface Sunken; member cells show up to four 28px avatars 4px apart, then a "+n" count.

### Navigation
- **Mobile tab bar:** Surface bar with a top hairline, three icon-over-label tabs (12px/500). Active tab: Ledger Blue icon and label with a 56x28 pill wash behind the icon.
- **Desktop sidebar:** Surface column with a right hairline. Links are 40px (44px for groups), 8px radius, 15px; active link fills Surface Sunken in Ink. Group links carry a house or tent icon and, when not settled, an unsigned 13px net in its money colour over an 11px Ink Tertiary "alacak" or "borç". While loading, three Hairline skeleton bars stand in; on failure an inline "Gruplar yüklenemedi." line ends in a Ledger Blue "Tekrar dene" text link.

### Overlay (sheet / drawer)
One component, two forms. On mobile it is a bottom sheet (20px top radius, grabber, max 92dvh, rises over 280ms with an expo ease-out). On desktop it is a full-height right drawer with a left hairline, sliding 40px in over 260ms. Header holds an 18px title, optional description and a 40px close button; an optional footer sits above a hairline and respects the safe area. Backdrop is black at 40%. Closing fades and nudges 24px over 150ms.

### Confirm dialog and toasts
- **Confirm:** centred 26rem dialog, 16px radius, Float shadow; secondary "Vazgeç" plus primary or danger action, stacked on mobile.
- **Toast:** 12px radius Surface pill with hairline and Float shadow, a 20px semantic Lucide icon (green success, coral error, blue neutral), bottom-centre above the tab bar on mobile, bottom-right on desktop; tap to dismiss.

### Money and transfer
**UiMoney** renders every amount in tabular figures, Turkish locale, with optional tone, sign and abs; balances use tone plus abs, ledger entries use tone plus sign. **TransferCard** is the signature: from-avatar, arrow, to-avatar, amount; when you pay, the card border tints coral and reveals a Surface Sunken IBAN well (grouped in fours, tabular, slightly tracked), copy buttons for IBAN and amount, a share button, and a full-width "Ödedim olarak işaretle".

### Avatar, empty, skeleton
- **Avatar:** circular two-letter initials on one of eight fixed hues seeded by user id and passed as a `--h` variable. Light theme: `oklch(0.9 0.05 h)` fill, `oklch(0.38 0.1 h)` text; dark theme: `oklch(0.34 0.06 h)` fill, `oklch(0.9 0.05 h)` text. 2px Surface ring; 28/36/48px, with the 28px size keeping both initials at 10px, tightly tracked.
- **Empty state:** centred, a 48px Ledger Blue Wash tile (16px radius) with a Lucide icon, a 16px/600 title, a 14px Ink Secondary line, optional actions.
- **Load error:** the empty-state layout with a CloudOff icon, a "... yüklenemedi" title, a line asking to check the connection, and a secondary "Tekrar dene" button.
- **Skeleton:** Surface Sunken block, 8px radius, pulsing; Hairline-filled in the desktop sidebar.

### Icons
Lucide only, rendered at 16 to 24px, decorative icons aria-hidden. Groups use House for a home and Tent for an event.

### Brand mark
One BrandMark component: a 9px-radius Ledger Blue tile with a Ledger Blue Ink house-and-ledger-lines glyph. Its `inverse` prop swaps the two colours for use on the Ledger Blue sign-in brand panel; there is no second copy of the logo.

## Do's and Don'ts

### Do:
- **Do** lead each screen with the user's balance before any list.
- **Do** render every amount with UiMoney (tabular figures, tr-TR currency formatting), toned green or coral only when direction matters.
- **Do** use 12px radius for controls and 16px for panels; keep borders 1px Hairline.
- **Do** group related rows inside one panel with hairline dividers.
- **Do** open secondary tasks in the overlay component so mobile gets a sheet and desktop gets a drawer.
- **Do** reference theme tokens by name so the dark theme follows automatically.
- **Do** keep tappable targets at least 44px and give icon-only controls a Turkish aria-label.
- **Do** write UI copy in sentence-case Turkish, second person.

### Don't:
- **Don't** use Ledger Blue on money, or green/coral for anything but money direction and status.
- **Don't** add a second accent colour or gradients.
- **Don't** stretch the mobile layout to desktop or vice versa; each shell keeps its own navigation and overlay form.
- **Don't** add uppercase eyebrows, kickers or letter-spaced labels above headings.
- **Don't** use hard offset shadows or a third elevation level.
- **Don't** load fonts, icons or styles from a CDN; everything is self-hosted under a strict CSP.
- **Don't** break content into many separate floating cards where a divided list would do.

## Data Visualization

Charts use two categorical series, validated with the dataviz palette script (CVD and normal-vision separation pass in both themes):

| Token | Light | Dark | Meaning |
|---|---|---|---|
| `--series-own` | `#3550dc` | `#7b90ff` | Your own spending |
| `--series-group` | `#f2a600` | `#d28e05` | Your share of group expenses |

- Green and coral stay reserved for money direction and status; charts never reuse them as series colors.
- Bars are 12px tall with a 2px surface gap between stacked segments and a rounded data end; the budget is a 2px ink tick.
- The cumulative line is 2px with a 10% area wash, an end dot with a surface ring, and a crosshair tooltip on hover and arrow keys.
- Every chart has a legend for two or more series, values printed as text, and a screen-reader table.
- Budget meters change fill by usage: brand under 80%, warn from 80%, coral with an icon over 100%.
