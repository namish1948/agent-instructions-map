# Agent Instructions Map

Why does a coding agent follow different instructions inside a subdirectory? Compare the repository instruction files for two working directories without printing their contents.

## Try it in a minute

Download instructions.py or clone this repository. Use Python 3.9+ with no packages or API keys. From the clone, run the bundled example.

```sh
python instructions.py --root example --diff . app
```

Expected output

```text
removed
  (none)
added
  app/AGENTS.override.md
```

For your own repository, replace the root path and directory names.

```sh
python instructions.py --root /path/to/repo . src tests
python instructions.py --root /path/to/repo --diff src tests --json
```

The first command lists files from root to leaf. The second shows changes when moving from src to tests. Use JSON for scripts. A missing directory or a path outside the root exits with status 2.

## Why was AGENTS.md skipped?

Run `python instructions.py --root example --explain app` to see each candidate
from the root through the target. For example, a nonempty override in the
same directory produces `AGENTS.md (shadowed by override)`. Empty overrides
allow the regular file to be selected. Other reasons include missing files,
symlinks and non-file paths. The report contains paths and reasons only.

Add `--json` for a mapping from each target to its candidate paths and reasons.
Use `--diff` separately to compare selected paths.

## Custom fallback filenames

If your Codex configuration lists `project_doc_fallback_filenames`, pass
the same filenames in the same order. This checks candidates after
`AGENTS.override.md` and `AGENTS.md`.

```sh
python instructions.py --root example --fallback TEAM_GUIDE.md --fallback .agents.md --diff . support
```

Expected addition: `support/TEAM_GUIDE.md`. Use `--explain` with the
same flags to see why a fallback was selected or skipped. Only filenames
are accepted, not paths. The tool does not read your Codex configuration;
the flags model the list you specify.

## Estimate the instruction byte budget

Codex documents a configurable project instruction limit, with 32768 bytes
(32 KiB) as the default in its [instruction discovery guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md).
Compare the metadata sizes of selected repository files against your own
budget:

```sh
python instructions.py --root example --budget 32768 . app
python instructions.py --root example --budget 32 app --json
```

The report lists each selected path, its raw byte length and cumulative
size, total bytes, available bytes or overage, and the first file whose
cumulative size exceeds the budget. Use a small budget in the fictional
example to see an overage. Add `--fallback` flags if configured. An overage
is diagnostic and exits normally; invalid arguments or inaccessible paths
exit with status 2. JSON is a mapping by target directory.

This is a **metadata-only estimate**, not a simulation of Codex truncation or
proof of which instructions entered an actual session. The calculation
does not read file text, account for whitespace handling or prompt separators,
read global guidance, or load configuration. It excludes shadowed and empty
files and skipped symlinks. Use it for stable local repositories; if files
change during discovery the snapshot may be stale.

## Scope

Models the default Codex repository filename order. Each directory contributes its first nonempty regular file, checking AGENTS.override.md before AGENTS.md. The tool skips instruction symlinks and resolves target directories. It reports filenames and optional raw byte lengths. It models explicitly supplied fallback filenames but does not read global instructions, load configuration, predict exact truncation or analyze semantic conflicts. It never runs an agent or sends data over the network.

[Codex instruction guide](https://developers.openai.com/codex/guides/agents-md/)

## Contributing

Run `python -m unittest -v` from this folder. Include a minimal example with fictional directory names when reporting a mismatch. Please keep private instructions out of issues.
