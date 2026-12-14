# Microgrid Resilience Lab — V2 quality contract (proposed)

Date: 2026-12-14. Freeze on main before implementation and after owner approval. Each of the following 100 items is worth exactly one point; no fractional credit. Each point requires the specified evidence tied to a commit, runnable command, raw result or verified public URL. Missing evidence = 0. No threshold relaxation, outcome-based exclusion, selective reruns or synthetic-to-measured relabeling. Negative research results do not lose points merely for contradicting a hypothesis. All V1 tests and data are preserved in a separately identified baseline. V2 tolerances below do not relax V1. Physical hardware, AC switching transients and real electrical safety certification are outside scope. Only public free GitHub Actions/Pages and local open-source computation are authorized; no paid infrastructure.

## A. Career and engineering documentation (1–25)
1. English README identifies the problem, scope and intended user.
2. README explicitly separates measured input data from simulated dispatch and hardware validation.
3. Clean checkout installs and runs with one documented command sequence in CI.
4. Documented API example runs both dispatch policies and verifies their output in CI.
5. Architecture diagram names data ingestion, forecasts, controller, verifier, network model, viewer and artifacts.
6. Mathematical formulation includes all decision variables, units, power balance and SOC equation.
7. Mathematical formulation specifies objective ordering and numerical tolerances.
8. Documented assumptions include no export (unless explicitly modeled), tariff units and battery throughput cost.
9. Rule-based baseline algorithm is documented as executable pseudocode with information assumptions.
10. Perfect-foresight MILP and causal MPC are labeled separately in all outputs.
11. Dataset ledger includes original provider, fixed release URL, license, attribution and inspected fields.
12. Dataset conversion guide documents cumulative meter differences, resets, time zone and missing intervals.
13. Documented chronological train/validation/test split with exact timestamps and zero overlap.
14. Experiment protocol committed before evaluation specifies cases, seeds, metrics and all failure handling.
15. Outage scenario catalog identifies start, duration, grid limit and synthetic critical-load assumptions.
16. Network-model documentation includes topology, line impedance, base values, voltage and thermal limits.
17. Academic report contains abstract, questions, related work, methods, results, limitations and conclusion.
18. Independent repeat of deterministic experiment outputs matches every non-timing field; timeout/status differences are not ignored.
19. At least five inspected primary or official references, with DOI/URL and exact inspected scope in ledger.
20. Results figure generated from stored raw evidence by a reproducible script; no hand-entered outcomes.
21. Report compares at least two methods with paired outcomes and includes negative results.
22. Report includes uncertainty, computational limitations and at least three threats to validity.
23. Interview walkthrough demonstrates custom scenario, outage, comparison, network checks and export.
24. Repository contains a real annotated screenshot from a successful browser run.
25. English documentation and UI links checked against final revision; no broken required links.

## B. Technical depth (26–45)
26. All original 11 V1 unit tests pass unchanged.
27. V1 seven scenarios and 14 original optimization attempts retained, identified by hashes and provenance.
28. Independently verify interval power balance for every feasible new report, absolute residual <= 5e-6 kW.
29. Independently verify SOC recurrence, absolute residual <= 5e-6 kWh.
30. Verify SOC reserve/capacity bounds at every interval within 5e-6 kWh.
31. Verify charge/discharge power bounds and exclusivity within 5e-6 kW.
32. Grid power is zero within 5e-6 kW during all imposed outages.
33. Verify PV curtailment and load-shedding bounds within 5e-6 kW.
34. Independently recompute import and throughput cost within 5e-6 currency units for each accepted dispatch.
35. On a one-interval shortage fixture, critical load is served before flexible load; expected shedding matches analytic reference within 5e-6 kWh.
36. Exhaustive independent enumeration verifies lexicographic optima for >= 24 feasible integer microcases (unit efficiency, 2–3 intervals), within 1e-5 in each objective.
37. Correct 15-, 30- and 60-minute timestep scaling against analytic energy fixtures within 5e-6 kWh.
38. Verify charge/discharge loss and terminal SOC constraint with at least three analytic fixtures.
39. Infeasible terminal SOC and solver limit statuses are explicitly retained and never presented as optimal; negative tests.
40. Rule-based controller accepts only current observations; future-input perturbation leaves earlier decisions unchanged on >= 12 matched fixtures.
41. Rolling-horizon controller uses only causally available forecasts; perturb unseen actual future values without changing previous decisions on >= 12 fixtures.
42. MPC executes first-step actions and carries actual SOC forward; all 24–168 step traces independently verified.
43. Radial AC load-flow solves a documented balanced three-bus fixture; compare voltage magnitudes and slack P/Q against independent open-source reference with <= 1e-4 pu and <= 0.1% of base kVA error respectively.
44. Load-flow validator detects voltage outside 0.95–1.05 pu and branch loading above 100% in positive and negative fixtures.
45. Network feasibility is evaluated separately on dispatch schedules; all violations/nonconvergence reported, no AC-feasibility claim for unchecked schedules.

