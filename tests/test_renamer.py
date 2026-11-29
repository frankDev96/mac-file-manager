from core.renamer import build_numbered_plan, build_replace_plan, resolve_conflicts


def test_numbered_plan_keeps_extension():
    plan = build_numbered_plan(["/x/a.jpg", "/x/b.png"], "Photo_{n:03}")
    assert plan == [("/x/a.jpg", "/x/Photo_001.jpg"), ("/x/b.png", "/x/Photo_002.png")]


def test_replace_plan_only_matching_names():
    plan = build_replace_plan(["/x/draft_1.txt", "/x/final.txt"], "draft", "v2")
    assert plan == [("/x/draft_1.txt", "/x/v2_1.txt")]


def test_conflicts_get_suffix(tmp_path):
    (tmp_path / "new.txt").write_text("exists")
    old = str(tmp_path / "old.txt")
    plan = resolve_conflicts([(old, str(tmp_path / "new.txt"))])
    assert plan == [(old, str(tmp_path / "new (2).txt"))]
