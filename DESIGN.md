---
version: alpha
name: AI Process Architect
description: A Russian process-analysis workbench adapted from the public Glyphy color and typography reference.
colors:
  canvas: "#fbf6df"
  paper: "#fffdf2"
  ink: "#17120f"
  muted: "#51453c"
  border: "#c9bca1"
  focus: "#851139"
  gold: "#f8b92e"
  orange: "#fb633c"
  cherry: "#a51638"
  plum: "#4c1932"
  first-model: "#85d9ff"
  second-model: "#ffce86"
  arbiter: "#adf8d3"
  rules: "#d6befc"
typography:
  display:
    fontFamily: "Golos Text, Arial, sans-serif"
    fontSize: "3.75rem"
    fontWeight: 900
    lineHeight: 1.05
    letterSpacing: "-0.035em"
  body:
    fontFamily: "Golos Text, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
rounded:
  panel: "0.875rem"
  control: "2rem"
---

## Overview

The [Glyphy reference](https://getdesign.md/design-md/glyphy) informs the warm cream canvas, near-black surfaces, bold display type and saturated navigation bands. The workbench uses its own process content and layout. The [Golos Text font](https://github.com/google/fonts/tree/main/ofl/golostext) is served locally in Cyrillic and Latin for offline use.

## Typography

- Use the heavy display weight for page titles. Use sentence case in localized source text, with uppercase reserved for displayed page titles.

## Layout

- At narrow widths, stack upload and content, show section links in two columns and keep tables scrollable within their panels.
- Keep the process graph left to right at every width. Use an independently scrollable rail with directional links and previous/next controls. Place To-Be timing inside the corresponding As-Is stage.

## Components

- Keep the upload area near-black and its primary action gold. Use the warm bands for opening sample processes and jumping to sections of the loaded analysis.
- Use cream panels and fine borders for the As-Is graph, KPI table and scenario editor. Reserve the small stickers for actual information such as step position, policy, diagnostic signals and provenance.
- Use one amber triangle marker with a text label for triggered diagnostics, reported model failures and required review. Policy labels and descriptions of diagnostic criteria use their own treatments.
- Preserve clear focus on both light and dark surfaces.

### Model activity

The dark scoring inset follows the supplied angular reference. It shows two compact model votes, a larger arbiter and a slim rules baseline. Keep the four accents consistent between their headers, values and position markers. Reuse the named role badges in model health, score provenance and technology choices. Describe unavailable results, failures, consensus and the disclosed fallback in text. The pending animation represents the overall request and respects reduced-motion preferences.
