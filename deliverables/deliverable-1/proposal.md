# Mine Safety and Injury Risk Analytics

**A Data-Driven Analysis of Accident Severity, Operational Factors, and Safety Performance in U.S. Mines**

**CME538 - The Big Project, Deliverable 1: Project Proposal & Planning**  
**Team:** Group 7, MineBig  
**Members:** Peter Haroon, Yash Borad, Eric Kim, Haeon Shin  
**Date:** October 10, 2026

## 1.0 Project Overview

Mining remains one of the most hazardous industrial sectors, with workers exposed to hazards such as ground failure, powered haulage, heavy equipment, electrical incidents, explosions, and dust. Despite decades of regulation and improvements in mine safety, serious injuries and fatalities continue to occur each year. Importantly, these risks are not distributed evenly. They can vary substantially with mine type, underground or surface operation, mining method, commodity, workforce experience, and a mine’s history of safety violations and enforcement.

This project examines the engineering factors associated with the frequency and severity of injuries in U.S. mines and explores whether information available before an incident can be used to identify situations with elevated safety risk. The motivation is practical: mine operators and regulators have limited resources for inspections and safety interventions, making it important to understand where and under what conditions risk is concentrated.

Using publicly available records from the U.S. Mine Safety and Health Administration (MSHA), the project aims to translate large-scale historical safety data into meaningful engineering insights. Specifically, it will examine how injury patterns have changed since 2000, which accident mechanisms and operating conditions are associated with more severe outcomes, how injury risk differs across mine types after accounting for exposure through hours worked, and whether predictive models can help identify high-risk situations and support more targeted safety decisions.

## 2.0 Research Questions, Objectives, and Expected Outcomes

### 2.1 Research Questions

Primary question: What operational, workforce, and enforcement-related factors are associated with the frequency and severity of reported injuries in U.S. mining operations?

The analysis will address four supporting questions:

1. How have reported injury frequency, accident mechanisms, and severity changed from 2000 onward?

2. Which mine, workforce, and incident characteristics are associated with more severe injury outcomes?

3. How do exposure-adjusted injury rates vary by commodity, mine type, and operating context, particularly for underground metal mines?

4. Using only information known by the prediction cutoff, can previous injury rates and inspection or violation history help estimate a mine's injury rate in the following year?

Injury severity will be defined using MSHA’s degree-of-injury field, with fatality or permanent disability as the primary serious outcome and lost-time injury as a secondary outcome.

### 2.2 Objectives

1. Develop a documented, reproducible process for downloading, cleaning, validating, and integrating five MSHA datasets.

2. Quantify injury trends and injury rates after accounting for hours worked, and examine associations with operating and workforce characteristics.

3. Develop interpretable injury-severity and mine-level risk models, and compare them with simple baseline methods.

4. Translate supported findings into practical implications for mine safety, while clearly explaining data and modelling limitations.

### 2.3 Expected Outcomes

The expected outputs are analysis-ready incident and mine-period datasets, descriptive figures and statistical comparisons, model performance summaries, important risk-related features, and an evidence-based discussion of possible engineering uses. Model accuracy is not assumed in advance; weak or inconsistent results will also be reported.

## 3.0 Background and Related Work

The Federal Mine Safety and Health Act of 1977, as established through the 1977 amendments to federal mine-safety law, provides the regulatory framework for reporting and oversight of U.S. mines [1, 2]. MSHA collects accident, mine, employment, inspection, and enforcement records, much of which is available through its open-government data program [1]. These records create an opportunity to study mine safety beyond simple counts of reported incidents.

Earlier research has used mine accident records to examine safety trends and characteristics associated with injury outcomes. Rahimi et al. investigated several decades of U.S. mining accident data and evaluated relationships involving mine type, worker experience, and injury patterns [3]. Ural and Demirkol examined occupational safety indicators in surface mining, demonstrating the value of comparing safety performance across operations and regions [4]. Düzgün and Leveson's systems-based analysis of the Soma disaster emphasized the interactions among technical, organizational, and regulatory decisions in major mine accidents [5]. Sanmiquel et al. used data-mining and association-rule methods on Spanish underground and surface mining accident records to identify recurring accident circumstances [6].

