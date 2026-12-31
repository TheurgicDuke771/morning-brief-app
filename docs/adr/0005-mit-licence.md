# 0005. MIT licence, permissive dependencies only

- **Status:** accepted
- **Date:** 2026-12-31

## Context

The repo is public. The app's licence decides which code can be borrowed and whether there are App Store conflicts.

## Decision

The app is MIT, like morning-brief. Shipped dependencies and models must be permissively licensed. CI blocks GPL, AGPL, LGPL and unknown licences. GPL projects can be read for ideas but not copied from.

## Consequences

No copyleft obligations and no App Store licence conflict if a store release happens later. Some reader apps' code (Read You, Readrops, Capy Reader, Folo) can't be reused.
