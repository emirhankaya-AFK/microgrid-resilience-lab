# Interview walkthrough

1. Open the dashboard. Select evening_outage; switch rule, causal MPC and perfect-foresight MILP. Explain the different information sets.
2. Inspect critical ENS and terminal SOC, then expand raw intervals. Inspect separate AC diagnostic: violations include loss and reactive support absent from the energy schedule.
3. Copy the selected inputs; change grid_limit to zero for an additional hour, or battery initial SOC/reserve within bounds. Run local rule; the browser does not run MILP or AC.
4. Export all scenarios, reimport and inspect preserved selection. Reject an invalid SOC or oversized JSON.
5. Explain the 40-day held-out result: rule wins the unexpected-outage comparison, prospective hypothesis not supported. Reproduce the scripts. Do not claim physical validation.
