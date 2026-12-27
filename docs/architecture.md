# Architecture

The CLI parses one local JSON document and delegates to a deterministic project-specific evaluator. Findings are serialized as structured JSON on stdout. Exit status allows local scripts and CI to distinguish pass, findings and invalid input.

The repository uses synthetic fixtures at two boundaries. Unit tests call the evaluator, while process tests run the checked-in CLI. No product server or cloud service is required for these paths.

The [R07](../ROADMAP.md) schedule resolver works offline from a versioned TZif snapshot. Go independently searches UTC candidates for the modern whole-minute offsets in the shared tests. Planned stack includes Go, IANA TZDB and Java, Python and TypeScript fixture runners. [ADR 0001](adr/0001-local-evidence.md) records the offline boundary for the proof of concept.
