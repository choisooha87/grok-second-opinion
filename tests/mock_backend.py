"""Mock backend for tests. Reads the prompt on stdin; behaviour chosen by MOCK_MODE.

Modes:
  good          valid JSON with one verifiable finding (evidence copied from the diff)
  fake          valid JSON whose evidence is NOT in the diff
  fenced        JSON wrapped in a code fence and prose
  garbage       not JSON
  fail          exit 1
  empty         exit 0 with no output
  echo          print the prompt back (for prompt-content tests)
  passwrong     verdict "pass" but with a finding
  issuesempty   verdict "issues" with an empty findings list
  bytes         valid JSON preceded by invalid UTF-8 bytes
  sleep         wait 10 seconds before answering (for timeout tests)
"""
import json
import os
import re
import sys
import time

prompt = sys.stdin.read()
mode = os.environ.get("MOCK_MODE", "good")
match = re.search(r"=== DIFF START[^\n]*===\n(.*?)=== DIFF END[^\n]*===", prompt, re.S)
diff = match.group(1) if match else prompt
added = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
quote = added[0] if added else "n/a"

if mode == "echo":
    sys.stdout.write(prompt)
elif mode == "fail":
    sys.stderr.write("boom: simulated failure\n")
    sys.exit(1)
elif mode == "empty":
    pass
elif mode == "sleep":
    time.sleep(10)
    sys.stdout.write("{}")
elif mode == "garbage":
    sys.stdout.write("I think this looks fine!")
elif mode == "issuesempty":
    sys.stdout.write(json.dumps({"verdict": "issues", "summary": "no details",
                                 "findings": [], "not_checked": []}))
else:
    finding = {"severity": "high", "title": "Mock finding", "file": "a.py",
               "evidence": quote, "explanation": "mock"}
    if mode == "fake":
        finding["evidence"] = "this text is not anywhere in the diff"
    obj = {"verdict": "issues", "summary": "mock summary", "findings": [finding],
           "not_checked": ["runtime behaviour"]}
    if mode == "passwrong":
        obj["verdict"] = "pass"
    text = json.dumps(obj)
    if mode == "fenced":
        text = "Here is my review:\n```json\n" + text + "\n```\nHope that helps."
    if mode == "bytes":
        sys.stdout.buffer.write(b"\xff\xfe" + text.encode("utf-8"))
    else:
        sys.stdout.write(text)
