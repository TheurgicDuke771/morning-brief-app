# 0003. The issue is built on the device; no server

- **Status:** accepted
- **Date:** 2026-12-31

## Context

A self-hosted Python service could do dedup and ranking once for all apps. The existing morning-brief project already covers the self-hosted server case.

## Decision

Everything runs on the device. The apps talk only to the user's own services, article sites, Open-Meteo, the model host and GitHub's release API.

## Consequences

Works for anyone with no server to run. Credentials stay in the Keychain or Keystore. Sync between devices is a separate feature (v1.3).
