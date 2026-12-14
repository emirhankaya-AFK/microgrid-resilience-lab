# Microgrid Resilience Lab

Simulation research platform for energy scheduling in PV/battery/grid microgrids. Intended for engineering students and energy-system researchers. **Measured PV and derived household load are inputs; all dispatch, tariffs, battery parameters, AC feeder and outages are simulated. No physical validation.**

[Academic report](docs/academic-report.md) · [Frozen quality contract](docs/QUALITY-CONTRACT.md) · [Research protocol](docs/heldout-protocol.json) · [Source and license ledger](docs/source-ledger.md) · [Interview walkthrough](docs/interview.md)

## Results
The preregistered 40-day study retained 240 attempts. Critical ENS: causal rule 3.7048 kWh, causal MPC 7.965818 kWh, perfect-foresight reference 0.1558 kWh. The prospective improvement hypothesis was not supported. The separate AC diagnostic flags loss and island reactive-support mismatch, not AC-certified scheduling. Synthetic stress: 153 attempts, three infeasible; among 74 valid pairs MPC wins 41, rule wins 25, ties 8. See [recorded evidence](docs/evidence/observed-results.json).

## Architecture
```mermaid
flowchart LR
 A[OPSD data ingestion] --> B[Forecasts]
 B --> C[Rule / MPC / MILP]
 C --> D[Independent energy verifier]
 D --> E[Separate AC network model]
 E --> F[Raw artifacts and metrics]
 F --> G[Static viewer]
 H[Custom inputs] --> I[Browser local rule]
 I --> G
```

## Reproduce
Ubuntu 24.04, CPython 3.12.16. Exact Python direct/transitive pins in requirements-lock.txt; Chromium 143.0.7499.4 via Playwright 1.57.0. Actions commit SHAs fixed. Managed Linux OS/native packages can change; not an immutable image.

```sh
python -m pip install --no-deps -r requirements-lock.txt
python -m pip check
python verify_dependencies.py
python -m unittest discover -s tests -v
python api_example.py
python data_pipeline.py
python experiment.py
python stage2.py
python stage4.py
python network_reference.py
python resilience.py
python heldout_study.py
python dashboard_data.py
python -m playwright install --with-deps chromium
python browser_test.py
python figures.py
python -m http.server 8000
```

Open http://localhost:8000. Nine replay scenarios; browser computes only the causal rule on custom inputs. AC and MPC/MILP replays are precomputed. Cost requires equal terminal SOC or qualification. See [model equations and limits](docs/academic-report.md), [baseline method](docs/stage-2.md), [network assumptions](docs/stage-5.md), [stress catalog](docs/stage-6.md) and [dashboard](docs/stage-8.md). [Live interactive demo](https://emirhankaya-afk.github.io/microgrid-resilience-lab/) · [Public verification runs](https://github.com/emirhankaya-AFK/microgrid-resilience-lab/actions/workflows/public-verification.yml) · [Release acceptance](docs/release-stage-10.md).

Code MIT, measured inputs CC BY 4.0. No paid services. No inverter/protection or electrical safety claim.
