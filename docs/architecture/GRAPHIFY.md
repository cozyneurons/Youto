# Code graph (Graphify)

`graphify-out/` holds a knowledge graph of the Youto codebase built by
[Graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0, PyPI package `graphifyy`).
Files, classes, functions, components and imports are nodes; `imports`, `calls`, `uses`,
`inherits` are edges. Agents (and people) can look things up in the graph instead of reading
many files.

It is **free and local**: we build in code-only mode, which parses source with tree-sitter on
your machine. No LLM, no API key, nothing is sent anywhere.

## What is committed

| File | Size | What |
|---|---|---|
| `graphify-out/graph.json` | ~2 MB | The full graph. All `graphify` query commands read this. |
| `graphify-out/GRAPH_REPORT.md` | ~30 KB | Most-connected nodes, subsystems, surprising links, import cycles. |

Not committed (`.gitignore`): `graph.html` (interactive viewer, ~2 MB, rebuild it locally),
`cache/`, `manifest.json`, `.graphify_*` state files.

`graph.json` is rewritten whole on every rebuild, so a big diff to it in a PR is expected.
The `check-added-large-files` pre-commit hook skips it.

## Install (once)

Needs Python 3.11+. Pin the version so everyone builds the same format.

```bash
pipx install 'graphifyy==0.9.130'     # or: uv tool install 'graphifyy==0.9.130'
```

No install? Run any command through uv: `uvx --from 'graphifyy==0.9.130' graphify <command>`.

Optional: `graphify install` adds the `/graphify` skill to your own Claude Code (`~/.claude`).
We deliberately did **not** run `graphify claude install` in the repo: it adds PreToolUse hooks
to `.claude/settings.json` that hard-code the local path of your graphify binary, which breaks
for everyone else and in cloud sessions.

## Regenerate (after code changes)

From the repo root:

```bash
GRAPHIFY_BACKEND=none graphify update .
```

`GRAPHIFY_BACKEND=none` guarantees no LLM backend is used even if an API key such as
`GEMINI_API_KEY` is set in your shell (Graphify auto-detects keys otherwise). First build from
scratch:

```bash
GRAPHIFY_BACKEND=none graphify extract . --code-only
GRAPHIFY_BACKEND=none graphify update .        # writes GRAPH_REPORT.md + graph.html with named subsystems
```

Check freshness: `GRAPH_REPORT.md` shows "Built from commit"; compare with `git rev-parse HEAD`.

## Use it

```bash
graphify explain "get_current_user"          # a node, its file:line and every connection
graphify path "CoursePage.tsx" "useAuthStore" # shortest link between two things
graphify query "how does a quiz get generated?" # scoped subgraph for a question
graphify callers get_or_generate_quiz        # who calls it (file:line)
graphify importers backend/app/services/youtube_service.py
```

When a name is ambiguous (e.g. `Course` is a model, a TS type and test fixtures), the command
lists the candidates with their ids; pass the id instead.

Open `graphify-out/graph.html` in a browser (after a local rebuild) to explore it visually.

## Not included

- Docs, images and PDFs (`--code-only` skips them; including them needs an LLM).
- `.env*` files (Graphify skips them as sensitive).
- Subsystem names come from each cluster's hub file, not from an LLM, so some are plain
  (e.g. `main.py`).
