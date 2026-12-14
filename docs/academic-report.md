# Microgrid Resilience Lab — simulation research report

## Abstract
This project compares a causal solar-first rule, causal six-hour mixed-integer MPC, and a perfect-foresight MILP reference under simulated microgrid outages. The independent measured-input study retained 240 attempts over 40 held-out days. The simpler causal rule outperformed MPC on mean critical energy not served (ENS) under unexpected outages. The AC network diagnostic also demonstrates the limitation of single-bus energy scheduling: most intervals require unscheduled loss or reactive support. This is a simulation, not physical validation.

## Research questions and related work
Can lexicographic scheduling prioritize critical energy, can rolling-horizon forecasts improve outage resilience over a causal rule, and do energy-feasible schedules satisfy a separate AC network check? The SciPy MILP interface supports mixed-integer constraints [2]. Mayne et al. [3] describe receding-horizon optimization applying the first action; no stability theorem is transferred here. Persistence is a standard forecast baseline [5]. A separately implemented radial sweep is checked against pandapower NR [4]. Our contribution is a reproducible matched evaluation and explicitly exposed model mismatch, not a new optimization algorithm.

## Methods and data
The frozen protocol and source manifest precede evaluation. The OPSD 2020-04-15 household release [1] provides cumulative PV/import/export measurements. The pipeline differences consecutive hourly endpoints, rejects resets, invalid readings, identified interpolation markers and incomplete UTC days. Reconstructed load = import + PV − export, conditional on no hidden generation/storage. 471 complete days: 235 training, 94 validation, 142 test. The first 40 held-out days (2017-09-02 through 2017-10-11) form the independent study; no tuning on them. Provider short interpolation cannot be ruled out. Critical fraction 40%, tariffs, outages and storage are assumptions; no utility-bill or measured dispatch claim.

At each interval the continuous decision variables are grid import g, battery charge c, discharge d, PV curtailment w, critical/flexible shed s_c/s_f (all kW), and battery energy E (kWh); binary mode restricts mutually exclusive charge and discharge. Balance: g + PV − w + d − c = L_c + L_f − s_c − s_f. Energy: E_next = E + dt(eta_c c − d/eta_d). Bounds cover reserve/capacity, ratings, grid availability, PV and load. Minimize critical ENS, then flexible ENS, then import tariff plus linear throughput cost; earlier optima retained within 1e-6 kWh. Independent scalar checks use 5e-6 tolerances. Max 168 intervals; each MILP pass limited to 15 seconds. No export.

The rule serves load from PV, grid, then battery; critical before flexible; charge only from surplus PV. MPC uses current observation and a six-interval forecast, applies first action, carries SOC. No future actual PV/load or unannounced outage is passed to it. Persistence was chosen from validation error; the hourly mean uses training only. Perfect foresight sees the actual future and is only a reference. Cost comparisons require terminal SOC equality or explicit qualification. Throughput/2C is an equivalent-full-cycle proxy, not chemistry.

The radial three-bus diagnostic uses 400 V, 100 kVA, two branches (0.12+j0.08, 0.16+j0.09 ohm), limits 120 and 80 A, constant PQ loads at 0.95 PF, PV/storage unity PF. Backward-forward sweep solves complex I=conj(S/V), V_down=V_up−ZI; ideal slack balances power/loss. Voltage limits 0.95–1.05 pu, thermal 100%. Island slack P/Q and loss mismatch explicitly flagged. See [stage 5](stage-5.md).

## Recorded results
- 24 independent integer microcases matched all three lexicographic objectives. Seven original synthetic profiles retained.
- AC cross-check: four independent reference cases; max voltage difference 2.88e-13 pu, max slack active error 1.29e-11 kW. Of 216 checked intervals, 215 flagged violations, one feasible. This is not an AC-constrained optimizer.
- Synthetic stress: 77 cases, 153 attempts, 76 feasible rule, 74 feasible MPC, 3 infeasible (two MPC and one intentionally impossible terminal target). Among 74 valid matched pairs, MPC better on critical ENS in 41, rule better in 25, tied in 8. Network diagnostic: 3,129 violations, 471 feasible intervals. Four capacities and three starting SOC fractions, 12 common forecast cases at 0/10/30% error and four outage durations.
- Independent study: 40 matched normal and 40 unexpected-outage cases, 80 attempts per controller, all 240 verified; no failed attempts. Total critical demand per controller 296.1024 kWh. Critical ENS: rule 3.7048 kWh, MPC 7.965818 kWh, perfect-foresight reference 0.1558 kWh. Preregistered improvement threshold +0.10 kWh/day; observed rule minus MPC −0.10652545 kWh/day (paired 95% bootstrap −0.166775 to −0.052599, 1,000 resamples, seed 61704). Hypothesis not supported. No outcome-based exclusion. Normal ENS equal. Only four outage cost pairs comparable, mean rule minus MPC −0.06632 arbitrary units, interval −0.22840 to +0.04098; no normal cost pairs comparable.
- Held-out forecast MAE (920 one-step values per series): load persistence 0.21188 kW vs hourly mean 0.59113; PV 0.55807 vs 0.65162. Median/p95 policy runtimes on original public Linux runner: rule 1.25/1.30 ms, MPC 101.21/104.77 ms, oracle 10.12/13.60 ms, inclusive energy and network checks. Timing depends on runner; no hard real-time guarantee.
- Independent rerun matched all non-timing fields, including statuses, for the measured-input study. Original results and failure diagnostics remain recorded.

![Computed ENS comparison](evidence/ens.svg)

## Limitations and conclusion
Threats: single selected household/geography and only 40 days; reconstructed loads and provider interpolation; synthetic critical share, tariff and fault schedule; forecast misspecification and fixed horizon; idealized battery with no temperature or aging calibration; lossless scheduling separate from AC network; no physical inverter, transient, protection or hardware measurements. Bootstrap intervals describe these paired cases and ignore possible temporal dependence. The rule is a strong baseline; MPC did not meet the prospective goal. Future work could model AC losses and inverter reactive limits directly, but no such implementation is claimed. All raw evidence is linked in [observed results](evidence/observed-results.json) and [protocol](heldout-protocol.json). References [1]–[5]: [inspected source ledger](source-ledger.md).

## Locked verification and evidence

[Full locked reproduction run](https://github.com/emirhankaya-AFK/microgrid-resilience-lab/actions/runs/49327815468) passed 45 unit tests and eight browser tests. The independent repeat matched all non-timing fields. All 24 storage-sizing policy outcomes, including final energy and nondominance flags, are preserved in [sizing-tradeoffs.json](evidence/sizing-tradeoffs.json). These are descriptive comparisons, not equal-terminal economic claims. [Actual annotated screenshot](evidence/microgrid-annotated.svg). The original benchmark timing is retained separately from later locked runs.

## Storage sizing visualization

![Sizing tradeoffs](evidence/sizing.svg)

The 24 recorded controller outcomes are plotted by capacity and critical ENS, with marker radius representing observed operating cost and a border identifying nondominated outcomes within each initial-SOC group. Cost is descriptive when terminal SOC differs. The reproducible script reads the versioned sizing evidence generated from the full synthetic stress run. [Live demonstration](https://emirhankaya-afk.github.io/microgrid-resilience-lab/).
