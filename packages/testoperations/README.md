# testoperations

Framework-agnostic, assertion-free composition functions over `testprotocols` capabilities. One module per coherent telco domain; functions return facts and raise on operational failures only — pass/fail decisions are the caller's job.

Where the contract refuses to guess, the interpretation lives here: which uplink carries traffic, which figures belong to one peer, or which link traffic prefers is a named, documented operation, so the reading is done once and visibly rather than inside each driver (`docs/archetypes/README.md`, "Nothing picked"). Such an operation follows the operation checks of proposal question 12 (`docs/proposals/README.md`, "Unambiguous members"): Cannot-tell values, The caller's choice and No mixed figures.

See the [monorepo README](../../README.md) for the full architecture.
