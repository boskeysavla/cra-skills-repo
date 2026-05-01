# CRA Source Map

Use this map to decide which NVIDIA source to consult first. Fetch current content before answering; these docs can change.

## Primary Entry Points

- Enterprise RA hub: https://docs.nvidia.com/enterprise-reference-architectures/
  - Use for resource discovery, partner-endorsed designs, RA pattern/min-max sizing table, and links to all current guides.
- NVIDIA AI Enterprise Software RA: https://docs.nvidia.com/ai-enterprise/reference-architecture/latest/introduction.html
  - Use for software stack, compute node hardware, networking physical topology, target workloads, support, and release-aligned software guidance.
- Enterprise AI Factory Design Guide: https://docs.nvidia.com/ai-enterprise/planning-resource/ai-factory-white-paper/latest/index.html
  - Use for high-level AI factory planning, deployment strategy, integrations, and operational design.
- Enterprise RA Overview white paper: https://docs.nvidia.com/enterprise-reference-architectures/white-paper/latest/index.html
  - Use for ERA concepts, design patterns, scalable units, and baseline architecture language.

## Architecture And Sizing Sources

- RTX PRO AI Factory: https://docs.nvidia.com/enterprise-reference-architectures/rtx-pro-ai-factory/latest/index.html
  - Use for RTX PRO 6000 Blackwell Server Edition, 2-8-5-200 patterns, SU/network tables, and 16/32-node layouts.
- HGX AI Factory: https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/index.html
  - Use for HGX B300/H200/B200-style systems, 2-8-9-400/800 patterns, SU design, and 32/64/128-node layouts.
- NVL72 AI Factory PDF: https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory-with-gb300-nvl72-dual-plane-networking-architecture.pdf
  - Use for GB300 NVL72, rack-scale NVLink domains, 72-GPU scalable units, and NVL72 network/fabric sizing.

## Benchmark, Scale, And Deployment Sources

- NIM LLM with Run:ai and Vanilla Kubernetes PDF: https://docs.nvidia.com/enterprise-reference-architectures/nim-llm-with-run-ai-and-vanilla-kubernetes.pdf
  - Use first for NIM LLM benchmarking, Run:ai fractional/full GPU comparisons, performance methodology, scale results, and sizing guidelines.
- AI-Q Research Agent Blueprint PDF: https://docs.nvidia.com/enterprise-reference-architectures/ai-q-research-agent-blueprint.pdf
  - Use for AI-Q research agent deployment, system architecture, scale, and sizing guidance.
- Observability Guide PDF: https://docs.nvidia.com/enterprise-reference-architectures/observability-guide.pdf
  - Use for GPU/CPU/Kubernetes/application observability and dashboard guidance.
- Base Command Manager Deployment Guide PDF: https://docs.nvidia.com/enterprise-reference-architectures/base-command-manager-deployment-guide.pdf
  - Use for BCM installation, cluster orchestration, HA, backup, image customization, and node creation.
- Upstream Kubernetes Deployment Guide PDF: https://docs.nvidia.com/enterprise-reference-architectures/upstream-kubernetes-deployment-guide.pdf
  - Use for Kubernetes deployment on BCM-managed ERA infrastructure.

## Answering Rules

- Cite the exact NVIDIA URL(s) used and include document titles.
- Separate NVIDIA-published values from inference. Label extrapolation as "inference" or "estimate."
- For sizing questions, collect workload inputs before calculating: model, precision, context length, concurrency, latency/throughput goal, users, HA target, storage, network fabric, and preferred RA pattern.
- If workload inputs are missing, provide a source-grounded sizing range and list the missing inputs that would narrow it.
