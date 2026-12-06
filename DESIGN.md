---
version: alpha
name: AI Process Architect
description: A Russian process-analysis workbench with warm paper surfaces, restrained burgundy accents and Golos Text.
colors:
  canvas: "#f5f2eb"
  paper: "#fffcf6"
  ink: "#27221e"
  muted: "#64574b"
  border: "#d7d0c3"
  control-border: "#8f8171"
  focus: "#742d44"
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

The interface retains the warm palette and Golos Text of the original workbench. It uses flat paper surfaces, fine separators and a single accent for actions. The [Golos Text font](https://github.com/google/fonts/tree/main/ofl/golostext) is served locally in Cyrillic and Latin for offline use.

## Typography

- Use sentence case for titles and labels. Set numerical comparisons in tabular figures.

## Layout

- At narrow widths, stack upload and content, let section links wrap and keep the graph and tables scrollable within their panels.
- Keep the process graph left to right at every width. Use an independently scrollable rail with directional links and previous/next controls. Place To-Be timing inside the corresponding As-Is stage.

## Components

- Use the solid accent button for the main action in each section and an outline for secondary actions. Buttons, file controls and text inputs use the same corner radius.
- Use thin separators for example rows, metric values, recommendations and scenario steps. Reserve bordered frames for sections and graph stages.
- Use compact neutral labels for step position, policy and provenance. Pair warnings with an amber marker and readable text. Facts, proposals and assumptions keep their visible labels.
- Keep short usage notes next to the graph, KPIs, recommendations and scenario editor. Show a clear keyboard focus ring on every control.

### Model activity

Keep the scoring status and recommendations visible. Group votes, disagreement, health and baseline settings under the model details disclosure. Give all scoring roles the same row treatment. Use role colors only for plot markers, with names and values in the legend. Describe unavailable results, failures and fallback in text.
