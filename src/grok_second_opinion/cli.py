from __future__ import annotations

import argparse
import os
import subprocess
import sys

from . import __version__
from .core import (
    DEFAULT_BACKEND,
    SEVERITIES,
    exit_code,
    find_secret_like,
    inconclusive,
    review,
    to_json,
    to_markdown,
)

DEFAULT_MAX_BYTES = 200_000


def get_diff(args) -> str:
    if args.stdin:
        return sys.stdin.read()
    cmd = ["git", "-C", args.repo, "diff", "--no-color"]
    if args.staged:
        cmd.append("--staged")
    if args.range:
        cmd.append(args.range)
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
    except FileNotFoundError:
        raise SystemExit("git is not installed or not on PATH")
    if proc.returncode != 0:
        raise SystemExit(f"git diff failed: {proc.stderr.strip()[:200]}")
    return proc.stdout


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="grok-second-opinion",
        description="Send a git diff to a local Grok CLI for an independent review and print an evidence-checked report.",
    )
    src = p.add_argument_group("diff source (default: unstaged changes in --repo)")
    src.add_argument("--staged", action="store_true", help="review `git diff --staged`")
    src.add_argument("--range", metavar="A..B", help="review `git diff A..B`")
    src.add_argument("--stdin", action="store_true", help="read a unified diff from stdin")
    src.add_argument("--repo", default=".", help="git repository to diff (default: current directory)")
    p.add_argument("--claim", help="what the change is supposed to do; the reviewer checks the diff against it")
    p.add_argument(
        "--backend",
        default=os.environ.get("GROK_SECOND_OPINION_BACKEND", DEFAULT_BACKEND),
        help="command that reads the prompt on stdin and prints the reply on stdout "
        "(env GROK_SECOND_OPINION_BACKEND). Default: %(default)s",
    )
    p.add_argument("--timeout", type=int, default=300, help="backend timeout in seconds (default 300)")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="refuse diffs larger than this (default %(default)s)")
    p.add_argument("--allow-secrets", action="store_true", help="send the diff even if it contains secret-like strings")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--output", "-o", help="write the report to this file instead of stdout")
    p.add_argument("--fail-on", choices=SEVERITIES, default="high", help="exit 1 if a finding is at or above this severity (default high)")
    p.add_argument("--version", action="version", version=__version__)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    diff = get_diff(args)
    if not diff.strip():
        rep = inconclusive("The diff is empty, so there was nothing to review.", backend=args.backend, note="empty_diff")
    elif len(diff.encode("utf-8", "replace")) > args.max_bytes:
        rep = inconclusive(
            f"The diff is larger than --max-bytes ({args.max_bytes}). It was not sent; split it and review the parts.",
            diff=diff, backend=args.backend, note="diff_too_large",
        )
    elif find_secret_like(diff) and not args.allow_secrets:
        rep = inconclusive(
            "The diff contains strings that look like secrets, so it was NOT sent to the backend. "
            "Remove them or pass --allow-secrets if you are sure.",
            diff=diff, backend=args.backend, note="secret_like_content",
        )
    else:
        rep = review(diff, args.backend, claim=args.claim, timeout=args.timeout)
    text = to_json(rep) if args.format == "json" else to_markdown(rep)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
    return exit_code(rep, args.fail_on)


if __name__ == "__main__":
    raise SystemExit(main())
