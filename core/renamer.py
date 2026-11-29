"""Build group-rename plans. Pure functions: nothing is renamed here."""
from __future__ import annotations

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
