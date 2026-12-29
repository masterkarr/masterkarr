<div align="center">

# Joshua Karr

**Founder & Principal Software Architect — [Composite Logic LLC](https://www.compositelogic.com)** · Sandy, Utah

[![Lines of Code](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/masterkarr/masterkarr/main/output/loc-badge.json&style=flat-square)](https://github.com/masterkarr/masterkarr)
[![npm](https://img.shields.io/npm/v/meterhold?style=flat-square&label=MeterHold%20npm&color=0ea5e9)](https://www.npmjs.com/package/meterhold)
[![PyPI](https://img.shields.io/pypi/v/meterhold?style=flat-square&label=MeterHold%20PyPI&color=0ea5e9)](https://pypi.org/project/meterhold/)
[![Terraform Registry](https://img.shields.io/badge/Terraform-meterhold%2Fmeterhold%2Faws-7B42BC?style=flat-square&logo=terraform&logoColor=white)](https://registry.terraform.io/modules/meterhold/meterhold/aws/latest)
[![AWS Idle Spend](https://img.shields.io/badge/AWS%20Idle%20Spend-%3C%241%2Fmo-22c55e?style=flat-square)](https://www.compositelogic.com/case-studies/finops-zero-dollar-control-plane)

**[compositelogic.com](https://www.compositelogic.com)** · **[MeterHold™](https://github.com/meterhold/meterhold)** · **[Production AI Unlock Sprint](https://www.compositelogic.com/services/production-ai-unlock-sprint)** · **[AWS Modernization](https://www.compositelogic.com/services/aws-modernization)** · **[LinkedIn](https://www.linkedin.com/in/josh-karr/)**

</div>

---

### Engineering Philosophy — The Hybrid Advantage

I spent **8 years in Operations Management** leading field teams and logistics before transitioning into production systems engineering. That dual background shapes how I architect software: technical bottlenecks are almost always **unit-economics, idempotency, and operational-boundary problems** in disguise.

* **Distributed Systems & FinOps:** Event-driven AWS architectures (ARM64 Lambda, single-table zero-Scan DynamoDB, EventBridge, SQS, Step Functions, Confluent Kafka, CloudFront OAC) engineered for verifiable Day 2 invariants and `<$1/mo` idle fixed spend.
* **Deterministic AI Guardrails:** Pre-execution in-VPC credit holds (`MeterHold™`), zero-risk Shadow-Mode diff verification against legacy SQL/ERP backends, and safe-action bridges with zero prompt or API-key custody.
* **Enterprise Backend & IaC Rigor:** Multi-service production delivery across **TypeScript, Python, C#/.NET, SQL Server, Terraform, and AWS CDK**—enforcing strict Hexagonal Architecture, automated rollback playbooks, and zero ClickOps drift.

---

### Shipped Systems & Public Code

| Project / Surface | Focus | Highlights & Links |
| :--- | :--- | :--- |
| **[`meterhold/meterhold`](https://github.com/meterhold/meterhold)** (`v0.6.0` · MIT) | In-VPC B2B AI Gross-Margin & Credit-Hold Engine | `19.0 ms` p50 pre-auth (`us-east-1`), `$0.00` observed burst overshoot, zero-risk **Shadow Mode**, `RunTranche` sub-leasing, TypeScript + zero-dep Python SDKs, AWS CDK v2 · [`npm`](https://www.npmjs.com/package/meterhold) · [`PyPI`](https://pypi.org/project/meterhold/) · [Live Margin Lab](https://www.compositelogic.com/meterhold) |
| **[`meterhold/terraform-aws-meterhold`](https://github.com/meterhold/terraform-aws-meterhold)** (`~> 0.6`) | Official AWS Terraform Module | Single-apply ARM64 Lambda + DynamoDB + `AWS_IAM` default + Shadow Mode + optional Ledger Stream & alarms · [Terraform Registry ↗](https://registry.terraform.io/modules/meterhold/meterhold/aws/latest) |
| **[`masterkarr/mid-world-logistics`](https://github.com/masterkarr/mid-world-logistics)** | Event-Driven AWS CDK & Hexagonal Reference Repo | Eventual consistency, idempotent handlers, strict Ports & Adapters, and FinOps throttling guardrails |
| **[Composite Logic LLC](https://www.compositelogic.com)** | Principal Architecture Studio & Venture Lab | [Production AI Unlock Sprint](https://www.compositelogic.com/services/production-ai-unlock-sprint) · [AWS Modernization](https://www.compositelogic.com/services/aws-modernization) · [Fractional Principal Architecture](https://www.compositelogic.com/services/fractional-principal-architecture) · [GitHub Org](https://github.com/composite-logic) |
| **[Composite Logic OS & Benchmarks](https://www.compositelogic.com/#composite-logic-os)** | Live Chaos Lab & Internal Benchmark Receipts | Browser-runnable 268M px Sharp guard, duplicate-webhook idempotency, EventBridge circuit breaker · [MeterHold `us-east-1` Benchmark](https://www.compositelogic.com/case-studies/meterhold-us-east-1-benchmark) · [Sub-`$1/mo` FinOps Control Plane](https://www.compositelogic.com/case-studies/finops-zero-dollar-control-plane) |

#### Verify in 60 Seconds (Zero AWS Credentials · Zero Network Egress)

```bash
npx meterhold@latest replay --sample --html ./margin-autopsy.html
```

---

### Codebase Footprint

<!-- CODE STATS START -->
![Lines of Code](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/masterkarr/masterkarr/main/output/loc-badge.json&style=flat-square)

Automated weekly `cloc` scan across **15** public & private repositories · Last updated `2026-12-29`

| Language | Share | Lines of Code |
| :--- | :--- | ---: |
| TypeScript | `███████████░` 92.2% | 300,985 |
| Python | `█░░░░░░░░░░░` 4.7% | 15,460 |
| Terraform (HCL) | `█░░░░░░░░░░░` 1.4% | 4,534 |
| JavaScript | `█░░░░░░░░░░░` 1.3% | 4,152 |
| CSS | `█░░░░░░░░░░░` 0.4% | 1,311 |
| PowerShell | `█░░░░░░░░░░░` 0.0% | 65 |
| HTML | `█░░░░░░░░░░░` 0.0% | 19 |
| **Total** | **100%** | **326,526** |
<!-- CODE STATS END -->

> **Repository scope:** The automated weekly scan above aggregates all active public & private repositories across my personal account and the **Composite Logic** and **MeterHold™** organizations (including production platforms, SDKs, Terraform modules, and commercial engines).

---

### Personal

Based in **Sandy, Utah**, I balance systems engineering with [archival landscape photography](https://fineart.compositelogic.com). The patience required to wait for the right desert light mirrors the discipline needed to lead teams and build enduring software.

When not writing code or out in the field with a camera, I'm spending time with my family or dissecting the works of Stephen King.

---

[LinkedIn](https://www.linkedin.com/in/josh-karr/) · [Composite Logic](https://www.compositelogic.com) · [MeterHold™](https://www.compositelogic.com/meterhold) · [Engineering Notes](https://www.compositelogic.com/blog) · [System Blueprints](https://www.compositelogic.com/architecture)
