# Updated Work Breakdown Structure

**October 28, 2026 - agreed submission structure.** Keep existing notebooks separate, no combination or renumbering. Sequence below does not set official course deadlines.

| Work package | Status at D2 | Owner / support | Remaining completion evidence |
|---|---|---|---|
| Source preparation and integrated tables (00-04) | Implemented | Peter / Yash | Provenance and temporal-availability review, clean rerun |
| Injury severity (05) | Initial validation supplied, final scoring disabled | Eric / Peter | Context/calibration review, frozen choices before final scoring |
| Next-year injury-rate model (06) | Initial comparisons and forecasts supplied | Yash / Eric + Peter | Documented evaluation protocol and stability checks |
| Interactive map (07) | Separate prototype and exports supplied | Yash / Peter | Checked coverage, labels, layers and prediction inputs |
| D2 and README | Revised for current submission | Haeon / Yash | Consistent status, instructions and working links |
| Independent reproduction | Pending | Yash + Peter / Haeon instructions review | Clean-run record and environment |
| Final report and presentation | Pending | Haeon / all | Evidence synthesis and qualified conclusions |
| Warning Sign Standards (08) | Planned exploratory extension, preliminary exploration available | Peter / all | Adjusted logistic regressions, mine-clustered standard errors, false-discovery-rate control, qualified interpretation and hazard-family count export for notebook 06 |

## Workflow

Notebooks 00-04 prepare shared tables. Notebook 05 is the incident-severity branch. Notebook 06 fits annual injury-rate models, its predictions feed the separate notebook 07 map. Haeon consolidates and uploads the D2 documentation and submits the repository link, Yash supports implementation integration. A clean rerun and review precede final integration.

## Notebook 08 future scope

Notebook 08 will use the model set from notebook 04 to examine whether citations for 543 individual safety standards and six hazard families defined from the 30 CFR structure are associated with next-year injuries. Logistic regressions will adjust for mine size, underground hours, past injuries, inspection effort, mine type, commodity and year, with mine-clustered standard errors and false-discovery-rate control. Preliminary exploration suggests that associations may weaken after adjustment, findings will be interpreted as associations rather than causal effects, with attention to imprecise estimates for rare injury types. Hazard-family counts will be exported for possible testing in notebook 06. Peter Haroon will lead the work, and review by a second team member will be scheduled.

### Proposed timeline toward the final demonstration

These relative milestones are internal planning targets, not course deadlines. Adjust them to the official demonstration date.

| Window after D2 | Milestone | Evidence |
|---|---|---|
| Days 1-3 | Source/feature timing and evaluation review | Agreed inputs and evaluation protocol |
| Days 4-7 | Focused context, calibration and stability checks | Comparison tables and documented limitations |
| Days 8-10 | Clean rerun and map/instruction review | Environment record, output checks and working links |
| Before final demonstration | Freeze the analysis, finalize narrative and rehearse | Final figures, report and presentation |

Notebook 08 remains future work led by Peter. Implementation milestones and review by all group members.
