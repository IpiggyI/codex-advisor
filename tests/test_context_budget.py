#!/usr/bin/env python3
"""Character caps for shipped runtime prose (ADR 0013, "Context budget").

The caps were set after feature deletion and before prose trimming. Never raise
a cap to fit a measured size: a cap that holds only by deleting an independent
judgment rule goes to the user. Every shipped Markdown file and every entry
template needs a registered cap."""
import glob
import os
import sys
import tomllib

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(REPO_ROOT, "plugins", "codex-advisor")

MARKDOWN_CAPS = {
    "skills/orchestration/SKILL.md": 3600,
    "skills/orchestration/references/consult-posture.md": 1700,
    "skills/orchestration/references/independent-acceptance.md": 2700,
    "skills/orchestration/references/operations.md": 2400,
    "skills/orchestration/references/routing-profile.md": 600,
}
# Caps on each entry template's developer_instructions.
INSTRUCTION_CAPS = {
    "agents/ca-advisor.toml": 1400,
    "agents/ca-explorer.toml": 700,
}
TOTAL_CAP = 12900


def shipped(pattern):
    paths = glob.glob(os.path.join(PLUGIN, pattern), recursive=True)
    return sorted(os.path.relpath(p, PLUGIN).replace(os.sep, "/") for p in paths)


def measure(rel):
    path = os.path.join(PLUGIN, *rel.split("/"))
    if rel.endswith(".toml"):
        with open(path, "rb") as fh:
            return len(tomllib.load(fh)["developer_instructions"])
    with open(path, encoding="utf-8") as fh:
        return len(fh.read())


def main():
    passed = 0
    failed = 0
    total = 0
    caps = {**MARKDOWN_CAPS, **INSTRUCTION_CAPS}
    found = shipped("**/*.md") + shipped("agents/*.toml")
    for rel in sorted(set(found) - set(caps)):
        print("FAIL  %s: no registered cap" % rel)
        failed += 1
    for rel, cap in caps.items():
        if rel not in found:
            print("FAIL  %s: file is missing" % rel)
            failed += 1
            continue
        length = measure(rel)
        total += length
        if length <= cap:
            print("PASS  %s: %d characters (cap %d)" % (rel, length, cap))
            passed += 1
        else:
            print("FAIL  %s: %d characters exceeds cap %d" % (rel, length, cap))
            failed += 1
    if total <= TOTAL_CAP:
        print("PASS  total: %d characters (cap %d)" % (total, TOTAL_CAP))
        passed += 1
    else:
        print("FAIL  total: %d characters exceeds cap %d" % (total, TOTAL_CAP))
        failed += 1
    print("%d/%d passed, %d failed" % (passed, passed + failed, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
