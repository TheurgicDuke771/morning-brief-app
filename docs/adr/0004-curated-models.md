# 0004. Only curated models, no free-form model IDs

- **Status:** accepted
- **Date:** 2026-12-31

## Context

Users can pick a model other than the two defaults. Allowing any Hugging Face model ID was considered.

## Decision

Only models on our list, each tested by us and shipped with a description file and calibrated cut-offs. No free-form model IDs in v1.

## Consequences

Same-story grouping keeps working with every offered model. Adding a model costs testing time and hosting, not code.
