#!/usr/bin/env python3
"""Validate skill structure, frontmatter, relative links, plugin.json, and README claims."""

from __future__ import annotations

import json
import pathlib
import re
import sys


REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_ROOT = REPO_ROOT / "skills" / "quality-engineering"
SKILL_MD = SKILL_ROOT / "SKILL.md"
PLUGIN_JSON = REPO_ROOT / "plugin.json"
README_MD = REPO_ROOT / "README.MD"

ALLOWED_PLUGIN_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "author",
    "homepage",
    "repository",
    "logo",
    "suggestedPrompts",
    "disabled",
}


def check_frontmatter(text: str, errors: list[str]) -> None:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        errors.append("SKILL.md is missing YAML frontmatter block.")
        return
    fm = match.group(1)
    if not re.search(r"^name:\s*quality-engineering\s*$", fm, re.M):
        errors.append("SKILL.md frontmatter must declare `name: quality-engineering`.")
    if not re.search(r"^description:\s*\S+", fm, re.M):
        errors.append("SKILL.md frontmatter is missing a non-empty `description`.")


def check_plugin_json(errors: list[str]) -> None:
    if not PLUGIN_JSON.exists():
        errors.append("Missing plugin.json at repository root.")
        return
    try:
        data = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in plugin.json: {exc}")
        return

    unexpected = set(data.keys()) - ALLOWED_PLUGIN_KEYS
    if unexpected:
        errors.append(f"Unexpected top-level keys in plugin.json: {sorted(unexpected)}")
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        errors.append("plugin.json `name` must be a non-empty string.")
    if not isinstance(data.get("description"), str) or not data["description"].strip():
        errors.append("plugin.json `description` must be a non-empty string.")
    prompts = data.get("suggestedPrompts")
    if prompts is not None and (not isinstance(prompts, list) or len(prompts) > 3):
        errors.append("plugin.json `suggestedPrompts` must be a list of at most 3 items.")


def check_links_and_structure(errors: list[str]) -> tuple[int, int]:
    if not SKILL_MD.exists():
        errors.append("Missing skills/quality-engineering/SKILL.md.")
        return 0, 0

    skill_text = SKILL_MD.read_text(encoding="utf-8")
    check_frontmatter(skill_text, errors)

    all_md = sorted(SKILL_ROOT.rglob("*.md"))
    non_md = [p for p in SKILL_ROOT.rglob("*") if p.is_file() and p.suffix != ".md"]
    if non_md:
        errors.append(f"Unexpected non-Markdown files inside skill directory: {[str(p.relative_to(REPO_ROOT)) for p in non_md]}")

    linked_from_skill: set[pathlib.Path] = set()
    for md_file in all_md:
        content = md_file.read_text(encoding="utf-8")
        if not content.strip():
            errors.append(f"Empty Markdown file: {md_file.relative_to(REPO_ROOT)}")
        for m in re.finditer(r"\[[^\]]+\]\((\.[^)]+)\)", content):
            raw_target = m.group(1).split("#")[0]
            target = (md_file.parent / raw_target).resolve()
            if not target.exists():
                errors.append(f"Broken relative link in {md_file.relative_to(REPO_ROOT)}: {m.group(1)}")
            elif md_file.resolve() == SKILL_MD.resolve():
                linked_from_skill.add(target)

    support_files = {p.resolve() for p in all_md if p.resolve() != SKILL_MD.resolve()}
    orphans = sorted(str(p.relative_to(SKILL_ROOT.resolve())) for p in (support_files - linked_from_skill))
    if orphans:
        errors.append(f"Supporting files not linked from SKILL.md: {orphans}")

    ref_files = list((SKILL_ROOT / "references").rglob("*.md"))
    standards_dir = SKILL_ROOT / "references" / "standards"
    for std_file in sorted(standards_dir.glob("*.md")):
        if "Last Verified:" not in std_file.read_text(encoding="utf-8"):
            errors.append(f"Missing `Last Verified:` stamp in {std_file.relative_to(REPO_ROOT)}")

    return len(all_md), len(ref_files)


def check_readme(ref_count: int, errors: list[str]) -> None:
    if not README_MD.exists():
        errors.append("Missing README.MD.")
        return

    readme_text = README_MD.read_text(encoding="utf-8")
    for m in re.finditer(r"\[[^\]]+\]\((\.[^)]+)\)", readme_text):
        raw_target = m.group(1).split("#")[0]
        target = (README_MD.parent / raw_target).resolve()
        if not target.exists():
            errors.append(f"Broken relative link in README.MD: {m.group(1)}")

    count_match = re.search(r"(\d+)\s+modular guides", readme_text)
    if not count_match:
        errors.append("README.MD does not advertise `<N> modular guides`.")
    elif int(count_match.group(1)) != ref_count:
        errors.append(f"README.MD advertises {count_match.group(1)} modular guides, found {ref_count} reference files.")


def main() -> int:
    errors: list[str] = []
    check_plugin_json(errors)
    total_md, ref_count = check_links_and_structure(errors)
    check_readme(ref_count, errors)

    if errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"VALIDATION PASSED: {total_md} skill files ({ref_count} references), plugin.json, and README.MD verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