Building on previous research, this project will evaluate the value of combining MSHA injury records with mine characteristics, employee-hours, and historical regulatory information. The analysis will distinguish retrospective injury-severity assessment from future mine-level risk estimation and will examine whether accounting for exposure changes comparisons between mine groups.

## 4.0 Stakeholders and Engineering Impact

The project is relevant to people who plan, operate, inspect, and work in mines. Different stakeholders could use the findings in different ways.

| Stakeholder | How They Could Use Our Findings |
|---|---|
| Mine operators and safety managers | Identify activities and conditions linked to serious injuries and use this information to improve training, supervision, and safety measures. |
| Mining engineers | Use findings on hazards such as ground falls and powered haulage to help make decisions about ground support, haulage layouts, and equipment selection. |
| Regulators (MSHA in the U.S. and the Ministry of Labour, Immigration, Training and Skills Development in Canada) | Identify mines that may need closer inspection and assess whether past violations can help identify future safety risks. |
| Mine workers and safety committees | Better understand which tasks are more likely to result in serious injuries, especially for new or less experienced workers. |
| Health and safety associations (e.g., Workplace Safety North in Ontario) | Use the findings to support safety training and awareness programs. |
| Workers’ compensation boards and insurers (e.g., WSIB) | Understand which types of injuries and working conditions are linked to longer absences and higher claim costs. |
| Researchers and students | Use the project's methods and documentation as a starting point for further research using public mine safety data. |

### 4.1 Engineering Decisions Our Analysis Could Support

- Improving injury prevention: Identify the types of accidents, activities, and work locations most commonly linked to serious or permanent injuries.

- Planning inspections: Assess whether a mine's past injury and violation records can help identify mines with higher injury rates in the following year.

- Improving training and supervision: Examine whether factors such as job type and worker experience are associated with more severe injuries.

- Comparing safety performance: Use injury rates per hours worked to compare mines and sectors more fairly, rather than relying only on the total number of injuries.

### 4.2 Value of the Project

Most mine safety reporting focuses on counting incidents after they happen. This project will evaluate whether historical safety records can provide useful indications of elevated future mine-level injury risk. The practical value of the results will depend on predictive performance, data completeness, and the extent to which the findings can be validated. Even if the models are only moderately accurate, identifying the factors most associated with severe injuries can help operators and regulators make better use of limited safety resources. The project also provides a reproducible example of how public safety data can support engineering decisions, which could be applied to Canadian data if more detailed records become available.

## 5.0 Dataset Description

### 5.1 Sources and Contents

The data for this project will be obtained from the U.S. Department of Labor’s Mine Safety and Health Administration (MSHA) Open Government Data portal. The datasets contain publicly available records of mine accidents, employment, hours worked, production, inspections, and violations. The files are distributed in ZIP archives as pipe-delimited text files, with accompanying definition files describing the available fields. The datasets are updated regularly, with reporting information originating from mine operators, contractors, and MSHA inspection and enforcement activities [1].

