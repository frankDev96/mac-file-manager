from core.renamer import build_numbered_plan, build_prefix_plan, build_replace_plan, resolve_conflicts


def test_prefix_moves_trailing_number_to_front():
    plan, skipped, _ = build_prefix_plan(["/x/En Maname 92.mp3"])
    assert plan == [("/x/En Maname 92.mp3", "/x/092_En Maname.mp3")]
    assert skipped == []


def test_prefix_pads_small_numbers_and_keeps_extension():
    plan, _, _ = build_prefix_plan(["/x/Track 7.flac"])
    assert plan == [("/x/Track 7.flac", "/x/007_Track.flac")]


def test_prefix_accepts_leading_number():
    plan, skipped, _ = build_prefix_plan(["/x/01_Sthothram Natha.mp3", "/x/02_Sthothrame Sthothram.mp3"])
    assert plan == [
        ("/x/01_Sthothram Natha.mp3", "/x/001_Sthothram Natha.mp3"),
        ("/x/02_Sthothrame Sthothram.mp3", "/x/002_Sthothrame Sthothram.mp3"),
    ]
    assert skipped == []


def test_prefix_reports_already_named_files_as_unchanged():
    plan, skipped, unchanged = build_prefix_plan(["/x/001_x.mp3"])
    assert plan == []
    assert skipped == []
    assert unchanged == ["/x/001_x.mp3"]


def test_prefix_skips_names_without_number():
    plan, skipped, _ = build_prefix_plan(["/x/Intro.mp3", "/x/Song 3.mp3"])
    assert plan == [("/x/Song 3.mp3", "/x/003_Song.mp3")]
    assert skipped == ["/x/Intro.mp3"]


def test_numbered_plan_keeps_extension():
    plan = build_numbered_plan(["/x/a.jpg", "/x/b.png"], "Photo_{n:03}")
    assert plan == [("/x/a.jpg", "/x/Photo_001.jpg"), ("/x/b.png", "/x/Photo_002.png")]


def test_replace_plan_only_matching_names():
    plan = build_replace_plan(["/x/draft_1.txt", "/x/final.txt"], "draft", "v2")
    assert plan == [("/x/draft_1.txt", "/x/v2_1.txt")]


def test_prefix_preview_matches_rename_on_conflict(tmp_path):
    (tmp_path / "092_En Maname.mp3").write_text("exists")
    old = str(tmp_path / "En Maname 92.mp3")
    plan, _, _ = build_prefix_plan([old])
    plan = resolve_conflicts(plan)
    assert plan == [(old, str(tmp_path / "092_En Maname (2).mp3"))]


def test_conflicts_get_suffix(tmp_path):
    (tmp_path / "new.txt").write_text("exists")
    old = str(tmp_path / "old.txt")
    plan = resolve_conflicts([(old, str(tmp_path / "new.txt"))])
    assert plan == [(old, str(tmp_path / "new (2).txt"))]
