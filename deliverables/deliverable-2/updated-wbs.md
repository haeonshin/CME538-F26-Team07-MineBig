# Updated Work Breakdown Structure - D2

**Status date: October 25, 2026.** Dates below are internal targets; later course milestones are inherited from D1 and need course-calendar confirmation. Completed refers to the supplied artifacts or preparation of this package, not a claim that every new file has already been uploaded.

| ID | Task | Owner | Reviewer | Dependency | Internal target | Status / completion criterion |
|---|---|---|---|---|---|---|
| 1.1 | Organize and share source/project data | Peter | Yash | D1 plan | D2 | Completed per team confirmation |
| 1.2 | Create injury EDA notebook | Yash | Peter | 1.1 | D2 | Completed; notebook 01 and processed injury table |
| 1.3 | Create exposure/rate notebook | Yash | Peter | 1.2 | D2 | Completed; notebook 02 and mine-year table |
| 1.4 | Upload existing files to GitHub | Yash | Haeon | 1.2-1.3 | D2 | Completed per team confirmation |
| 2.1 | Consolidate D2 report, README, dictionary and evidence | Haeon | Yash | 1.2-1.3 | Oct 25 | Prepared; script executed with 23 checks passed |
| 2.2 | Review new D2 files and integrate into repository | Haeon | Yash | 2.1 | Oct 25 | Pending team review/upload; verify links and run command |
| 2.3 | Verify raw helper, source dates and exception cases | Peter | Yash | 1.1-1.3 | Oct 26-28 | Pending; record resolutions without silently dropping records |
| 3.1 | Prepare inspection and violation history | Peter | Yash | 2.3 | Oct 29-Nov 1 | Pending; aggregate before joins; verify dates and coverage |
| 3.2 | Build severity baseline and metrics | Eric | Peter | 1.2, 2.3 | Oct 29-Nov 3 | Pending; chronological validation, leakage review and serious-class metrics |
| 3.3 | Build next-year rate model and sensitivity analysis | Yash | Eric | 1.3, 2.3; then 3.1 | Nov 1-4 | Pending; compare MAE/RMSE to fixed baselines; test exposure thresholds |
| 4.1 | Assemble progress demonstration | Haeon and Yash | All | 3.2-3.3 | Nov 4-6 | Pending; executable workflow and clearly qualified results |
| 4.2 | Freeze choices, assess final performance and engineering limits | Eric and Yash | Peter | 3.1-3.3 | Nov 7-Week 12 | Pending; reserved-period evaluation and error analysis |
| 5.1 | Final report, presentation and reproduction review | All; Haeon documents | Cross-review | 4.2 | Week 12-Dec 6 | Pending; verified instructions and final artifacts |

## Workflow and scope controls

1. Confirm data rules and reproduce current outputs.
2. Run severity modelling and enforcement aggregation in parallel as separate work streams.
3. Add enforcement features to the annual-rate model only after cutoff and join checks.
4. Compare models with baselines, inspect errors, then write engineering implications.
5. Review and submit the final report and presentation.

Keep WhatsApp updates and the D1 weekly Monday meeting plan. Record completion evidence and review outcomes in the WBS. Optional narrative analysis and complex model variants are lower priority than the four research questions. No completed Eric model or independent peer rerun is asserted at D2.
