# Sanitised command log

This repository does **not** ship the raw HPC run logs (`logs/*.log`, `*.err`, `*.out`) — they
are excluded by `.gitignore` because they are large and transient. The scientifically meaningful
content of those logs — the **verbatim command lines, tool versions and key parameters** — has
been curated into machine-readable tables that live in this repository:

| Where | What it contains |
|-------|------------------|
| `provenance/provenance_master.tsv` | timestamped key/value provenance for every pipeline step (472 rows): SOP checksums, command lines, DB fingerprints, measured parameters |
| `provenance/software_versions_and_commands.tsv` | per-tool version, verbatim run command, key parameters and the source log/script for each |
| `config/database_manifest.tsv` | database sources, accessions/versions, build commands |
| `provenance/contig_disposition_log.tsv` | contig screening two-pass Path-B disposition (reconciles to 734,281) |

## Sanitisation performed

- **No secrets present.** A scan for `sk-`, `API_KEY`, `AUTH_TOKEN`, `TOKEN`, `PASSWORD`,
  `SECRET`, `passwd`, `cookie`, `.ssh`, `private_key`, `id_rsa`, `ANTHROPIC`, `OPENAI` and
  `teamorouter` over all curated tables and scripts returned **no real credentials** (only
  false-positive substring matches in unrelated words and one protein sequence). See
  `../GITHUB_RELEASE_PACKAGE_REPORT.md` §Sensitive-information scan.
- **Absolute server paths are retained** in the command records because they document exactly
  what was run. They are not secrets. Guidance for adapting them to another machine is in
  `../docs/reproducibility_notes.md`.
- **Download URLs** for public databases (e.g. the Kaiju index S3 URL) are retained; they carry
  no tokens or credentials.
