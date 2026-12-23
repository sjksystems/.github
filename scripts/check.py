#!/usr/bin/env python3
"""Check the organization profile and shared policy files (Python 3 standard library only)."""
from __future__ import annotations

import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = [
    "profile/README.md",
    "SECURITY.md",
    "SUPPORT.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
]
PROFILE_MUST_HAVE = ["clevagent.io", "foragent.io", "givagent.io", "sjksystems/ca-guardbench", "sjksystems/homebrew-tap"]
CONTACTS = ["support@clevagent.io", "support@foragent.io", "support@givagent.io"]


def link_error(url: str) -> str | None:
    """Return an error for a dead link. Rate limits and server errors only warn."""
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 link-check"})
            with urllib.request.urlopen(req, timeout=15):
                return None
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                return f"dead link ({exc.code}): {url}"
            last = f"HTTP {exc.code}"
        except OSError as exc:
            last = str(exc)
        time.sleep(1 + attempt)
    print(f"warning: could not confirm {url} ({last})")
    return None


def main() -> int:
    errors = [f"missing file: {name}" for name in REQUIRED if not (ROOT / name).is_file()]
    files = [p for p in ROOT.rglob("*") if p.suffix in {".md", ".yml"} and ".git" not in p.relative_to(ROOT).parts[:1]]
    urls: set[str] = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        name = path.relative_to(ROOT)
        if "\u2014" in text or "\u2013" in text:
            errors.append(f"em or en dash in {name}")
        urls.update(u.rstrip(".,") for u in re.findall(r"https://[^\s)>\"'`]+", text))
        if path.suffix == ".md":
            for target in re.findall(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", text):
                if not (path.parent / target.split("#")[0]).exists():
                    errors.append(f"broken relative link in {name}: {target}")
    if not errors:
        profile = (ROOT / "profile/README.md").read_text(encoding="utf-8")
        errors += [f"profile is missing {item}" for item in PROFILE_MUST_HAVE if item not in profile]
        security = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
        errors += [f"SECURITY.md is missing {item}" for item in CONTACTS if item not in security]
    with ThreadPoolExecutor(max_workers=8) as pool:
        errors += [e for e in pool.map(link_error, sorted(urls)) if e]
    for error in errors:
        print(f"error: {error}")
    print(f"{len(files)} files, {len(urls)} links, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
