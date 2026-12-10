# Validation and Verification Summary

## 1. What Was Checked
- **Local Ukhimath numerical results (`demo.json`, `demo-results.json`, `scenario-summary.csv`, `REPORT.md`):**
  - Re-executed and verified in Python (`generate_charts.py`) against `demo-results.json` and `scenario-summary.csv`.
  - Confirmed all 5 scenario totals: Low demand (54/54/0/0), Baseline (134/100/0/34), Chunni approach closed (134/62/72/0 with 38 unused Ashram places), GIC approach closed (134/40/0/94), and High demand (266/100/0/166).
  - Confirmed shelter carrying capacities under 3-day horizon: GIC Ukhimath = `min(100 area, 60 water, 80 toilets) = 60` (water-limited); Bharat Sewa Ashram = `min(50 area, 60 water, 40 toilets) = 40` (toilet-limited); combined = 100 places.
- **Reconciliation of parameter discrepancy:**
  - The prompt's Section 5 table listed `Assumed working toilets per site: 2` and `Assigned: 80` (with 54 and 186 capacity gaps).
  - Inspection of `demo.json` (line 104), `REPORT.md` (line 19), `demo-results.json`, and `dashboard.html` confirmed that the implemented pilot uses `Toilets: 4` for GIC Ukhimath and `Toilets: 2` for Bharat Sewa Ashram, yielding 100 total places (60 + 40) and capacity gaps of 34 (Baseline) and 166 (High demand). Both are documented and reconciled in Section VI-B and Table VII (Sensitivity Analysis) of `paper.tex`.
- **LaTeX / PDF compilation and visual QA:**
  - Compiled `paper.tex` + `references.bib` using `Tectonic 0.17.0` (`IEEEtran` conference class + `IEEEtran.bst`).
  - Visually inspected all 8 pages of `paper.pdf` rendered at 140 DPI (`pymupdf`) and fixed author-line clipping, TikZ label overlaps, equation column fit, and table widths.

## 2. Unresolved Issues & Missing Artifacts
- **District-level dataset and ML scripts:** The 1,525-habitation dataset, 45-shelter inventory, and Random Forest training/CV scripts were not present in `c:\Users\Grit\Desktop\ukhimath`. Consequently, the district-level numbers (841 red, 350 yellow, 334 green, 269 allocated, 47.67 km mean travel distance, 0.9978 ROC-AUC) are treated strictly as reported prototype outputs.
- **Go test execution:** The Go toolchain (`go`) is not installed in the current environment, so `go test ./...` (`planner_test.go`) could not be executed locally; logic was independently verified in Python.
- **Empirical field verification:** Current residential origin coordinates, shelter gate XY, usable floor area, live water storage/replenishment, functional toilet counts, and timed pedestrian trail durations remain unverified in the field (`evidence.csv`, `field_inputs.csv`).

## 3. References Needing Verification
- **Preserved institutional URLs from `evidence.csv` (`census2011rudraprayag`, `nrsc2012ukhimath`, `nidm2022ardsesl`, `cbse2025gic`, `ngt2023ashram`):** Preserved verbatim from the project's evidence register; live HTTP availability of external government portals was not probed.
- **Peer-reviewed and standard references (`breiman2001random`, `reichenbach2018review`, `roberts2017cross`, `dijkstra1959note`, `edmonds1972theoretical`, `sphere2018handbook`, `undrr2017terminology`):** Standard published works with verified titles, authors, venues, and years; no DOIs were fabricated.

## 4. Methodological Limitations
- District-level ROC-AUC of 0.9978 is subject to spatial autocorrelation, potential pre-CV feature leakage, and negative-sample extent mismatch; spatial block cross-validation with fold-isolated feature engineering is required.
- Ukhimath local pilot uses a schematic 5-node network without CRS, assumes splittable individuals, free-flow walking speeds, and uninterrupted daily water deliveries.
