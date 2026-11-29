from core.organizer import build_extension_plan


def test_extension_plan_groups_by_extension():
    plan = build_extension_plan(["/src/a.PDF", "/src/README"], "/dst")
    assert plan == [
        ("/src/a.PDF", "/dst/pdf/a.PDF"),
        ("/src/README", "/dst/no_extension/README"),
    ]
