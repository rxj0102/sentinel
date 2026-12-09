# REAL-DATA GATE

Tracked in GitHub issue 1 of this repo.

Status: OPEN

Scope, added by Amendment 3 of docs/hypotheses.md on 2026-11-15: the gate covers every stock-level result. The first real rebuild failed conditions 1 and 2 below; see the status note under them. Findings from the survivorship report itself and from the published portfolios track live under evidence/ and may be cited while the gate is open. Stock-level backtests were run once on the survivor-only data on 2026-11-15 to exercise the pipeline; they are registered in validation/trial_log.csv and are not reported anywhere.

While the status above is OPEN, no signal result, figure, or number from Phase 2 onward may appear in any doc. CI enforces this with sentinel docs-check.

The gate closes only when all three hold, and only the sponsor changes the status line:

1. The real-data survivorship report exists, produced by a local rebuild on real data.
2. The monthly index membership count reconciles to about 500, with gaps documented.
3. Price coverage: in every year of the development window, at most 5 percent of index member days lack a price (`max_missing_frac` in src/sentinel/data/quality.py, the threshold the survivorship report already uses for its restricted sample).

Condition 3 was added on 2026-12-09 by the sponsor, after the rename fix made condition 2 pass, and before any stock-level result was looked at. Conditions 1 and 2 alone could be met by data with a large survivorship hole, which is exactly what this gate exists to stop. Status on 2026-12-09: conditions 1 and 2 hold; condition 3 fails in all 18 years (37.7 percent in 2005, 6.4 percent in 2022, evidence/data_quality/data_quality_coverage_by_year.csv). The gate stays open.

How findings are cited once the gate is closed: write a line tagged with the finding marker and a src path to a real result file under results, for example the marker followed by src equals results/some_result.json. The result must have a sidecar saying it is not synthetic. Outputs from the synthetic fixture live under results/synthetic and may only be mentioned on lines tagged with the synthetic engineering only marker.