## C. Practical value (46–65)
46. Seven original synthetic scenarios still selectable in UI.
47. At least six new stress categories: long outage, consecutive outage, low PV, load surge, low SOC, forecast error; >= 4 instances each.
48. Rule-based and optimized dispatch compared on identical actual profiles, battery parameters, tariffs, grid limits and initial state.
49. Every failed/infeasible/timed-out attempt retains scenario ID, controller, failure stage, status and diagnostic reason; raw audit.
50. Report critical energy not served (kWh), flexible energy not served and served fractions with denominators.
51. Report import cost, throughput cost, terminal SOC and net battery energy for each policy; cost comparison only when terminal-state conditions match or explicitly qualified.
52. Report renewable utilization, curtailment and grid energy with independent analytic fixture.
53. At least 24 deterministic synthetic matched cases across the six stress categories, both controllers, every case retained.
54. Measured-input held-out study includes >= 30 complete 24-hour windows of coincident PV and load from a documented open dataset, no synthetic substitute or silent imputation.
55. Each measured-input window uses matched normal/outage cases and both causal policies: >= 120 controller attempts; all denominators and failure counts retained.
56. Fixed critical-load fraction (e.g. 40%) and tariffs are explicitly modeled assumptions, not measured classification or utility bills; test total load conservation.
57. Persistence/seasonal forecast compared to measured held-out inputs with MAE in kW and documented no-lookahead alignment.
58. Storage sizing sensitivity covers >= 4 capacities and >= 3 starting SOC levels, reports all 12 combinations with fixed common cases.
59. Outage-duration sensitivity covers >= 4 durations including infeasible case; retain all outcomes.
60. Custom browser scenario accepts load, PV, tariff, capacity, initial SOC, reserve and outage inputs with finite/bounded validation.
61. Interactive browser computes a genuine local rule-based dispatch for custom input, independently compared against >= 12 Python fixtures within 1e-6 for every numeric field; MILP results may be precomputed and clearly labeled, never misrepresented as live.
62. Export/import round-trip preserves every supported field, all scenarios, policy selection and nested metadata; exact equality on two fixtures in Chromium.
63. Plot shows units, time, SOC, load/PV, grid outages and unserved energy; automated assertions check values against result JSON.
64. UI handles invalid/oversized import (5 MB max) without replacing last valid state; Chromium negative tests.
65. UI exposes raw interval-level results and side-by-side policy outcomes; verified against source JSON in Chromium.

## D. Research originality (66–80)
66. Compare perfect-foresight MILP, causal rule baseline and causal MPC; information differences explicit.
67. Chronological holdout untouched by forecast calibration or controller parameter selection; manifest and tests demonstrate disjointness.
68. Reproducible paired analysis gives absolute differences and 95% bootstrap intervals (1,000 paired resamples, fixed seed) for critical ENS and cost where comparable.
69. Report p50/p95 solve time, solver limits and timeout counts with hardware/runner information; no runtime claim without raw timings.
70. Independent small-case oracle evaluates correctness, not merely self-comparison or solver status.
71. Commit a new hypothesis, effect threshold, sample size, fixed selection and decision rule to main BEFORE running its new independent experiment; publish all results including rejection.
72. Preregistered study uses >= 40 matched pairs not reused from tuning or original evaluations.
73. Explicit comparison with relevant research/benchmark methods and project-specific contribution, without novelty overclaim.
74. At least three forecast-error magnitudes (0%, 10%, 30%) evaluated on the same >= 12 fixed cases, all outcomes retained.
75. Unexpected outage experiment prevents prior access to actual future outage for causal controllers; demonstrate this with a test.
76. Distinguish scheduled from unannounced outages in raw metadata and report.
77. Quantify battery degradation proxy via throughput or equivalent full cycles with analytic verification; no chemistry/calibration claim.
78. Analyze tradeoffs among critical ENS, cost and storage size; figure generated from raw data including non-dominated solutions.
79. Demonstrate at least one genuine counterexample/limitation of a controller from a retained case or deliberately constructed stress fixture, not fabricated superiority.
80. Research artifact manifest ties hypotheses, scripts, exact data hashes, commit IDs and raw outputs to reported results.

## E. Sustainability and security (81–90)
81. MIT code license and separate dataset/third-party license ledger verified.
82. Git history and tracked source scanned for common credential patterns; report scan scope, not absolute security.
83. Read-only CI permissions, no persisted checkout credentials, no exposed keys and no paid services.
84. Lock exact direct/transitive Python package versions, Python patch version, browser version and Actions commit SHAs; rerun all tests, experiments and public verification with locked dependencies. Document managed OS limitations.
85. CI runs all unchanged V1 and new tests on a clean public Linux runner; verify final commit results.
86. Dataset download is bounded, integrity hashed, fails clearly on missing data and never silently substitutes synthetic input.
87. Input validation rejects NaN, infinity, negative load, invalid SOC and inconsistent time arrays; negative tests.
88. Document compute bounds: max 168 intervals per dispatch, finite solver deadline, bounded browser execution; timeouts retained.
89. Raw results, source hashes and run IDs available as artifacts or versioned evidence; reproduction commands tested.
90. Static site contains no backend/API secrets or paid calls; CSP and local-only computation verified by browser network assertions.

## F. Live demonstration (91–100)
91. Public GitHub Pages site returns HTTPS 200 on final commit.
92. Final deployed build revision equals main SHA (Pages build API or deployment evidence).
93. SHA-256 of all runtime web assets equals final repository source; verify actual public HTTP responses.
94. Chromium loads final public page, no page errors or failed required network requests.
95. Live scenario switching and comparison tested for all three controller labels as applicable.
96. Live custom scenario run yields independently expected rule-based output; no claim of browser MILP unless implemented/tested.
97. Live invalid input and JSON import/export tests pass, including full round-trip equality.
98. Live 375px mobile viewport has no document horizontal overflow, controls remain usable.
99. Keyboard-only Tab/Enter workflow reaches scenario, run and export controls in public browser test.
100. Actual public screenshot and final test logs retained with live URL, build SHA, test count and cost disclosure.

## Evidence rule
Final audit lists all 100 IDs, 0/1 decision and evidence pointer. A passed test may support several explicitly distinct gates, but missing gates are never inferred. If a gate is impractical, it remains unawarded. No results-based changes to this contract.
