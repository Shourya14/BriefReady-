---
name: "BriefReady Studio Notebook"
description: "A warm, tactile studio notebook design system with Instrument Serif headings, Plus Jakarta Sans body copy, cream paper surfaces, a dark navy desk frame, and coral pill actions."
---

## Overview

BriefReady is a calm, spacious studio workspace where freelancers turn vague client messages into clear, agreed project briefs. The interface feels like a warm studio notebook resting on a dark navy desk mat: tactile paper cards, generous whitespace, editorial serif titles, and crisp sans-serif metadata.

The aesthetic is **Tactile Paper Minimalism**. It avoids neon glows, glassmorphism, backdrop blurs, and heavy 3D effects in favor of flat paper layers, warm hairline borders, subtle physical rotation, and deliberate elevation on hover.

## Colors

The palette pairs warm cream paper (`#FAF8F4`) and deep ink (`#1C1E26`) with a terracotta-coral primary (`#C24926`) for pill actions and editorial underlines. A deep navy frame (`#1C1E2F`) anchors the main workspace canvas, while four soft pastel accents—blue, mint, butter, and peach—categorize project cards and status pills without visual noise.

```yaml
colors:
  primary: "#C24926"
  on-primary: "#FFFFFF"
  primary-hover: "#A93715"
  surface: "#FAF8F4"
  surface-card: "#FFFFFF"
  surface-panel: "#F5F1EA"
  on-surface: "#1C1E26"
  on-surface-muted: "#525666"
  outline: "#E3DDD3"
  outline-strong: "#C9C0B2"
  frame-navy: "#1C1E2F"
  on-frame-navy: "#FAF8F4"
  accent-blue: "#E5ECFC"
  accent-mint: "#DFF2EA"
  accent-butter: "#FEF4D8"
  accent-peach: "#FDE8DF"
```

## Typography

**Instrument Serif** brings editorial warmth and clarity to page headings and project card titles (always at regular 400 weight). **Plus Jakarta Sans** handles navigation, controls, status badges, and body copy with clean geometric legibility.

```yaml
typography:
  display-lg:
    fontFamily: "Instrument Serif"
    fontSize: 44px
    fontWeight: 400
    lineHeight: 50px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Instrument Serif"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 38px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Instrument Serif"
    fontSize: 30px
    fontWeight: 400
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Instrument Serif"
    fontSize: 24px
    fontWeight: 400
    lineHeight: 30px
    letterSpacing: 0px
  title-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
```

## Layout & Spacing

Desktop layouts use a centered max-width container (`1200px`) with generous outer breathing room (`32px` to `48px` gutters) on a `4px`/`8px` spatial grid. Inside the dark navy workspace frame, a large cream panel splits cleanly into a tactile card-fanning area on the left and a spacious dashed drop zone on the right.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 32px
```

## Elevation & Depth

Depth is conveyed through **tactile paper layering and warm 1px borders** (`#E3DDD3`) rather than heavy drop shadows. Stacked project cards use subtle paper-edge shadows (`0 4px 16px rgba(28, 30, 38, 0.06)`) and lift gently on hover (`0 14px 28px rgba(28, 30, 38, 0.10)`). Glassmorphism, backdrop blurs, neon glows, and 3D perspective transforms are strictly avoided.

## Shapes

Primary action buttons use a full pill radius (`9999px`). The outer navy workspace frame and inner cream panel use soft architectural corners (`24px` and `18px`), while paper project cards use crisp `16px` corners and status badges use `9999px` pills.

```yaml
rounded:
  sm: 6px
  DEFAULT: 12px
  md: 16px
  lg: 20px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Motion mimics physical paper on a studio desk. Hovering a fanned project card smoothly lifts and straightens it slightly; dragging a card highlights the dashed drop zone with a warm tint transition. All transitions animate `transform`, `opacity`, and `color` only.

```yaml
motion:
  state-change:
    duration: 180ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  card-lift:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0.8, 0.2, 1)
```

## Voice & Content Strategy

BriefReady speaks like a thoughtful studio partner: calm, plain-spoken, and encouraging. Copy uses sentence case throughout ("Your projects", "New project", "Drop a project here to open it"). Status labels are concise single words or short phrases ("Draft", "In review", "Agreed"), paired with tabular completeness percentages (`20%`, `65%`, `100%`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
