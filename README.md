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

## Scope

Models the default Codex repository filename order. Each directory contributes its first nonempty regular file, checking AGENTS.override.md before AGENTS.md. The tool skips instruction symlinks and resolves target directories. It only compares filenames. It does not model global instructions, custom fallbacks, byte limits or semantic conflicts. It never runs an agent or sends data over the network.

[Codex instruction guide](https://developers.openai.com/codex/guides/agents-md/)

## Contributing

Run `python -m unittest -v` from this folder. Include a minimal example with fictional directory names when reporting a mismatch. Please keep private instructions out of issues.
