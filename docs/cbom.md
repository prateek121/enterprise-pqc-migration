# Review CycloneDX algorithm coverage

Use this check when a release has a cryptography bill of materials and reviewers need to assign its algorithm components to migration scopes.

1. Work from one trusted local [CycloneDX JSON document](https://cyclonedx.org/use-cases/cryptographic-algorithm/), version 1.6 or 1.7. For example, [CBOMkit Action](https://github.com/cbomkit/cbomkit-action) publishes an overall `cbom.json` in its workflow artifact. Keep real inventories and reports private.
2. Run [the example command](../README.md#check-a-cyclonedx-cryptography-inventory) with your own inventory, evidence, artifact directory and CBOM. Remove the example date to use today's UTC date. Unmapped components appear in `cbom.unmapped`.
3. Review ownership and usage. For each confirmed assignment, add a `cbom_algorithms` array to the appropriate [inventory row](../examples/cbom-inventory.json). Copy the exact `bom-ref` and `name` from that document. A scope can cover multiple components, and a shared component can appear under multiple scopes.
4. Run the check again. Review `cbom.stale_mappings` when a component disappears, a reference changes or a name changes. References are local to a BOM. Reassess mappings on every export, even if the generator reuses the same labels.

The check traverses `components` and `metadata.component`, including nested components. It considers only `cryptographic-asset` components with `cryptoProperties.assetType` equal to `algorithm`. Use a document scoped to the migration. Unrelated algorithms will need review too. A BOM with no algorithm components, an algorithm without a reference or duplicate component references produces exit 2. Validate the full document separately.

The CLI exits 1 if any scope lacks evidence or the two sets of reference/name pairs differ. A scope's `ready` field describes only its evidence. The separate `cbom.complete` flag means the sets match. It cannot verify assignment accuracy, runtime usage, algorithm suitability or scan completeness. If a scanner combines several usages into a single component, the check cannot distinguish those usages.

## Reproduce the comparison

From the checkout, run the four synthetic cases with Python 3.9 or newer.

```sh
python3 -m unittest -v test_cbom.CBOMTests.test_name_only_comparison
```

Both comparisons receive the same algorithm records. The inventory maps one X25519 component with the reference `edge-kex`.

| CBOM change | Compare name sets | Compare reference/name pairs |
| --- | --- | --- |
| Unchanged | Pass | Pass |
| Add another X25519 component | Pass | Review |
| Replace the reference, keep X25519 | Pass | Review |
| Change the algorithm name | Review | Review |

Name matching missed two of three changes that warranted review. Pair matching flagged all three. The comparison uses a small constructed fixture and measures mapping differences only. A changed reference can reflect a new scanner run with no underlying deployment change.