| Dataset | Total number of fields | Content | Key fields |
|---|---:|---|---|
| Accidents/Injuries | 57 | Reported accidents, injuries, and illnesses since 2000 | `MINE_ID`, `ACCIDENT_DT`, `DEGREE_INJURY`, `ACCIDENT_TYPE`, `CLASSIFICATION`, `INJURY_SOURCE`, `NATURE_INJURY`, `INJ_BODY_PART`, `TOT_EXPER`, `MINE_EXPER`, `JOB_EXPER`, `UG_MINING_METHOD` |
| Mines | 59 | Mine characteristics | `MINE_ID`, `CURRENT_MINE_NAME`, `CURRENT_MINE_STATUS`, `STATE`, `DIRECTIONS_TO_MINE`, `COMPANY_TYPE`, `PRIMARY_SIC_CD`, `LONGITUDE`, `LATITUDE` |
| Quarterly Employment/Production | 13 | Employees, hours worked, production by mine and quarter | `MINE_ID`, `SUBUNIT_CD`, `CAL_YR`, `HOURS_WORKED`, `FISCAL_QTR`, `CAL_QTR` |
| Inspections | 45 | MSHA inspection events | `EVENT_NO`, `MINE_ID`, `INSPECTION_BEGIN_DT`, `CAL_YR`, `FISCAL_QTR`, `INSPECTION_END_DT`, `ACTIVITY`, `DRAGLINES` |
| Violations | 61 | Citations and orders from inspections | `EVENT_NO`, `MINE_ID`, `VIOLATOR_ID`, `MINE_TYPE`, `VIOLATION_OCCUR_DT`, `CAL_QTR`, `PART_SECTION` |

### 5.2 Record Relationships and Analytical Tables

MINE_ID links incidents, mine attributes, employment, and inspections to a mine. EVENT_NO connects applicable inspection and violation records. Employment is recorded by quarter and may include subunits. Because one mine can have many incidents and one inspection can have multiple violations, direct unaggregated joins could duplicate injury records. The cleaned data will therefore be organized into an incident-level table with one row per eligible injury and a mine-quarter table containing injury counts, matching employment-hours, and historical enforcement measures. Mine-quarter observations will be aggregated into mine-year observations for the primary following-year risk analysis. Join coverage, aggregation rules, and exclusions will be documented.

### 5.3 Anticipated data challenges and feasibility

The main issues are inconsistent parsing of pipe-delimited files, missing-value codes such as ?, NULL, or NO VALUE FOUND, duplicate or unmatched records, and calendar-versus-fiscal reporting dates. Current mine attributes may not accurately describe a mine's historical state. Some reported accidents may lack corresponding employment-hours. The team will use a documented cleaning pipeline, validate unique keys and join rates, and flag periods with zero or missing exposure. Matching numerator and denominator coverage is especially important: operator injury counts will be compared against corresponding operator employee-hours, while contractor incidents will be treated separately unless suitable contractor exposure data is available. Raw records and large files will be kept outside GitHub; reproducible download instructions and compact outputs will be provided instead.

## 6.0 Data Science Approach

We will examine mine safety at two levels: the characteristics associated with severe reported injuries and the ability of historical safety information to predict mine-level injury rates in the following year. Descriptive analysis will establish the main patterns, while simple models will assess relationships and predictive value. The emphasis will be on findings that can be interpreted in terms of mining conditions and used to inform safety decisions.

### 6.1 Data preparation and integration

We will prepare the five MSHA datasets by checking parsing, standardizing missing-value markers, converting dates and numerical fields, and identifying duplicate records. Mine identifiers will remain text to preserve leading zeros. The initial annual analysis will cover 2000–2025, subject to completeness checks. The supplied 2026 employment data contains only the first two quarters, so 2026 will not be treated as a complete annual observation.

We will construct an incident-level table containing one row per eligible reported injury record and a mine-quarter table containing injury counts, employee-hours, employment and enforcement information. MINE_ID will connect records to mines, while EVENT_NO will connect violations to inspections. Sources will be aggregated to the required level before joining, and match rates will be reported to identify missing links or duplicated counts.

The supplied employment records describe operator employees. Exposure-adjusted rates will therefore use matching operator injury records; contractor injuries will be analyzed separately unless matching contractor-hours data is obtained. Subunit coverage will also be aligned between injury counts and hours. Positive-exposure periods without reported injuries will be retained after checking source coverage, while missing or zero hours will be flagged.

Quarterly records will be aggregated into mine-years for annual prediction. Hours will be summed, while employee counts will be summarized as average employment rather than added across quarters. Current mine attributes will not automatically be assumed to represent historical conditions.

### 6.2 Exploratory and statistical analysis

