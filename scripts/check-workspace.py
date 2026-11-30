#!/usr/bin/env python3
"""Check workspace consistency: engine pins, shared CLI workflow pins, site diagrams, and links.

Usage: python3 scripts/check-workspace.py

1. Engine pin: the four consumers pin rusty-conduit-engine identically, by tag
   (`tag = "vX.Y.Z"`) or, while the engine is untagged, by commit (`rev = "<sha>"`). The GUI
   docs and workflows name that pin: with a tag pin, the first version after
   rusty-conduit-engine on a line must be that tag; with a commit pin, every commit hash on such a line
   must be the pinned commit (full or abbreviated, at least 7 hex digits), at least one line
   must name it, and versions (for example the tag the pin will move to) are allowed.
   Skipped when the member repos are not cloned.
2. Shared CLI workflows: each CLI's ci.yml and release.yml call the engine's cli-ci.yml and
   cli-release.yml, all six at the same full commit SHA. Skipped when the CLIs are not cloned.
3. Site diagrams: site/img/ matches the output of scripts/site-diagrams.py.
4. Markdown links: relative links in README.md, docs/*.md and examples/**/*.md resolve.

Prints one line per check and exits 0 only when no check failed.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONSUMERS = ("rusty-conduit", "rusty-conduit-ssh", "rusty-conduit-switch", "rusty-conduit-gui")
CLI_WORKFLOWS = {"ci.yml": "cli-ci.yml", "release.yml": "cli-release.yml"}
GUI_DOCS = (
    "rusty-conduit-gui/README.md",
    "rusty-conduit-gui/docs/RELEASING.md",
    "rusty-conduit-gui/.github/workflows/ci.yml",
    "rusty-conduit-gui/.github/workflows/release.yml",
)
PIN = re.compile(
    r'rusty-conduit-engine\s*=\s*\{[^}]*\b(?:tag\s*=\s*"(v\d+\.\d+\.\d+)"|rev\s*=\s*"([0-9a-f]{7,40})")'
)
DOC_TAG = re.compile(r"rusty-conduit-engine.*?\b(v\d+\.\d+\.\d+)\b")
DOC_REV = re.compile(r"\b[0-9a-f]{7,40}\b")
USES = re.compile(r"uses:\s*jpbaking/rusty-conduit-engine/\.github/workflows/([\w.-]+)@(\S+)")
SHA = re.compile(r"^[0-9a-f]{40}$")
LINK = re.compile(r"\]\(([^)\s]+)\)")
SCHEME = re.compile(r"^[a-z]+:")


def fail(lines):
    for line in lines:
        print(line, file=sys.stderr)
    return False


def check_engine_pin():
    manifests = [ROOT / name / "Cargo.toml" for name in CONSUMERS]
    if not all(path.is_file() for path in manifests):
        print("SKIP engine pin: member repos not cloned (run scripts/bootstrap.sh)")
        return True
    tags = {}
    errors = []
    for path in manifests:
        rel = path.relative_to(ROOT).as_posix()
        match = PIN.search(path.read_text(encoding="utf-8"))
        if match:
            tags[rel] = match.group(1) or match.group(2)
        else:
            errors.append(f"{rel}: no rusty-conduit-engine tag or rev pin found")
    if errors:
        return fail(["FAIL engine pin"] + errors)
    expected = tags[f"{CONSUMERS[0]}/Cargo.toml"]
    if len(set(tags.values())) > 1:
        counts = {tag: list(tags.values()).count(tag) for tag in tags.values()}
        expected = max(counts, key=lambda tag: (counts[tag], tag == expected))
        for rel, tag in tags.items():
            if tag != expected:
                errors.append(f"{rel}: found {tag}, expected {expected}")
    by_rev = not expected.startswith("v")
    doc_lines = 0
    for rel in GUI_DOCS:
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"{rel}: missing")
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "rusty-conduit-engine" not in line:
                continue
            found = DOC_REV.findall(line) if by_rev else DOC_TAG.findall(line)[:1]
            if not found:
                continue
            doc_lines += 1
            for value in found:
                if (by_rev and not expected.startswith(value)) or (not by_rev and value != expected):
                    errors.append(f"{rel}:{number}: found {value}, expected {expected}")
    if by_rev and doc_lines == 0:
        errors.append(f"GUI docs and workflows: none names the pinned commit {expected[:7]}")
    if errors:
        return fail(["FAIL engine pin"] + errors)
    print(f"OK engine pin {expected} ({len(CONSUMERS)} consumers, {doc_lines} doc lines)")
    return True


def check_workflow_pin():
    paths = [
        (ROOT / cli / ".github" / "workflows" / caller, template)
        for cli in CONSUMERS[:3]
        for caller, template in CLI_WORKFLOWS.items()
    ]
    if not all(path.is_file() for path, _ in paths):
        print("SKIP shared CLI workflows: member repos not cloned (run scripts/bootstrap.sh)")
        return True
    pins = {}
    errors = []
    for path, template in paths:
        rel = path.relative_to(ROOT).as_posix()
        calls = USES.findall(path.read_text(encoding="utf-8"))
        if [name for name, _ in calls] != [template]:
            errors.append(f"{rel}: expected one call to the engine's {template}, found {calls or 'none'}")
            continue
        ref = calls[0][1]
        if not SHA.match(ref):
            errors.append(f"{rel}: {template}@{ref} is not a full commit SHA")
            continue
        pins[rel] = ref
    if len(set(pins.values())) > 1:
        errors += [f"{rel}: pins {ref}" for rel, ref in pins.items()]
        errors.append("all six calls must pin the same rusty-conduit-engine commit")
    if errors:
        return fail(["FAIL shared CLI workflows"] + errors)
    print(f"OK shared CLI workflows {next(iter(pins.values()))[:12]} ({len(pins)} calls)")
    return True


def check_site_diagrams():
    generate = subprocess.run(
        [sys.executable, "scripts/site-diagrams.py"], cwd=ROOT, capture_output=True, text=True
    )
    if generate.returncode != 0:
        return fail(["FAIL site diagrams: scripts/site-diagrams.py failed", generate.stderr.strip()])
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "site/img"], cwd=ROOT, capture_output=True, text=True
    )
    if status.returncode != 0:
        return fail(["FAIL site diagrams: git status failed", status.stderr.strip()])
    if status.stdout.strip():
        return fail(
            ["FAIL site diagrams: rerun scripts/site-diagrams.py and commit site/img"]
            + status.stdout.rstrip().splitlines()
        )
    print("OK site diagrams")
    return True


def check_markdown_links():
    files = [ROOT / "README.md"] + sorted((ROOT / "docs").glob("*.md"))
    files += sorted((ROOT / "examples").glob("**/*.md"))
    errors = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        for target in LINK.findall(path.read_text(encoding="utf-8")):
            if SCHEME.match(target) or target.startswith("#"):
                continue
            local = target.split("#", 1)[0]
            if not (path.parent / local).exists():
                errors.append(f"{rel}: broken link {target}")
    if errors:
        return fail(["FAIL markdown links"] + errors)
    print(f"OK markdown links ({len(files)} files)")
    return True


def main():
    results = [
        check_engine_pin(),
        check_workflow_pin(),
        check_site_diagrams(),
        check_markdown_links(),
    ]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
