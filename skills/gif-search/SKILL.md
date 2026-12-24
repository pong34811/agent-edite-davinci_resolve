---
name: gif-search
description: "Suggest reaction GIF search terms and timing (the Tenor API is shut down)."
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GIF, Media, Search]
---

# GIF Search

Google shut down the Tenor API on 30 June 2026, so the old curl/jq commands of this skill return
errors. No replacement provider is set up in this repository: do not add one or ask for an API
key without the user's decision.

1. Look for a suitable file the user or the job already has (`<footage folder>/gif/`).
2. Otherwise report the moment (time range), the reaction wanted and 2-3 search terms, and let
   the user pick the GIF.
3. Put GIFs the user supplies in `<footage folder>/gif/` before they go on a timeline.
