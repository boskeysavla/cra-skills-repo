---
name: cra
description: Use when answering NVIDIA Enterprise Reference Architecture, CRA, Enterprise RA, AI factory, NVIDIA AI Enterprise software RA, benchmark, sizing, architecture, deployment, Run:ai, NIM, AI-Q, HGX, RTX PRO, NVL72, BCM, or Kubernetes deployment questions.
---

# CRA

## Overview

Answer NVIDIA Enterprise RA questions from current NVIDIA documentation, with source citations and clear separation between published guidance and inferred sizing advice.

## Workflow

1. Read `references/source-map.md` to select the right NVIDIA source set.
2. Fetch current docs before answering. Start from https://docs.nvidia.com/enterprise-reference-architectures/ and follow the relevant resource links.
3. Use `scripts/cra_docs.py` for local cached discovery when the question spans multiple ERA documents:

```bash
python3 scripts/cra_docs.py refresh
python3 scripts/cra_docs.py search "software stack Kubernetes deployment"
python3 scripts/cra_docs.py benchmark "NIM LLM Run:ai fractional GPU throughput sizing"
```

If PDF extraction is unavailable, use live web/PDF reading for PDF-heavy questions. In Codex desktop sessions, the bundled workspace Python usually has `pypdf`; prefer it for `cra_docs.py` if normal `python3` cannot extract PDFs.

## Source Priority

- Benchmarking, scale, and sizing: prioritize the NIM LLM with Run:ai guide and AI-Q blueprint, then hardware-specific RA docs.
- Architecture: prioritize the relevant RTX PRO, HGX, NVL72, or Enterprise RA overview source.
- NVIDIA AI Enterprise software stack: prioritize the Software RA and Enterprise AI Factory Design Guide.
- Deployment: prioritize BCM, upstream Kubernetes, observability, and software RA sources.
- Partner/OEM questions: use the hub table first, then partner links only when the user asks for partner-specific designs.

## Answering Rules

- Always cite the NVIDIA URL(s) used. Include document titles when known.
- Do not rely on memory for current specs, min/max sizes, or benchmark values.
- Quote sparingly; prefer summaries and tables with source links.
- Label inferred sizing as inference. Do not present extrapolated GPU/node counts as NVIDIA-published guidance.
- For sizing, ask for or state assumptions about model, context length, concurrency, latency/throughput target, HA, storage, networking, and target RA pattern.
- When inputs are incomplete, provide a source-grounded range and list the missing inputs that would narrow the answer.

## Output Shape

- Short answer first.
- Evidence table for sizing/architecture facts when several documents are involved.
- Assumptions and open inputs after the answer.
- Sources last, as links.