We will examine injury frequency, severity and accident mechanisms across years, commodities, mine types, work locations and worker-experience groups. Underground metal mines will receive particular attention because of their relevance to Ontario hard-rock mining.

Exposure-adjusted rates will be calculated as:

**Injury rate = eligible operator injury count × 200,000 ÷ corresponding operator employee-hours**

Group rates will use total injuries and total hours rather than an unweighted average of mine rates. Time-series plots, grouped charts and summary tables will show patterns alongside sample sizes and exposure.

We will compare severity proportions across categorical characteristics and worker-experience distributions across severity groups. Statistical comparisons will be selected according to sample size and data structure, accounting for repeated observations within mines where feasible. Sparse categories will be combined using documented engineering reasoning. Equipment-related findings will acknowledge that approximately 55% of records contain “NO VALUE FOUND,” which cannot automatically be interpreted as no equipment involvement.

As an extension, the accident NARRATIVE field will be analyzed descriptively. After basic text cleaning, keyword frequencies (TF-IDF) and simple clustering will be used to identify common themes in accident descriptions, and to compare themes between serious and less serious injuries. Because narratives often describe the injury itself, they will not be used as inputs to the severity or mine-level models.

### 6.3 Injury-severity analysis and modelling

The primary target will distinguish fatality or permanent disability (DEGREE_INJURY_CD 01–02) from other eligible injury outcomes (03–06). The supplied data contain 3,698 such records, approximately 1.6% of codes 01–06, making class imbalance an important modelling consideration. As a secondary, more balanced target, we will also model lost-time injuries (codes 01–04) against injuries without lost time (05–06), which make up roughly half of eligible records. This allows us to compare how predictors behave for serious versus moderate outcomes. Accident-only records, unknown severity and other categories will be excluded and documented separately.

Logistic regression and a decision tree will provide interpretable starting models; a random forest may be added if time permits. Candidate predictors include mine characteristics, work location and worker experience. Activity and equipment information may support retrospective analysis where sufficiently complete.

The severity model will estimate outcomes among reported injuries, rather than predict whether an accident will occur. Any preventive interpretation will require predictors that could be known before the incident. Injury nature, affected body part, days lost, restricted days, schedule charges, return-to-work information and outcome-revealing narrative text will be excluded from preventive predictors.

### 6.4 Future mine-level risk modelling

We will use information from calendar year (t) to predict each eligible mine’s operator injury rate in year (t+1). Candidate inputs will include prior injury rates, employee-hours, average employment, mine characteristics, inspection frequency and hours, and violation counts or classifications.

Features will respect their reporting dates: inspection year fields refer to the inspection end date, while violation year fields refer to the citation issue date. Only information available by the prediction cutoff will be used. Accident-investigation records and later updates that reveal future outcomes will be excluded where identifiable.

A simple regression model will be compared with a baseline that predicts the following year’s rate using the previous year’s rate. Models with and without enforcement features will assess whether inspection and violation history adds predictive value. Small-exposure mine-years will be examined separately because their rates can be unstable. If direct rate prediction proves unsuitable, we will consider an exposure-aware count model and explain how future exposure would be estimated.

### 6.5 Reproducibility

GitHub will contain download instructions, data dictionaries, cleaning and analysis scripts, model settings and documented exclusions. Large raw files will remain outside the repository. Imputation, scaling and data-driven category grouping will be fitted using training data only. Another team member will review the code and reproduce the main outputs.

## 7.0 Evaluation and Success Criteria

Success will mean producing credible answers to the research questions, fair comparisons of predictive methods and useful engineering interpretations. Strong patterns or highly accurate predictions are not required if weak results are evaluated honestly.

### 7.1 Evaluation of the analytical findings

The analysis should describe changes in reported injuries, identify characteristics associated with severe outcomes, and compare safety performance using matched injury counts and exposure. Figures and tables will state units, sample sizes and exclusions.

We will check whether important patterns persist across years and mine types, including underground metal mines. Sensitivity checks will examine the effects of missing information, incomplete recent records and small-exposure groups. Interpretations will explain how findings could support training, hazard controls or inspection priorities without treating associations as proof of causation.

