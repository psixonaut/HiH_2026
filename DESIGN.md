---
version: alpha
name: AI Process Architect
description: A Russian process-analysis workbench with a Glyphy-inspired palette and Golos Text.
colors:
  canvas: "#fbf6df"
  paper: "#fffdf2"
  ink: "#17120f"
  muted: "#51453c"
  border: "#c9bca1"
  control-border: "#8f8171"
  brand: "#f8b92e"
  focus: "#851139"
  orange: "#fb633c"
  cherry: "#a51638"
  plum: "#4c1932"
  waiting: "#9c7328"
  warning: "#694915"
typography:
  display:
    fontFamily: "Golos Text, Arial, sans-serif"
    fontSize: "3rem"
    fontWeight: 750
    lineHeight: 1.1
    letterSpacing: "-0.035em"
  body:
    fontFamily: "Golos Text, Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
rounded:
  panel: "0.75rem"
  control: "0.375rem"
---

## Overview

The workbench restores the [Glyphy palette](https://getdesign.md/design-md/glyphy) recorded in the project design history. Cream and paper surfaces, gold actions and burgundy focus and links support the existing layout. The existing process layout, app identity and [Golos Text font](https://github.com/google/fonts/tree/main/ofl/golostext) are specific to this workbench.

## Typography

- Use sentence case for titles and labels. Set numerical comparisons in tabular figures.

## Layout

- At narrow widths, stack upload and content, let section links wrap and keep the graph and tables scrollable within their panels.
- Keep the process graph left to right at every width. Use an independently scrollable rail with directional links and previous/next controls. Place To-Be timing inside the corresponding As-Is stage.

## Components

- Use a solid gold button with dark text for the main action in each section and a neutral outline for secondary actions. Buttons, file controls and text inputs use the same corner radius.
- Use thin separators for example rows, metric values, recommendations and scenario steps. Reserve bordered frames for sections and graph stages.
- Use compact neutral labels for step position, policy and provenance. Pair warnings with an amber marker and readable text. Facts, proposals and assumptions keep their visible labels.
- Keep short usage notes next to the graph, KPIs, recommendations and scenario editor. Show a clear keyboard focus ring on every control.
- Embed the relevant theme tokens in downloaded reports so the styles work offline.

### Model activity

Place model scores in an expandable panel before recommendations and open it when analysis starts. Use angular dark-plum panels with compact blue and amber scorers, a larger mint arbiter and a lavender rules reference. Color each technology label consistently. Pair every score and color with a role or technology label. Show one pending message until the server responds, then display returned scores, technologies, confidence and verified citation share. Explain missing votes and fallback in text and keep the shared score scale and supporting evidence available.
