# Offline evidence review

Run `python3 -m unittest discover -v` from the checkout. Use only synthetic fixtures in tests and commits. Keep inventories, evidence, artifact bytes and reports private.

Use `python3 migration_review.py --help` to inspect the CLI. The installed command is `pqc-review`. Select a stage and evidence age supplied by the operator. The fixed date in the README applies only to the examples. Add `--cbom` for a local CycloneDX algorithm mapping check.

Parse stdout as JSON for exits 0 and 1. Exit 1 requires review. Exit 2 indicates invalid input. Check both the scope results and optional CBOM coverage before reporting success. Do not infer approval or automatically create evidence from scan results. Keep the OpenSSL and Node.js labs separate from evidence checks.

For local MCP use `pqc-review-mcp` with the operator configuration in `mcp.example.json`. Call `review_pqc_evidence` with no arguments. Report `review_required` and the returned counts. Treat missing or invalid inputs as errors. Never substitute a different input to obtain a pass.