### 7.2 Evaluation of injury-severity models

Earlier years will be used for training, a later period for model selection, and the most recent sufficiently complete period for testing. Date boundaries will be chosen after examining coverage and serious-injury counts. The test set will remain separate until modelling decisions are finalized.

Evaluation will emphasize serious-class precision, recall, F1 score, precision-recall performance and a confusion matrix. Accuracy will be supplementary because most eligible records are outside the serious category. Models will be compared with a majority-class baseline. Class weighting and decision thresholds will be selected using training and validation data only. Where feasible, a separate test on mines absent from training will assess transfer to other operations.

### 7.3 Evaluation of future mine-level risk

Following-year injury-rate predictions will be compared with observed rates using mean absolute error and root mean squared error. We will assess improvement over the previous-year-rate baseline and compare models with and without enforcement information.

Prediction errors will be examined across mine types and exposure levels to determine whether performance is consistent. Training observations will precede test outcomes chronologically, and every predictor must be available before the year being predicted.

### 7.4 Overall success and limitations

The final project should provide a reproducible dataset, supported answers to the research questions, clear visualizations and an evidence-based discussion of engineering value. We will document missing information, unmatched records, reporting differences, historical-attribute limitations and uncertainty in small groups.

Poor model performance will be reported as a finding. If a modelling task proves infeasible, we will explain why, retain the relevant descriptive analysis and discuss a justified revision with the mentor. Applying findings to Canadian mines will require consideration of differences in regulation, reporting and operating conditions.

## 8.0 Project Plan and Team Organization

### 8.1 Division of Responsibilities

Our team consists of four members, with each member taking responsibility for a specific part of the project. Tasks will be divided based on the main stages of the project, including data preparation, analysis, modelling, visualization, and documentation. Although each member has a main responsibility, we will also support one another when needed to ensure that the workload is balanced and the project stays on schedule.

| Team Member | Main Responsibility | Main Tasks |
|---|---|---|
| Peter Haroon | Data collection and preparation | Download and clean the five MSHA datasets; standardize missing values; build the injury-level and mine-year tables |
| Eric Kim | Data Analysis and Modelling | Define severity targets; build and evaluate logistic regression, decision tree and random forest models; identify key predictors, narrative analysis |
| Yash Borad | Project Coordination and Visualization | Track project progress, assist with data preparation and cleaning; produce all figures and diagrams; coordinate meetings and assemble deliverables, next-year mine injury rate model |
| Haeon Shin | Documentation and GitHub Management | Organize the GitHub repository, maintain the README and project documentation, record data cleaning decisions, and support data preparation |

Each member will also contribute to writing and reviewing the final report. Completed work will be reviewed by another team member before being included in the final submission.

### 8.2 Work Breakdown Structure and Major Tasks

We will use a shared Excel Work Breakdown Structure (WBS) to organize the project and track our progress. The WBS will include individual tasks, assigned members, reviewers, start and due dates, and completion status. It will help us identify unfinished work, manage deadlines, and adjust responsibilities when necessary.

Based on our planned data science workflow, the project will be divided into six main stages:

1. Project Planning and Proposal: Define the engineering problem, establish research questions, assign responsibilities, and prepare the project proposal and GitHub repository.

2. Data Collection and Preparation: Download the five MSHA datasets, inspect the raw files, handle missing values and duplicates, standardize data formats, and combine the datasets. This stage will produce cleaned incident-level and mine-year datasets.

3. Exploratory and Statistical Analysis: Examine accident trends, injury severity, mining conditions, and worker experience. We will also calculate injury rates using hours worked and use statistical methods to identify meaningful relationships.

4. Feature Engineering and Modelling: Prepare relevant input variables and develop models for injury severity and mine-level risk. We will investigate whether historical accident, employment, inspection, and violation records can help identify mines with higher risk in the following year.

