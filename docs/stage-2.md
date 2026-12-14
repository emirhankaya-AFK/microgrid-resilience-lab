# Stage 2 — fair baseline and independent verification

Owner approved the unchanged contract on 2026-12-14. V1 import: 343220d8f694460d6583e7558e542261a2ee96ca. All V1 sources, tests and archived data remain unchanged. New scalar checks apply the original 5e-6 tolerances, plus direct charge/discharge exclusivity, cost and service metrics.

Rule pseudocode (only current measurements): use available PV to serve load, then grid import up to its current limit, then battery discharge up to power and reserve. Allocate served load to critical demand first, flexible second. Charge from excess PV up to capacity and charge rating, curtail the rest. No forecast, grid charging, export or future terminal target.

The perfect-foresight MILP is a reference oracle, not a causal comparison; both policies see identical realized inputs and battery initial state. Cost differences are withheld when final SOC differs. All seven matched cases are synthetic. A separate integer flow enumeration checks 24 fixed small cases and all three lexicographic objectives. Numerical tolerance 1e-5; no claim of superiority from the MILP's informational advantage. Negative tests retain infeasible and solver-limit status, not a claimed optimum.

Run `python -m unittest discover -s tests -v` and `python stage2.py`. The raw stage-2 evidence is stored separately from V1.
