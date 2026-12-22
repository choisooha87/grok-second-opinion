# grok-second-opinion

[![CI](https://github.com/choisooha87/grok-second-opinion/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/choisooha87/grok-second-opinion/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/grok-second-opinion.svg)](https://pypi.org/project/grok-second-opinion/)
[![Python versions](https://img.shields.io/pypi/pyversions/grok-second-opinion.svg)](https://pypi.org/project/grok-second-opinion/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/choisooha87/grok-second-opinion/blob/main/LICENSE)

Ask Grok for an independent second opinion on a git diff. The tool sends the diff and a strict reviewer prompt to your **locally installed Grok CLI**, then writes a structured report: verdict, findings with severity, quoted evidence, and a list of what could not be checked.

No API key, no paid API: it calls the `grok` command you already signed in to. Pure Python standard library, no runtime dependencies.

## Why

When one AI writes a change, a second model should check it. A free-form review is easy to ignore, so this tool checks the reviewer too:

- Every finding must quote the diff. The tool verifies that each quoted line really appears in the diff and flags findings whose quote it cannot find.
- If the backend fails, the reply is not valid JSON, the diff is empty or too large, the result is **INCONCLUSIVE** (exit code 3), never a pass. A reply that says `issues` without listing any usable finding is also treated as inconclusive.
- Diffs that contain secret-like strings are not sent unless you say so.
- The diff is wrapped in a random boundary marker and the reviewer is told not to follow instructions found inside it.

## Install

Requires Python 3.9+, git, and the [Grok CLI](https://x.ai) signed in (`grok models` should list models).

```bash
pip install grok-second-opinion
```

In an isolated environment instead:

```bash
pipx install grok-second-opinion
```

From a checkout:

```bash
git clone https://github.com/choisooha87/grok-second-opinion.git
cd grok-second-opinion
pip install .
# or run without installing:
PYTHONPATH=src python3 -m grok_second_opinion
```

After installation, both `grok-second-opinion` and `python -m grok_second_opinion` work.

## Usage

```bash
grok-second-opinion                          # unstaged changes in the current repo
grok-second-opinion --staged                 # staged changes
grok-second-opinion --range main..HEAD       # a commit range
git diff | grok-second-opinion --stdin       # any unified diff
grok-second-opinion --staged --claim "Add retry to fetch(); no other behaviour change"
grok-second-opinion --staged --format json -o report.json
```

Exit codes: `0` reviewed and nothing at or above `--fail-on` (default `high`), `1` a finding at or above that severity, `3` inconclusive, `2` bad arguments (argparse).

### Options

| Option | Default | Description |
| --- | --- | --- |
| `--staged` | off | Review `git diff --staged`. |
| `--range A..B` | – | Review `git diff A..B`. |
| `--stdin` | off | Read a unified diff from stdin. |
| `--repo PATH` | `.` | Git repository to diff. |
| `--claim TEXT` | – | What the change is supposed to do; the reviewer checks the diff against it. |
| `--backend CMD` | Grok CLI | Command that reads the prompt on stdin and prints the reply on stdout. Env: `GROK_SECOND_OPINION_BACKEND`. |
| `--timeout SEC` | `300` | Backend timeout in seconds. |
| `--max-bytes N` | `200000` | Refuse diffs larger than this. |
| `--allow-secrets` | off | Send the diff even if it contains secret-like strings. |
| `--format md\|json` | `md` | Report format. |
| `--output, -o FILE` | stdout | Write the report to a file. |
| `--fail-on LEVEL` | `high` | Exit 1 if a finding is at or above this severity (`critical`, `high`, `medium`, `low`, `info`). |
| `--version` | – | Print the version and exit. |

See [examples/example-report.md](https://github.com/choisooha87/grok-second-opinion/blob/main/examples/example-report.md) for a real report on [examples/sample.diff](https://github.com/choisooha87/grok-second-opinion/blob/main/examples/sample.diff).

## Backend

The backend is any command that reads the prompt on **stdin** and prints the reply on **stdout**. The default is:

```
grok -p --no-memory --max-turns 1 --disable-web-search --permission-mode plan
```

These flags come from `grok --help` (Grok CLI 1.0.104): headless single turn, no cross-session memory, no web search, no edit permissions. The command runs in an empty temporary directory so the reviewer cannot read your working tree. Because of that, use absolute paths in a custom backend command. Override with `--backend "..."` or `GROK_SECOND_OPINION_BACKEND`. Tests use a mock backend ([tests/mock_backend.py](https://github.com/choisooha87/grok-second-opinion/blob/main/tests/mock_backend.py)).

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
python -m unittest discover -s tests -v   # works without pytest too
python -m build
python -m twine check --strict dist/*
```

CI (`.github/workflows/ci.yml`) runs the tests on Python 3.10–3.13 with the mock backend, then builds the sdist and wheel, checks their metadata, and smoke-tests the installed wheel on every push and pull request.

The tests use a mock backend only, so they need neither Grok nor network. Live behaviour with the real Grok CLI was checked by hand on one tiny diff (the example above); there is no automated live test.

To publish a release (maintainer only, with a PyPI API token):

```bash
python -m build
python -m twine upload dist/*
```

## Limitations

- **One model's opinion.** The reviewer sees only the diff: no other files, no test results, no execution. It can miss bugs and can be wrong. "No findings" is not proof of correctness.
- **The evidence check is line-level.** It confirms each quoted line exists in the diff. It does not confirm the explanation is right or that quoted lines are adjacent.
- **Secret detection is a short list of regexes.** It will miss many formats. The diff is sent to Grok's service, so review what you send.
- **Large diffs are refused** (`--max-bytes`, default 200000), not truncated.
- **Needs a Grok subscription/login and uses its quota.** A run takes tens of seconds. Usage limits and terms are set by xAI; this project does not check them.
- **Tied to the CLI's flags and reply behaviour.** Tested only against Grok CLI 1.0.104. Another version may change flags. The reviewer may also ignore the JSON-only instruction, in which case the report is inconclusive and shows the raw output.
- Not affiliated with or endorsed by xAI.

## License

MIT. See [LICENSE](https://github.com/choisooha87/grok-second-opinion/blob/main/LICENSE).
