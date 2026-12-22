# Enterprise PQC migration kit

[Install](#install) · [GitHub Actions](#github-actions) · [Local MCP](#local-mcp-server) · [Release files](https://github.com/prateek121/enterprise-pqc-migration/releases/tag/v1.1.0)

Plan, test and review a post-quantum migration for one connection or signing workflow at a time. PKI teams can exercise real algorithms locally; change reviewers can see which systems still lack evidence for a rollout. All included records are synthetic.

## First five minutes

From this checkout, run the offline evidence review with Python 3.9 or newer:

```sh
python3 migration_review.py examples/inventory.json examples/evidence.json examples/artifacts --stage plan --max-days 30 --as-of 2026-12-08
```

The staging orders connection has four current planning records. The release verifier has none. The command prints both scopes and exits 1 as expected. Change the stage to `rollout` to see the missing interoperability, negative-test, rollback and approval evidence. The sample dates are fixed for repeatability.

## Check a CycloneDX cryptography inventory

Is every algorithm component in a local cryptography bill of materials (CBOM) assigned to a migration scope? Try the included example.

```sh
python3 migration_review.py examples/cbom-inventory.json examples/evidence.json examples/artifacts --stage plan --max-days 30 --as-of 2026-12-08 --cbom examples/cbom.json
```

The documented scope passes planning. A second X25519 component, `worker-kex`, has no mapping. The command lists it in `cbom.unmapped` and exits 1. See the [CBOMkit integration and reproducible comparison](docs/cbom.md) for matching rules and limitations.

## Install

Run the following in a Python 3.9+ virtual environment on Linux or macOS.

```bash
python3 -m pip install "https://github.com/prateek121/enterprise-pqc-migration/releases/download/v1.1.0/enterprise_pqc_migration-1.1.0-py3-none-any.whl"
pqc-review --help
```

The wheel also provides `pqc-primitive-lab` and `pqc-tls-lab` for OpenSSL 3.5+. The shell and Node.js labs are in the repository.

## Local MCP server

[Download the MCP bundle](https://github.com/prateek121/enterprise-pqc-migration/releases/download/v1.1.0/enterprise-pqc-migration.mcpb) for a client supporting MCPB 0.4 and the uv runtime. The first launch downloads dependencies. Alternatively, install the stdio command in a Python 3.10+ virtual environment.

```bash
python3 -m pip install "enterprise-pqc-migration[mcp] @ https://github.com/prateek121/enterprise-pqc-migration/releases/download/v1.1.0/enterprise_pqc_migration-1.1.0-py3-none-any.whl"
```

Copy [the sample configuration](mcp.example.json) into your client. Set `command` to the absolute path of `pqc-review-mcp` and replace the sample paths with trusted absolute paths. The example fixtures are in the repository. Ask the client to call `review_pqc_evidence` with no arguments.

> Which planning checks are missing and how many scopes are ready?

The bundle asks for an inventory, evidence, artifact directory, stage and age limit. It uses the current UTC date. The stdio example also shows how to supply a CBOM and a fixed fixture date. The result groups gaps by check and reason without returning owners, scope names or artifacts.

The server rereads the configured files locally on each call. It provides no shell, arbitrary path input or network listener. Your client may send tool results to its model. Keep the files in a trusted directory. Treat tool errors as incomplete reviews. Run `python smoke_mcp.py` from the checkout with the installed environment active to test discovery, a real call and an invalid input.

## GitHub Actions

Save this as `.github/workflows/enterprise-pqc-migration.yml`. Replace the example paths with files from your checkout. Remove the fixed sample date to evaluate evidence as of today.

```yaml
name: Check post-quantum migration evidence
on: workflow_dispatch
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with:
          persist-credentials: false
      - uses: prateek121/enterprise-pqc-migration@v1.1.0
        id: review
        with:
          inventory: "examples/inventory.json"
          evidence: "examples/evidence.json"
          artifacts: "examples/artifacts"
          stage: "plan"
          max_days: "30"
          as_of: "2026-12-08"
          fail_on_findings: "false"
      - name: Read report
        env:
          REPORT: ${{ steps.review.outputs.report }}
        run: python3 -m json.tool "$REPORT" > /dev/null
```

For CBOM coverage add `cbom: examples/cbom.json` under `with` and use `examples/cbom-inventory.json` as the inventory.

The action runs locally on the runner. Read `steps.review.outputs.report` in a later step in the same job for the JSON file path. Status `0` means clean and `1` means findings. Findings fail the step by default. Set `fail_on_findings: "false"` to continue and inspect `steps.review.outputs.status`. Invalid inputs still fail.

## Implementation and rollout

1. Start with the [enterprise runbook](docs/enterprise-runbook.md) to inventory data flows, trust boundaries, vendor dependencies and confidentiality lifetimes. Assign owners and prioritize pilots.
2. Run the [OpenSSL primitive lab](docs/primitives.md) to exercise ML-KEM key establishment and ML-DSA signatures, then the [local TLS interoperability lab](docs/tls.md) to observe a negotiated hybrid group and a rejected incompatible client.
3. Use the [change record](docs/change-record.md) to document the baseline, client matrix, fallback policy, canary results, stop conditions and rollback owner.
4. Run the evidence check before promotion or retirement. Retain the signed change-system decision separately. Track long-lived signatures and recovery clients before retiring legacy verification paths.

### Verify a post-quantum certificate profile

Run `sh pki_lab.sh` with OpenSSL 3.5+ on your PATH on Linux or macOS. The lab creates a seven-day ML-DSA-65 root and a one-day server certificate with a DNS subject alternative name in a private temporary directory. It verifies the root signature, chain, hostname and server purpose against the fixture root. Changing only the requested purpose to TLS client authentication must produce OpenSSL error 26 at the leaf. The script exits 0 when all checks behave as expected and cleans up its keys on exit.

The renewal rehearsal evaluates the chain two days after issuance using OpenSSL’s reference-time option. At that instant the original leaf must fail with expiry error 10 at depth zero, and a four-day renewal must pass. Both leaves use the same key, hostname, profile and issuer so that the test isolates certificate renewal. For a deployment pilot, also check which serial number each TLS terminator serves after reload.

At the current time both certificates are within their validity periods. The lab revokes the original serial as superseded and signs a certificate revocation list (CRL) with the ML-DSA issuer. OpenSSL must reject the original leaf with error 23 and accept the renewal using that same CRL. A pilot should also measure how long each relying application takes to receive and enforce a new list. The fixture supplies the CRL directly from disk. [OpenSSL CRL generation](https://docs.openssl.org/3.5/man1/openssl-ca/#crl-options)

For clients that require revocation checks, the lab also tests an offline-cache failure. At the same two-day reference time, the renewed certificate fails with error 3 when the CRL is missing and error 12 when the cached one-day CRL has expired. It passes with a three-day CRL signed by the same issuer over the same revocation records. In an enterprise pilot, record how your client handles each case and when its cache refreshes. [OpenSSL verification errors](https://docs.openssl.org/3.5/man3/X509_STORE_CTX_get_error/#error-codes)

Use this fixture to rehearse a CA profile change before issuing pilot certificates. Repeat purpose checks in each relying application and record the application version, trust anchor and observed result. This offline path-validation test covers one OpenSSL implementation. TLS negotiation, CRL distribution and hardware-backed issuance need separate pilot evidence. [OpenSSL verification options](https://docs.openssl.org/3.5/man1/openssl-verification-options/)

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

Run `python3 -m unittest discover -v` for evidence checks. CI also runs the OpenSSL labs and a [bidirectional Node.js/OpenSSL ML-KEM exchange](docs/primitives.md#exchange-ml-kem-ciphertexts-between-nodejs-and-openssl). MIT licensed.

## Share a workflow

[Report a use case or integration problem](https://github.com/prateek121/enterprise-pqc-migration/issues/new?template=workflow.yml). Include only public links or synthetic examples. No usage telemetry is collected by this tool.
