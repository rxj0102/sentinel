"""Point-in-time index membership built from an index change log."""

from __future__ import annotations

import pandas as pd

# Companies that entered the index under one ticker and later changed it. The public change log
# records the ticker in use on the day of each change and never records the rename itself, so
# rolling back from today's list would keep the new ticker as a member before the company joined
# and never see the old one. Each entry maps a ticker as written in the change log to the
# ticker the same company used later, which is the one the price source knows. applies_before
# is set only where the old ticker was later reused by another share class.
# (old ticker, new ticker, applies to change log rows dated before this day or None)
TICKER_RENAMES: tuple[tuple[str, str, str | None], ...] = (
    ("LUK", "JEF", None),  # Leucadia National, later Jefferies Financial Group
    ("TSO", "ANDV", None),  # Tesoro, later Andeavor
    ("JEC", "J", None),  # Jacobs Engineering, later Jacobs Solutions
    ("COG", "CTRA", None),  # Cabot Oil and Gas, later Coterra Energy
    ("HRS", "LHX", None),  # Harris, later L3Harris
    ("PCLN", "BKNG", None),  # Priceline, later Booking Holdings
    ("JOYG", "JOY", None),  # Joy Global
    ("DLPH", "APTV", None),  # Delphi Automotive, later Aptiv
    ("KORS", "CPRI", None),  # Michael Kors, later Capri Holdings
    ("FB", "META", None),  # Facebook, later Meta Platforms
    ("RE", "EG", None),  # Everest Re, later Everest Group
    ("FLT", "CPAY", None),  # FleetCor, later Corpay
    ("CDAY", "DAY", None),  # Ceridian, later Dayforce
    ("SATS", "ECHO", None),  # EchoStar
    ("UA", "UAA", "2016-12-07"),  # Under Armour class A, before the share class swap
    ("UA.C", "UA", None),  # Under Armour class C, UA after the swap
)


def clean_ticker(t: object) -> object:
    """Strip whitespace and stray table characters (the change log has entries like ALLE |)."""
    if not isinstance(t, str):
        return t
    out = t.replace("|", "").strip()
    return out or None


def apply_renames(changes: pd.DataFrame) -> pd.DataFrame:
    """Rewrite change log tickers to the ticker each company used later (see TICKER_RENAMES)."""
    out = changes.copy()
    for col in ("added", "removed"):
        out[col] = out[col].map(clean_ticker).astype("object")
        for old, new, before in TICKER_RENAMES:
            hit = out[col] == old
            if before is not None:
                hit &= out["date"] < pd.Timestamp(before)
            out.loc[hit, col] = new
        out[col] = out[col].where(out[col].notna(), None)
    return out


def reconstruct_members_at(
    current: set[str], changes: pd.DataFrame, as_of: pd.Timestamp
) -> set[str]:
    """Roll the change log backwards from today to recover membership on as_of.

    A change dated d takes effect on d. Undoing every change with date > as_of leaves the
    set of members on as_of. Gaps in the public change log make this an approximation, so
    callers should compare the result size against the expected index size.
    """
    members = set(current)
    later = changes[changes["date"] > as_of].sort_values("date", ascending=False)
    for row in later.itertuples(index=False):
        if isinstance(row.added, str):
            members.discard(row.added)
        if isinstance(row.removed, str):
            members.add(row.removed)
    return members


def membership_matrix(
    initial: set[str],
    initial_date: pd.Timestamp,
    changes: pd.DataFrame,
    calendar: pd.DatetimeIndex,
    tickers: list[str] | None = None,
) -> pd.DataFrame:
    """Boolean frame (calendar x tickers), True when a ticker is an index member that day."""
    events = changes[changes["date"] > initial_date].sort_values("date")
    universe = set(initial)
    for col in ("added", "removed"):
        universe |= {t for t in events[col].dropna() if isinstance(t, str)}
    cols = sorted(universe) if tickers is None else tickers
    state = pd.DataFrame(False, index=calendar, columns=cols)
    for t in initial & set(cols):
        state[t] = True
    for row in events.itertuples(index=False):
        mask = state.index >= row.date
        if isinstance(row.added, str) and row.added in state.columns:
            state.loc[mask, row.added] = True
        if isinstance(row.removed, str) and row.removed in state.columns:
            state.loc[mask, row.removed] = False
    return state


def membership_from_meta(
    meta: dict[str, object], changes: pd.DataFrame, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """Membership matrix from the meta file and an already guarded change log.

    The caller must clip changes to the development window first, a change dated inside the
    holdout reveals holdout period information.
    """
    initial = meta["initial_members"]
    assert isinstance(initial, list)
    return membership_matrix(
        set(initial), pd.Timestamp(str(meta["initial_date"])), changes, calendar
    )


def mask_to_members(signal: pd.DataFrame, membership: pd.DataFrame) -> pd.DataFrame:
    """NaN out signal values for names that are not index members that day.

    Without this, ranking would include names that had not yet joined the index, which is a
    look-ahead in the universe.
    """
    member = membership.reindex(index=signal.index, columns=signal.columns).fillna(False)
    return signal.where(member.astype(bool))
