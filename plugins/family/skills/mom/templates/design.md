# Design: <screen or component>

## Source
<!-- Every Figma link you read (with node-id), and what each one is. -->

## Component tree
<!-- The frame as a tree of components; an existing project component where one fits (from stack.md's UI building blocks). -->

## States
<!-- Default, hover, focus, active, disabled, loading, empty, error: what changes in each. -->

## Values
<!-- Every visual value the coder needs (sizes, spacing, alignment, colours, type), one row each. No `|` inside a
     cell. At: the width, several with commas, or all.
     Every element says its `space above` and `space below` (`none` when there is none), or one row for both,
     `spacing | all | none` or `spacing | all | unchanged`; those whose space the other rows already give (inside a row
     with its gap) take one row together, `everything else | spacing | all | none beyond the rows above`; one that must not be there says only `presence | all | none`.
     Source, the first that has the value: the brief (AC1: "<its words>", brief: "<its words>"), Figma (figma <node-id>:
     "<the Inspect text>"; for a `none`, what you saw there), the code today (`<path>:<line>`), the human's decision (D1), a row with the same value (V1).
     The code today proves only what stays as it is: the space next to a new element, or to a new neighbour, is not there yet.
     The quote names what the value belongs to ("Heading 40px", never "40px"), with the value as you write it: no
     conversion, and CSS as it stands (`align-items: center`). Words left out of a quote are marked with …. Two sources
     for one value go in one cell with `; ` between them. The style table leaves something out: that is not "unchanged", read the next source. Two sources differ:
     the first wins, and the source cell ends with
     `; conflict: figma <node-id>: "<the other value>"`. No source has it: report needs-human and ask, never guess. -->
| # | Element | Property | At | Value | Source |
|---|---|---|---|---|---|
| V1 | <heading> | space below | <1440> | <16px> | figma <12:34>: "<gap: 16px>" |

## Assets
<!-- Icons and images: name, size, where it comes from (SVG from the Inspect panel, an existing asset, or "export needed: ask the human"). -->

## Token mapping
<!-- One line per token in tokens.json, by its path there (`color.primary` or `color/primary`): → `project-token` (from stack.md), or "new: <value>" when the project has none. -->

## For the tester
<!-- The links to compare the built screen with, and what to look at. -->
