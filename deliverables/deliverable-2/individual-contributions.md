# Individual Contributions - Deliverable 2

**CME538 | Team 07 - MineBig | Updated October 28, 2026**

The entries below distinguish documented completed work from next-stage assignments. Notebook authorship follows the supplied notebook headers, the repository-upload role follows the team's update.

| Member | Role | Completed contribution evidenced at D2 | Next responsibility |
|---|---|---|---|
| Peter Haroon | Data cleaning, preparation and validation | Prepared and shared the project data. Authored notebooks 00, 03 and 04: investigated all five MSHA sources, audited missing markers, schemas and keys, resolved duplicate enforcement records, aggregated inspections/violations, built the mine-year and injury-model tables, documented merge attrition and quality checks. Reviewed the initial accident notebook. | Lead notebook 08, Warning Sign Standards, including adjusted standard-specific and hazard-family analyses and export of hazard-family counts for testing in notebook 06, schedule review by a second team member. |
| Yash Borad | Exploratory analysis, annual-rate modelling, mapping and repository integration | Authored notebooks 01 and 02 for accident EDA and exposure-adjusted rates, notebook 06 for baselines, Poisson regression, gradient boosting, enforcement comparisons and 2026 forecasts, and notebook 07 for the interactive/static maps. Uploaded the shared implementation, data outputs and figures to GitHub. | Review the existing notebook 06 evaluation and notebook 07 map, verify the full run and support implementation integration while Haeon uploads the D2 documentation. |
| Haeon Shin | Documentation, progress synthesis and project organization | Prepared and revised the D2 report, organized the README using the course template, aligned its How to run section and execution-order table with report Section 4, updated individual contributions and WBS, connected the data-preparation, modelling and mapping evidence to the research questions and documented limitations. Prepared the documentation package for repository integration. | Maintain evidence and limitations comparisons, review reproduction instructions and links, and coordinate the final report and presentation narrative. |
| Eric Kim | Injury-severity modelling and evaluation | Supplied notebook 05 for the severity workstream, with saved baseline/logistic/tree/forest validation for serious and lost-time outcomes, threshold and calibration diagnostics, and NOAA regional-climate ablations with mine-cluster bootstrap comparisons. | Review and explain the implementation, test verified previous-year context and sensitivity choices, assess calibration/threshold trade-offs, freeze the experiment before final scoring. |

## Collaboration and integration

Peter's validated tables provide the common inputs. Yash's notebooks turn them into descriptive results, forecasts and maps. Haeon consolidates the evidence and execution instructions. Eric's initial core experiment uses the cleaned injury table, comparison with the shared injury-model table's prior-year context remains planned. Continue the D1 plan of WhatsApp coordination and weekly Monday check-ins, using the WBS to record dependencies and review outcomes. Haeon is responsible for uploading the revised D2 documentation and submitting the repository link. Documentation is prepared, upload, submission and an independent clean rerun are separate actions.

Each member should check the factual description of their contribution before the team submits. Notebook 05 records initial development results and explicitly leaves final test scoring off. Do not describe its model or threshold selection as completed final evaluation or its assisted draft as an independently reviewed final implementation.


## Submission scope agreed by the team

Keep notebooks 05, 06 and 07 separate and retain their current names and purposes. Notebook 08, Warning Sign Standards, remains a planned exploratory extension led by Peter Haroon. It will examine associations between safety-standard citations and next-year injuries and export hazard-family counts for possible testing in notebook 06. Review by a second team member will be scheduled. Preliminary exploration informs this plan, implementation and review are not claimed complete.
