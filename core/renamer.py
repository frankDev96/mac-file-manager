"""Build group-rename plans. Pure functions: nothing is renamed here."""
from __future__ import annotations

import re
from pathlib import Path


def build_numbered_plan(paths: list[str], pattern: str = "File_{n:03}", start: int = 1) -> list[tuple[str, str]]:
    """Return [(old_path, new_path)] using pattern with {n} placeholder.

    Keeps each file's original extension. Does not touch the filesystem.
    """
    plan = []
    for i, old in enumerate(paths, start=start):
        p = Path(old)
        new_name = pattern.format(n=i) + p.suffix
        plan.append((str(p), str(p.with_name(new_name))))
    return plan


_LEADING_NUMBER = re.compile(r"^(\d+)[_\-\s]+(.+)$")  # 01_Sthothram Natha -> 01, Sthothram Natha
_TRAILING_NUMBER = re.compile(r"^(.*?)\s*(\d+)$")       # En Maname 92 -> En Maname, 92


def _split_number(stem: str) -> tuple[str, str] | None:
    """Return (number, base) from a leading or trailing number, or None if there is none."""
    m = _LEADING_NUMBER.match(stem)
    if m and m.group(2).strip():
        return m.group(1), m.group(2).strip()
    m = _TRAILING_NUMBER.match(stem)
    if m and m.group(1).strip():
        return m.group(2), m.group(1).rstrip()
    return None


def build_prefix_plan(paths: list[str]) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    """Move each file's number to the front, zero-padded to 3 digits.

    "En Maname 92.mp3" -> "092_En Maname.mp3"; "01_Sthothram Natha.mp3" -> "001_Sthothram Natha.mp3".
    Returns (plan, skipped, unchanged):
      plan: [(old, new)] files that will be renamed.
      skipped: files with no number in the name.
      unchanged: files whose name already matches the target (e.g. 001_x.mp3).
    Does not touch the filesystem.
    """
    plan: list[tuple[str, str]] = []
    skipped: list[str] = []
    unchanged: list[str] = []
    for old in paths:
        p = Path(old)
        found = _split_number(p.stem)
        if found is None:
            skipped.append(str(p))
            continue
        number, base = found
        new = p.with_name(f"{int(number):03}_{base}{p.suffix}")
        if str(new) == str(p):
            unchanged.append(str(p))
            continue
        plan.append((str(p), str(new)))
    return plan, skipped, unchanged


def build_replace_plan(paths: list[str], find: str, replace: str) -> list[tuple[str, str]]:
    """Return [(old_path, new_path)] replacing `find` with `replace` in file names."""
    plan = []
    for old in paths:
        p = Path(old)
        if find and find in p.name:
            plan.append((str(p), str(p.with_name(p.name.replace(find, replace)))))
    return plan


def resolve_conflicts(plan: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Add a ' (2)', ' (3)'... suffix when a target name is already used.

    Avoids overwriting: a target that exists on disk or repeats in the plan is bumped.
    """
    used: set[str] = set()
    result = []
    for old, new in plan:
        target = Path(new)
        candidate = target
        counter = 2
        while str(candidate) in used or (candidate.exists() and str(candidate) != old):
            candidate = target.with_name(f"{target.stem} ({counter}){target.suffix}")
            counter += 1
        used.add(str(candidate))
        result.append((old, str(candidate)))
    return result
