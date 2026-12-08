# Migration change record

Copy this record for one service boundary. Store evidence references in your change system. Share synthetic or redacted records outside the organization.

| Field | Fill in before the change |
| --- | --- |
| Decision | Change ID, UTC window, disposition, next decision date |
| Ownership | Service owner and deputy, data and key owners, on-call operator, risk approver |
| Business scope | Transaction, participating endpoints and client cohorts, environment, dependencies, exclusions |
| Risk and lifetime | Confidentiality years, signature-verification years, migration lead time, exposure, method and confidence |
| Existing and proposed profiles | Protocol and algorithm purpose for each hop, identifiers, product/provider versions, configuration references |
| Supplier and compliance evidence | Supported release, test matrix, contract restrictions, relevant module certificate and security policy, unresolved items |
| Baseline | Control cohort, comparable time window, sample size, failure fraction, p95 or p99 latency, capacity headroom |
| Decision criteria | Eligible denominator, minimum samples per cohort, duration, success thresholds, hard stops, escalation contact |
| Rollout | Stages, scope limits, bake time, who approves expansion |
| Compatibility policy | Permitted peers, downgrade behavior, alert, owner and expiry |
| Recovery | Rollback trigger, known-good configuration, operator steps, persistent-state compatibility, restore verification, time limit and measured drill |
| Closure | Observed evidence, actual decision, failed gates, legacy retirement criteria, monitoring and exception expiry |
| Residual risk | Exposure after the change, accepting owner, due date, reassessment trigger |

## Worked decision — fictional claims intake service

**Decision CR-042.** On 8 December 2026 the platform owner approved a 10% pilot for managed clients after a 1% canary. The higher percentage applies only to the managed cohort. No customer identifiers, real vendor attestations or production measurements appear in this example.

| Field | Recorded evidence and decision |
| --- | --- |
| Owners | Claims Platform owns delivery and rollback. Claims Data owns the retention decision. PKI Operations owns service certificates. The security risk manager owns the compatibility exception. The regional SRE is the change operator. |
| Business boundary | Managed claims clients send documents to the intake edge. Documents require confidentiality for ten years from submission. The internal queue, origin hop and archived claims remain separate inventory rows. |
| Profile and prerequisites | Existing TLS 1.3 uses X25519 key establishment and ECDSA service authentication. The proposed supported hybrid X25519 and ML-KEM-768 profile changes key establishment on the managed client-to-edge connection. The synthetic vendor matrix V-17 pins the client and gateway builds and identifies the negotiated group. Certificate authentication and key custody follow their existing lifecycle. |
| Authorization | Procurement confirmed support for the pilot builds in the fictional test matrix. Compliance recorded that this limited cohort has no module-validation mandate. A separately regulated cohort remains excluded pending exact module and approved-service evidence. |
| Success gate | Observe at least 24 hours and 5,000 eligible full handshakes on each of the canary and control, including peak load and a restart. Require the target group on every successful eligible full handshake, zero unauthorized fallback, application error rate within 0.20 percentage points of control and p95 transaction latency within 20 ms of control. Stop on any acceptance of an untrusted certificate or loss of group telemetry. |
| Observations | Control recorded 12,000 full handshakes, 12 application failures in 12,000 submissions and p95 of 110 ms. Canary recorded 6,000 successful full handshakes from 6,000 attempts, all with the required group, nine failures in 6,000 submissions and p95 of 119 ms. Error-rate delta was +0.05 percentage points and p95 delta was +9 ms. All managed client families passed, including restart and rejection of an untrusted certificate. |
| Fallback and recovery | Managed canary clients failed closed on profile mismatch. A named legacy partner remained on a separate route with an exception through 15 January 2027. During the rehearsal an isolated legacy test client failed, the operator stopped expansion and restored route policy r18. Authenticated synthetic submissions succeeded after four minutes versus a ten-minute recovery objective. No persistent format changed. |
| Closeout | Advance to 10% and repeat the gates. Security Engineering will review the remaining partner route on 5 January 2027. Retire it after vendor upgrade, a successful partner recovery drill and a complete monthly billing cycle with no legacy use. Exposure on previously recorded sessions, the origin hop and classical signatures remains on the risk register. |

Thresholds and time windows in this example are illustrative. Set actual budgets against service objectives and each client population's traffic pattern. [Enterprise runbook](enterprise-runbook.md)
