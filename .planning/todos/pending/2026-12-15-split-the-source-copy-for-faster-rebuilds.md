---
created: 2026-12-15
title: Split the Dockerfile source copy so a code edit stops rebuilding every download
area: build
source: 10.1.5 discussion (D-09, D-11)
---

Each Dockerfile copies our source folders with one directory `COPY` near the top and runs `sbx-install` from them (10.1.5 D-09). Docker reuses a layer only while everything copied before it is unchanged, so any edit to our code invalidates the apt, tools and npm layers: a full rebuild with every download, on each image build and each `./host-test.sh` run that builds test images. Accepted for now (D-11).

Later optimization, when the rebuild time gets in the way:

1. First `COPY`: only the installer and `sbx_core` (they change rarely).
2. Run apt, the tools, the npm packages and the agent.
3. Second `COPY`: the rest of our code; run the code step last.

A code edit then rebuilds only the cheap last layers. The cost is one extra `COPY` line per Dockerfile.
