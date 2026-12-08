# Enterprise PQC migration kit

Plan, test and review a post-quantum migration for one connection or signing workflow at a time. PKI teams can exercise real algorithms locally; change reviewers can see which systems still lack evidence for a rollout. All included records are synthetic.

## First five minutes

From this checkout, run the offline evidence review with Python 3.9 or newer:

```sh
python3 migration_review.py examples/inventory.json examples/evidence.json examples/artifacts --stage plan --max-days 30 --as-of 2026-12-08
```

The staging orders connection has four current planning records. The release verifier has none. The command prints both scopes and exits 1 as expected. Change the stage to `rollout` to see the missing interoperability, negative-test, rollback and approval evidence. The sample dates are fixed for repeatability.

## Implementation and rollout

1. Start with the [enterprise runbook](docs/enterprise-runbook.md) to inventory data flows, trust boundaries, vendor dependencies and confidentiality lifetimes. Assign owners and prioritize pilots.
2. Run the [OpenSSL primitive lab](docs/primitives.md) to exercise ML-KEM key establishment and ML-DSA signatures, then the [local TLS interoperability lab](docs/tls.md) to observe a negotiated hybrid group and a rejected incompatible client.
3. Use the [change record](docs/change-record.md) to document the baseline, client matrix, fallback policy, canary results, stop conditions and rollback owner.
4. Run the evidence check before promotion or retirement. Retain the signed change-system decision separately. Track long-lived signatures and recovery clients before retiring legacy verification paths.

## Evidence contract

Inventory is a JSON array. Give each product, connection leg, client cohort or signing workflow a unique `scope`, named `owner`, `environment`, exact `target` and `use` of `key_establishment` or `signature`. Record each TLS leg separately. For a new cohort or substantially changed implementation, issue a new scope or versioned target. Supply one current evidence record per scope and check. Its target, environment and use must match. Include a UTC calendar date, an explicit pass/fail outcome and lowercase SHA-256 of the reviewed artifact bytes. Store each artifact under its digest as its filename in the supplied directory. Use this tool on a trusted local evidence store. Keep real inventories and evidentiary material private.

| Gate | Required evidence in addition to earlier gates |
| --- | --- |
| plan | inventory, dependency_review, baseline, pilot_plan |
| rollout | interop, negative_test, rollback_drill, ownership_approval |
| retire | deployment_observation, recovery_test, retirement_approval |

Exit 0 means every supplied scope meets the selected documentary gate. Exit 1 means at least one scope requires follow-up. Exit 2 indicates an input error. Reports detect missing, altered, stale or explicitly failed evidence. A hash establishes byte identity. The reviewer remains responsible for provenance, completeness, sign-off and whether the evidence substantiates the claim. A green lab or gate cannot guarantee enterprise-wide security or certify a cryptographic module.

## Standards and validation

The primitive examples use [FIPS 203 (ML-KEM)](https://csrc.nist.gov/pubs/fips/203/final) and [FIPS 204 (ML-DSA)](https://csrc.nist.gov/pubs/fips/204/final). [FIPS 205 (SLH-DSA)](https://csrc.nist.gov/pubs/fips/205/final) defines another signature option. Consult current errata, platform support and the [NIST migration project](https://www.nccoe.nist.gov/projects/migration-post-quantum-cryptography) when choosing production profiles.

Run `python3 -m unittest discover -v` for evidence checks. CI also runs both cryptographic labs with OpenSSL 3.5 or newer. MIT licensed.
