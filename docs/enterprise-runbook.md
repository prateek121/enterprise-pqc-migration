# Enterprise post-quantum migration runbook

Use one change record for each deployable boundary. A TLS load balancer, a software signing service and an archive recovery service can have different owners, relying parties and release dates even when they serve the same application. [Reusable change record and worked example](change-record.md)

## 1. Establish scope and ownership

The program sponsor funds the work and resolves cross-team dependencies. The service owner owns delivery and rollback. A data steward determines the confidentiality lifetime. The PKI or key-management owner approves key lifecycle changes. The risk owner signs any time-bound exception. Name an on-call operator and deputy for the change window, including supplier escalation contacts.

Identify the business operation that must survive the change, such as submitting a claim, restoring an archive or installing signed firmware. Record the permitted outage and recovery objective. Review contracts, applicable policy and the product support lifetime. Give systems without owners an escalation date and a temporary accountable program owner.

## 2. Build and reconcile an inventory

Start with service catalogs, deployment manifests, certificate inventories, key-management metadata, firmware support records and vendor attestations. Confirm with application owners what actually runs. Compare configuration against permitted telemetry from an owned test environment or existing service metrics. Record evidence date, source, confidence and unresolved dependencies. Keep secret key material, customer payloads and unredacted production traces out of the inventory.

| Inventory field | Evidence to collect |
| --- | --- |
| Boundary and purpose | Which service, endpoint, hop, artifact or archive uses key establishment, key wrapping, signing or verification? |
| Effective configuration | Protocol and profile, negotiated group or signature scheme, certificate issuer and trust anchor, software build, crypto provider, HSM or KMS version and region |
| Dependencies | Terminating proxies, service mesh, queues, client SDKs, old mobile or embedded devices, external partners, recovery sites and offline verifiers |
| Lifetime | Years of required confidentiality for new data, retention and recovery periods for historical data, required signature-verification lifetime and device update horizon |
| Control and exposure | Who can change each side, externally visible traffic, recoverable copies, vendor release and end-of-support dates |
| Outcome | Owner, proposed change, missing evidence, next action, review date and exception expiry |

Trace each termination separately. A protected client-to-edge connection says little about edge-to-origin or asynchronous delivery. For encrypted storage, record the bulk cipher, hierarchy of wrapping keys, key agreement protecting transfers, and every backup path.

## 3. Sequence the work by risk

Estimate the confidentiality period from the date of disclosure harm, which may extend beyond retention. Data sent today may be collected and decrypted later. Prioritize exposed flows with long-lived secrets, long device replacement cycles or long supplier lead times. Previously collected traffic cannot gain new protection from a future upgrade. Track it as residual risk. For signing, prioritize trust anchors that are hard to update and artifacts that must remain verifiable across many years. Document assumptions and ranges instead of promising a date for a quantum attack.

For each vendor, request supported protocol profiles and exact releases, general availability status, peer interoperability results, fallback controls and telemetry, performance limits, key backup and restore behavior, supported upgrade path and end-of-support date. Request evidence for the actual deployment model and region. Give each unanswered question an owner and deadline. Keep roadmap claims in the planning backlog until a supported build passes acceptance tests.

## 4. Choose the change for each cryptographic use

| Workstream | Design and qualification |
| --- | --- |
| Application and TLS | Select a protocol profile implemented and supported by both endpoints. Capture its identifier, status and exact implementation versions. For a hybrid key exchange, use the combination defined by that profile. Check certificate authentication separately. Exercise proxies, constrained links, full and resumed sessions, client authentication, certificate renewal, regional failover and rejected peers. Measure full handshakes separately because resumed sessions can hide compatibility and performance failures. [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html) |
| PKI and HSM | Verify CA software, certificate profiles, client path building, revocation, object-size limits and trust-store updates before issuing broadly. Rehearse staged trust-anchor introduction, key generation inside the approved boundary, quorum access, replication and disaster recovery using disposable keys. Confirm each key-use policy and which operations can run inside the HSM under the required mode. |
| Artifact signing | Upgrade verifiers before changing what producers sign. Inventory boot ROMs, offline update systems, package registries and long-term validators. Record the required signer set during coexistence, handling of absent or invalid signatures, and the cutover policy. Test good, tampered, expired, revoked and legacy artifacts under that policy. Retain permitted historical validation material and timestamp evidence for archival verification. |
| At-rest envelopes | Test both newly written and restored records across the rotation. Where approved, rewrap data-encryption keys using supported key-management operations. Verify recoverability, replica coverage and backup handling before disabling the old decryption path. Keep a separate remediation plan for copies already disclosed. |

ML-KEM establishes a shared secret. ML-DSA and SLH-DSA are signature algorithms. Choose profiles, parameter sets and products in light of the intended use, verifier support, policy and measurements. Check the standards pages for revisions and errata before a release. [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final)

Where a validated module is required, look up the exact module certificate, status, version, operational environment, approved mode, services and algorithm coverage in its security policy. Record the actual application-to-module path. Algorithm conformance and a vendor's product-family claim alone do not establish FIPS 140 validation for that deployment. Have the compliance owner resolve gaps before authorizing use in that boundary. [NIST CMVP validated modules](https://csrc.nist.gov/projects/cryptographic-module-validation-program/validated-modules)

## 5. Prove the canary and recovery path

1. Obtain baselines from comparable cohorts and peak periods. Record the population, sample minimum, observation window, error denominator, latency percentile and saturation signal. Define local limits before rollout. Do not average away failures isolated to one client family.
2. Use a disposable preproduction environment with representative clients, trust stores and deployment topology. Rehearse certificate renewal, restart, cross-region recovery, and restoration of a backup made before the change. For signing, verify an old artifact and a newly issued artifact after restoring the verifier.
3. Prepare a versioned known-good configuration. Identify new persistent state, keys or signatures the previous software cannot read. Stage a compatible reader before new writes, or isolate canary writes until recovery has been demonstrated.
4. Run an explicit rollback exercise. Simulate an incompatible client, stop expansion, revert the cohort selector or policy, and verify end-to-end transactions using the old and new data formats. Record observed recovery time, who executed the change and what failed. Stop if the drill misses the recovery objective.
5. Release to a named cohort, alongside a comparable control. Record successful target-profile negotiation among eligible full handshakes, explicit exceptions, authenticated application transactions and latency. For signing, count valid and rejected artifacts by verifier family. Pause on unknown fallback, missing telemetry, unexplained acceptance of an invalid signature or a service-limit breach. Expand only after all criteria pass.
6. Distinguish negotiated compatibility fallback from operator rollback. Allow fallback only for explicitly approved peers or cohorts with a named risk owner, expiry and monitoring. If policy requires the stronger profile, verify that an unsupported peer fails closed. Keep security checks enabled during rollback. Restoring an earlier transport policy cannot retract traffic already sent.

## 6. Retire and verify

After all known clients and recovery paths migrate, observe a representative period covering infrequent jobs and offline devices. Reconcile every exception. Disable legacy negotiation or issuance in stages, monitor rejection and fallback counters, and verify a legacy-only client fails as intended. Distinguish retiring a signing key from retaining public verification evidence, and retiring a decryption key from retaining archive recovery. Obtain data-owner approval and verify a restore before scheduling destructive key disposal under the organization's custody procedures.

Update the inventory, deployment defaults, build policy, operational documentation and contract requirements. Attach the change record, sanitized telemetry, recovery timings and an explicit list of residual risks with owners and dates. Review after supplier upgrades, trust-store changes or new relying parties.
