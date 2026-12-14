# Microgrid Resilience Lab

**Status: locally tested optimization prototype; not a deployed or physically validated microgrid.**

A single-bus energy-management research platform for a PV/battery/grid microgrid. The core uses mixed-integer linear programming (SciPy/HiGHS) with lexicographic objectives: minimize critical unserved energy, then flexible unserved energy, then operating cost. The solver explicitly enforces battery charge/discharge exclusivity, efficiency losses, energy reserve, capacity, grid availability, PV curtailment, and optional terminal energy. Each result is independently checked by scalar balance equations. All inputs and results in this first version are synthetic.

## Run locally

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python experiment.py
python -m http.server 8000
```

Open http://localhost:8000 to inspect the computed scenarios. The viewer reads result JSON; it does not execute the optimizer in the browser.

## Mathematical model

For interval t, grid import + PV available − PV curtailed + discharge − charge = critical demand + flexible demand − both unserved loads. Battery state evolves as E(t+1) = E(t) + dt × (eta_charge × charge − discharge / eta_discharge). Binary mode restricts charging and discharging to mutually exclusive intervals. The operating-cost objective includes import tariff and linear throughput cost. Three optimization passes enforce priority with a 1e-6 kWh numerical allowance per prior objective. The solver must report an optimum; time-limited solutions are not called optimal. A separately implemented verifier checks every interval and reported cost. Profiles are nonnegative; no export is modeled.

## Experimental design

Seven synthetic 24-hour scenarios compare a 40 kWh battery (4 kWh reserve, 20 kWh initial state, 12 kW maximum, 95% one-way efficiencies) against a no-storage baseline. Each pair sees the same load, PV, tariff and grid availability. Tariffs are in arbitrary currency units, not actual electricity prices. Results assume perfect foresight and do not demonstrate real-world outage prediction or controller performance. Initial stored energy is an explicit resource. The unconstrained terminal state is allowed to differ across scenarios: economic comparisons require a common terminal state and are not a central claim here.

See `results.json` for all interval-level dispatch records, objectives and inputs. The severe outage deliberately exceeds available energy; the optimizer must report unmet demand rather than invent a feasible supply.

## Next research milestones (not implemented)

- Nonlinear AC distribution power flow with voltage and thermal checks against an independent reference.
- Rolling-horizon predictive control, forecast errors, unexpected islanding and reserve policies; compare with rule-based control using identical information.
- Real open demand/irradiance dataset with source and license ledger, held-out cases, preregistered hypotheses and uncertainty analysis.
- Sensitivity and storage sizing, degradation model and annotated interactive visualization, academic report and verified public demonstration.

This is an energy-scheduling model, not an inverter controller, protection relay, calibrated digital twin or electrical safety certification.
