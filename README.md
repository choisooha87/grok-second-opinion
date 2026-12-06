# grok-second-opinion

Ask Grok for an independent second opinion on a git diff. The tool sends the diff and a strict reviewer prompt to your **locally installed Grok CLI**, then writes a structured report: verdict, findings with severity, quoted evidence, and a list of what could not be checked.

No API key, no paid API: it calls the `grok` command you already signed in to. Pure Python standard library.

## Why

When one AI writes a change, a second model should check it. A free-form review is easy to ignore, so this tool checks the reviewer too:

- Every finding must quote the diff. The tool verifies that each quoted line really appears in the diff and flags findings whose quote it cannot find.
- If the backend fails, the reply is not valid JSON, the diff is empty or too large, the result is **INCONCLUSIVE** (exit code 3), never a pass.
- Diffs that contain secret-like strings are not sent unless you say so.

## Install

Requires Python 3.9+, git, and the [Grok CLI](https://x.ai) signed in (`grok models` should list models).

```bash
git clone <this repo> && cd grok-second-opinion
pip install .          # or run without installing: PYTHONPATH=src python3 -m grok_second_opinion
```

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

See [examples/example-report.md](examples/example-report.md) for a real report on [examples/sample.diff](examples/sample.diff).

## Backend

The backend is any command that reads the prompt on **stdin** and prints the reply on **stdout**. The default is:

```
grok -p --no-memory --max-turns 1 --disable-web-search --permission-mode plan
```

These flags come from `grok --help` (Grok CLI 1.0.104): headless single turn, no cross-session memory, no web search, no edit permissions. The command runs in an empty temporary directory so the reviewer cannot read your working tree. Because of that, use absolute paths in a custom backend command. Override with `--backend "..."` or `GROK_SECOND_OPINION_BACKEND`. Tests use a mock backend (`tests/mock_backend.py`).

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The tests use a mock backend only, so they need neither Grok nor network. Live behaviour with the real Grok CLI was checked by hand on one tiny diff (the example above); there is no automated live test.

## Limitations

- **One model's opinion.** The reviewer sees only the diff: no other files, no test results, no execution. It can miss bugs and can be wrong. "No findings" is not proof of correctness.
- **The evidence check is line-level.** It confirms each quoted line exists in the diff. It does not confirm the explanation is right or that quoted lines are adjacent.
- **Secret detection is a short list of regexes.** It will miss many formats. The diff is sent to Grok's service, so review what you send.
- **Large diffs are refused** (`--max-bytes`, default 200000), not truncated.
- **Needs a Grok subscription/login and uses its quota.** A run takes tens of seconds. Usage limits and terms are set by xAI; this project does not check them.
- **Tied to the CLI's flags and reply behaviour.** Tested only against Grok CLI 1.0.104. Another version may change flags. The reviewer may also ignore the JSON-only instruction, in which case the report is inconclusive and shows the raw output.
- Not affiliated with or endorsed by xAI.

## License

MIT. See [LICENSE](LICENSE).