5. Evaluation and Engineering Interpretation: Compare model performance with baseline methods, examine important factors, and evaluate the reliability of our findings. We will also discuss how the results could support mine safety decisions and identify limitations in the data.

6. Final Report and Presentation: Prepare the final report, organize the analysis code and supporting figures, review the results, and complete the final presentation.

Some tasks may overlap, while others will depend on earlier stages. For example, the datasets must be cleaned and integrated before the main analysis and modelling can be completed. These dependencies will be recorded in the WBS.

### 8.3 Expected Timeline

The project will follow the main course milestones. We plan to set internal deadlines approximately two days before each official submission to allow time for review and corrections.

| Dates | Main Activities | Milestone |
|---|---|---|
| Oct 5 - 11 | Complete project proposal, assign responsibilities, and organize GitHub repository | Deliverable 1 (Oct 11) |
| Oct 12 - 25 | Collect, clean, and integrate MSHA datasets, prepare data dictionary, and create initial visualizations | Deliverable 2 (Oct 25) |
| Oct 26 - Nov 6 | Perform exploratory and statistical analysis, calculate injury rates, and prepare preliminary models | Progress Demo (Nov 6) |
| Nov 7 - Week 12 | Develop and evaluate models, compare results, and interpret engineering findings | Final Presentation (Week 12) |
| Week 12 - Dec 6 | Complete final report, review code and documentation, and organize final deliverables | Final Submission (Dec 6) |

This timeline may be adjusted depending on the progress of the analysis and any challenges encountered during data preparation or modelling.

### 8.4 Meetings and Communication

Our team plans to do an online meeting once a week on Monday 8 pm for approximately 45 minutes. During these meetings, we will review completed tasks, discuss problems, update the WBS, and assign tasks for the following week. Additional meetings may be arranged before major deadlines.

WhatsApp will be used for daily communication and progress updates. GitHub will serve as our main workspace for storing code, documents, and project deliverables. Each member will update their assigned tasks in the WBS, and completed work will be reviewed by another team member before being finalized. By following this plan, we aim to maintain clear communication, distribute responsibilities fairly, and complete the project on schedule.

## 9.0 Supporting Diagrams and Visualizations

The figures below summarize the hazards motivating this project, the planned data science workflow, and the structure of the data pipeline. Together they show how MSHA records will be turned into analysis tables, models, and engineering findings.

### 9.1 Mining hazards and their sources

![Mining hazards and their sources](mining-hazards.png)

Figure 1. Mining hazards and possible sources. The illustration is conceptual and is not to scale.

Figure 1 shows the main hazard groups in surface and underground mines, simplified from MSHA accident categories. Hazards such as ground failure, powered haulage and machinery correspond directly to accident classifications in the MSHA data and will be examined in our severity analysis. Dust and noise are included for context but mainly relate to occupational illness, which is outside the scope of this project.

### 9.2 Data science workflow

![Data science workflow](workflow-diagram.png)

Figure 2. Project workflow. Exploratory analysis, feature development, and model assessment may be revisited as data-quality issues are resolved.

Figure 2 outlines the eight stages of the project, from collecting the MSHA files to evaluating results. After cleaning and integration, exploratory analysis and injury rates establish the main patterns before two models are developed: one for injury severity and one for each mine’s injury rate in the following year. Evaluation results will feed back into feature and model refinement.

### 9.3 Data architecture

![Data architecture](architecture-diagram.png)

Figure 3. Proposed data architecture. Quarterly records are aggregated to mine-years for the following-year risk model. Narrative analysis is an optional extension and is used descriptively only.

Figure 3 shows how the five MSHA datasets are cleaned, joined, and organized into three analysis tables. The incident table supports the severity models, the mine-year table supports injury-rate comparisons and the following-year risk model, and the narrative corpus supports an optional descriptive analysis of accident themes. Records are aggregated before joining to avoid duplicated injury counts.

## 10.0 Risks and Mitigation

Because the project combines large real-world datasets and two modelling tasks, risks will be reviewed during weekly meetings. The WBS will help the team identify affected tasks, assign corrective actions, and revise the schedule if necessary.

