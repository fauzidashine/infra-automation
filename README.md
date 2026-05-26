# Infrastructure Automation Platform

AI-driven DevOps automation managing 12 production servers. Intelligent log analysis, auto-remediation, and infrastructure-as-code generation.

## Infrastructure Overview

```
┌─────────────────────────────────────────────────────────┐
│                  Control Plane (this repo)                │
├─────────────────────────────────────────────────────────┤
│  AI Ops Engine  │  Monitoring  │  IaC Generator          │
├─────────────────────────────────────────────────────────┤
│                                                           │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐   │
│  │Contabo  │  │Contabo  │  │Hetzner  │  │Hetzner  │   │
│  │VPS x4   │  │VPS x4   │  │Cloud x2 │  │Dedi x2  │   │
│  │(workers)│  │(services)│  │(k8s)    │  │(GPU)    │   │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘   │
│                                                           │
├─────────────────────────────────────────────────────────┤
│  Prometheus + Grafana  │  Loki (logs)  │  AlertManager   │
└─────────────────────────────────────────────────────────┘
```

## Features

### AI-Powered Log Analysis
- Real-time log ingestion from 12 servers (GB-scale daily)
- LLM-driven anomaly detection and pattern recognition
- Automatic root cause analysis for errors
- Natural language incident summaries

### Auto-Remediation
- Predefined runbooks triggered by AI classification
- Service restart, scaling, and failover automation
- Disk cleanup and resource rebalancing
- Security patch assessment and scheduling

### Infrastructure as Code
- AI-generated Terraform modules from natural language
- Ansible playbook generation and optimization
- Docker/K8s manifest creation
- Cost optimization recommendations

### Security Automation
- Continuous vulnerability scanning (Trivy, Grype)
- AI-powered security audit reports
- Compliance checking (CIS benchmarks)
- Intrusion detection with LLM analysis

## Server Fleet

| Provider | Count | Specs | Role |
|----------|-------|-------|------|
| Contabo VPS | 8 | 4-8 vCPU, 8-16GB RAM | Workers, services |
| Hetzner Cloud | 2 | 4 vCPU, 8GB RAM | Kubernetes cluster |
| Hetzner Dedicated | 2 | 8 core, 64GB RAM, RTX 4000 | GPU inference |

## AI Token Usage

| Task | Daily Tokens | Model |
|------|-------------|-------|
| Log analysis | 2M | DeepSeek V3 (fast) |
| Root cause analysis | 1.5M | MiMo V2.5 Reasoning |
| IaC generation | 800K | Claude Sonnet |
| Security reports | 500K | MiMo V2.5 |
| Capacity planning | 300K | MiMo V2.5 |
| **Total** | **5.1M** | Mixed |

## MiMo Integration

MiMo V2.5 Reasoning is ideal for DevOps:
- Complex multi-step root cause analysis
- Long context for processing large log files (128K window)
- Code generation for Terraform/Ansible
- Cost: free credits vs $3/M tokens for Claude

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestration | Ansible 2.16 + Terraform 1.8 |
| Containers | Docker 26 + Kubernetes 1.30 |
| Monitoring | Prometheus + Grafana + Loki |
| CI/CD | GitHub Actions + ArgoCD |
| AI Engine | Custom Python + LLM APIs |
| Alerting | AlertManager + Telegram Bot |
| Secrets | HashiCorp Vault |

## Quick Start

```bash
# Setup
pip install -r requirements.txt
cp .env.example .env

# Run log analyzer
python ai_ops/log_analyzer.py --server all --mode realtime

# Generate Terraform
python ai_ops/iac_generator.py --prompt "Add 2 worker nodes to k8s cluster"

# Security audit
python ai_ops/security_audit.py --target production --report markdown
```
