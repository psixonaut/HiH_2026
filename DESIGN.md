---
version: alpha
name: AI Process Architect
description: A Russian process-analysis workbench with a Dell-inspired light theme and Golos Text.
colors:
  canvas: "#f4f6f8"
  paper: "#ffffff"
  ink: "#182634"
  muted: "#526373"
  border: "#d2dbe3"
  control-border: "#718294"
  brand: "#0672cb"
  focus: "#005a9e"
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

The workbench uses white surfaces, slate dividers and blue actions inspired by the [Dell Design System light theme](https://www.delldesignsystem.com/foundations/color/). The existing process layout, app identity and [Golos Text font](https://github.com/google/fonts/tree/main/ofl/golostext) are specific to this workbench.

## Typography

- Use sentence case for titles and labels. Set numerical comparisons in tabular figures.

## Layout

- At narrow widths, stack upload and content, let section links wrap and keep the graph and tables scrollable within their panels.
- Keep the process graph left to right at every width. Use an independently scrollable rail with directional links and previous/next controls. Place To-Be timing inside the corresponding As-Is stage.

## Components

- Use a solid blue button for the main action in each section and a neutral outline for secondary actions. Buttons, file controls and text inputs use the same corner radius.
- Use thin separators for example rows, metric values, recommendations and scenario steps. Reserve bordered frames for sections and graph stages.
- Use compact neutral labels for step position, policy and provenance. Pair warnings with an amber marker and readable text. Facts, proposals and assumptions keep their visible labels.
- Keep short usage notes next to the graph, KPIs, recommendations and scenario editor. Show a clear keyboard focus ring on every control.
- Embed the relevant theme tokens in downloaded reports so the styles work offline.

### Model activity

Keep the scoring status and recommendations visible. Group votes, disagreement, health and baseline settings under the model details disclosure. Give all scoring roles the same row treatment. Use role colors only for plot markers, with names and values in the legend. Describe unavailable results, failures and fallback in text.