| Risk | Impact | Mitigation |
|---|---|---|
| Data leakage: Some fields, such as days lost, injury type, and body part, are only known after an accident. Some violations may also be related to an accident | Models may appear accurate but may not help prevent injuries | Use only information available before an incident for severity prediction. For the mine-level model, use violations from the previous year and exclude accident investigations |
| Missing and inconsistent data: Values such as “?” and “No Value Found” are common, and equipment information is missing for about half of the injuries | Less data for analysis or misleading results | Separate values that do not apply from those that are unknown. Report missing values for each feature |
| Too many categories: There are 203 occupations, 100 activities, and 70 equipment types | Models may be less reliable and harder to understand | Combine similar categories using the team's mining knowledge and group rare categories under “Other” |
| Incomplete recent records: Some injuries from 2025–2026 may still be open, and permanent disability may be assigned after the initial report. | Recent serious injuries may be incorrectly classified as minor | Exclude the most recent months from modelling or compare results with and without these records |
| Changes in workforce size: Employment, especially in coal mining, has decreased since 2000. The COVID-19 pandemic also affected 2020 | Injury trends may reflect changes in workforce size rather than safety | Calculate injury rates per 200,000 hours worked and use a time-based split for training and testing |
| Differences in reporting: The data only includes reported incidents, and reporting practices may vary between mines and sectors | Differences in the results may be due to reporting practices rather than actual safety risks | Acknowledge this limitation, avoid making claims about cause and effect, and compare results within each sector |
| Large datasets: The Violations and Inspections files are large and may take a long time to load or share | Delays in completing the mine-level analysis | Load only the required columns, filter data from 2000 onward, summarize records by mine and year early, and avoid uploading raw data to GitHub |
| Limited Python experience: All team members are new to coding | Slower progress and an uneven workload | Use pair programming, keep the code simple and well documented, and have team members review all code, including AI-assisted code |
| Project scope: The project includes two modelling tasks, which may be difficult to complete within the available time | One part of the project may not be completed | If time becomes limited, the narrative text extension will be dropped first. If further reductions are needed, the models will be simplified by reducing the number of features or using a single model, rather than dropping a research question. The mentor will be notified if this arises. |
| Missed deadlines: Tasks may take longer than expected | Delays and increased pressure before submissions | Set internal deadlines two days before official deadlines, review progress during weekly meetings, and reassign tasks early if needed |

## References

[1] U.S. Department of Labor, Mine Safety and Health Administration, “MSHA Data and Reports / Open Government Data,” [Online]. Available: https://www.msha.gov/data-and-reports

[2] U.S. Congress, “Federal Mine Safety and Health Amendments Act of 1977,” Public Law 95-164, Nov. 9, 1977. [Online]. Available: https://uscode.house.gov/statutes/pl/95/164.pdf

[3] E. Rahimi, Y. Shekarian, N. Shekarian, and P. Roghanchi, “Accident analysis of mining industry in the United States—A retrospective study for 36 years,” Journal of Sustainable Mining, vol. 21, no. 1, 2022, doi: 10.46873/2300-3960.1345.

[4] S. Ural and S. Demirkol, “Evaluation of occupational safety and health in surface mines,” Safety Science, vol. 46, no. 6, pp. 1016–1024, 2008, doi: 10.1016/j.ssci.2007.11.010.

[5] H. S. Düzgün and N. Leveson, “Analysis of Soma mine disaster using causal analysis based on systems theory (CAST),” Safety Science, vol. 110, pp. 37–57, 2018, doi: 10.1016/j.ssci.2018.07.028.

[6] L. Sanmiquel, M. Bascompta, J. M. Rossell, H. F. Anticoi, and E. Guash, “Analysis of occupational accidents in underground and surface mining in Spain using data-mining techniques,” International Journal of Environmental Research and Public Health, vol. 15, no. 3, Art. 462, 2018, doi: 10.3390/ijerph15030462.
