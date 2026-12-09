import pandas as pd

from sentinel.data.prices_download import chunked
from sentinel.data.rebuild import build_universe
from sentinel.data.sources import parsers

HTML = """
<table><thead><tr><th>Symbol</th><th>Security</th></tr></thead>
<tbody><tr><td>AAA</td><td>Aaa</td></tr><tr><td>BRK.B</td><td>Berkshire</td></tr></tbody></table>
"""


def test_current_parser_and_yahoo_symbol() -> None:
    assert parsers.parse_sp500_current(HTML) == ["AAA", "BRK.B"]
    assert parsers.to_yahoo_symbol("BRK.B") == "BRK-B"


def test_chunked() -> None:
    assert chunked(["a", "b", "c"], 2) == [["a", "b"], ["c"]]


def test_build_universe_includes_vanished_names() -> None:
    changes = pd.DataFrame(
        {
            "date": pd.to_datetime(["2010-06-01", "2012-01-01"]),
            "added": ["NEW", "NEWER"],
            "removed": ["OLD", "NEW"],
        }
    )
    initial, ever = build_universe(["NEWER", "KEEP"], changes, pd.Timestamp("2010-01-01"))
    assert initial == {"OLD", "KEEP"}
    assert {"OLD", "NEW", "NEWER", "KEEP"} == set(ever)


def test_renamed_member_is_not_a_member_before_it_joined() -> None:
    from sentinel.data.universe import apply_renames, reconstruct_members_at

    # Facebook joined as FB in 2013 and is META today; the log never records the rename.
    changes = pd.DataFrame(
        {"date": pd.to_datetime(["2013-12-23"]), "added": ["FB"], "removed": ["OLD"]}
    )
    before = reconstruct_members_at({"META", "KEEP"}, changes, pd.Timestamp("2010-01-01"))
    assert "META" in before  # the bug: a phantom member three years early
    fixed = reconstruct_members_at(
        {"META", "KEEP"}, apply_renames(changes), pd.Timestamp("2010-01-01")
    )
    assert fixed == {"KEEP", "OLD"}


def test_stray_table_characters_are_stripped() -> None:
    from sentinel.data.universe import apply_renames

    changes = pd.DataFrame(
        {"date": pd.to_datetime(["2013-12-02"]), "added": ["ALLE |"], "removed": ["JCP |"]}
    )
    out = apply_renames(changes)
    assert out.loc[0, "added"] == "ALLE"
    assert out.loc[0, "removed"] == "JCP"


def test_reused_ticker_is_renamed_only_before_the_swap() -> None:
    from sentinel.data.universe import apply_renames

    changes = pd.DataFrame(
        {
            "date": pd.to_datetime(["2014-05-01", "2016-04-08", "2022-06-21"]),
            "added": ["UA", "UA.C", None],
            "removed": [None, None, "UA"],
        }
    )
    out = apply_renames(changes)
    assert list(out["added"][:2]) == ["UAA", "UA"]
    assert out.loc[2, "removed"] == "UA"
