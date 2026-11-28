# Registered Protocol V1 (Legacy) \- OSP CAMPAIGN ATLAS**  
**Author:** JFBV
**Version:** 1.0-Legacy 
**Date:** 2026-10-18  
**Coding schema reference:** FREEZE CODING SCHEMA V2 \- OSP CAMPAIGN ATLAS  
 (2026-10-15).  
**Data Schema reference:** DATASET SCHEMA V2 \- OSP CAMPAIGN ATLAS (2026-10-18).

## Summary and Objective**  
This project creates a dataset and atlas of Organizational Spear Phishing (OSP) campaigns, including its subtype Business Email Compromise (BEC). The coded campaigns come from public threat-intelligence reports published by vendors, government entities and non-profit organizations. The coding schema is frozen, and an independent second coder measures inter-rater agreement on a subset of campaigns.  
The expected outcomes are:

1. A dataset of campaigns and dataset of aggregated reports.  
2. An exclusion log.  
3. An atlas that describes how OSP campaigns are built (channels, tactics, pretexts and persuasion principles).

## Research questions**

* **RQ1:** Which persuasion principles predominate in OSP campaigns, and how do they vary by classification (Pure BEC, Pure Spear Phishing, Hybrid)?  
* **RQ2:** Which tactics appear most frequently, and how do they combine within a single campaign?

## Coding Schema and Variables.**  
This version of the “*Registered Protocol*” takes the variables, values and rules from the “FREEZE CODING SCHEMA V2 \- OSP CAMPAIGN ATLAS (2026-10-15)” y “DATASET SCHEMA V2 \- OSP CAMPAIGN ATLAS (2026-10-18)”

## Variables table**

| Group | Variable | Type | Values / Format | Confirmatory or Exploratory |
| :---- | :---- | :---- | :---- | :---- |
| Identification | campaign\_id | Text | Auto-generated, Unique per row (e.g., CMP-0001) | \- |
| Identification | report\_id | Text | Auto-generated, Unique per row (e.g., RPT-0001) | \- |
| Identification | coding\_date | Date | ISO 8601 \- Coordinated Universal Time “Zulu” (YYYY-MM-DDThh:mm:ssZ) | \- |
| Identification | coder | Categorical | Human coded LLM assisted Human verified Dual coded | \- |
| Identification | license | Categorical | Public domain / government work Creative Commons (specify variant) All rights reserved (research / fair-use citation only) \- Specify Not specified in the source Other (specify) | \- |
| Classification | attack\_classification | Categorical | Pure BEC (Impersonation \+ Fraud) Pure Spear Phishing (Targeted lure \+ Impersonation) Hybrid Campaign \- Targeting and impersonation necessary (other vector \- specify) Impersonation unnecessary (OUT OF SCOPE) No target selection (OUT OF SCOPE) | Confirmatory |
| Classification | Hybrid other vector | Free text | Name of the additional vector (e.g., AiTM, malvertising, compromised infrastructure). Required only for Hybrid. \[Confirm: Freeze V2 records the vector in the instead of using a fixed subtype list.\]  | Exploratory |
| Classification | targeting\_evidence | Free text | Explicit evidence of deliberate target selection. Not specified in the report Conflicting (see note) | Confirmatory |
| Taxonomy | tactics | Multi-label | Display \- name spoofing Domain spoofing Typosquatting / lookalike domain Homoglyph domain spoofing Fake reply-chain / thread hijacking Reply-To header manipulation Message encoding / obfuscation Compromised legitimate account (ATO) Mailbox rule manipulation Adversary-in-the-middle (AiTM) Compromised third-party vendor account Malicious attachment Malicious link / redirect Fake login / credential-collection page Other (specify) Not specified in the report Conflicting (see note) | Confirmatory (RQ2) |
| Taxonomy | persuasion\_principles | Multi-label | Reciprocity Consistency Social Proof Authority Liking Scarcity Commitment Urgency Other (specify) Not specified in the report | Confirmatory (RQ1) |
| Control | agreement\_rate | Numeric | “*N/A*” unless coder \= “*Dual coded*” 0% \- 100% | \- |

**Note:** All remaining variables (publisher, publisher\_type, publication\_date, case\_source\_type, campaign\_specificity, geographic\_scope, data\_source, incident Counts, etc.) follow the definitions of the frozen schema and are treated as descriptive.

## Coders**

| Role | Person | Liability |
| :---- | :---- | :---- |
| Primary coder | JFBV | Codes 100% of the campaigns. |
| Second coder | SSGV | Individually codes \[N campaigns or X% of the campaigns\]  |
| Judge | Judge | Resolves discrepancies that persist after discussion. |

## Campaigns: Universe, Selection and Inclusion.**

* **Universe:**   
  1. Public reports on OSP/BEC campaigns.  
  2. The published reports are sourced from:  
     * Microsoft Threat Intelligence.  
     * Proofpoint.  
     * Abnormal.  
     * Mandiant.  
     * Cofense  
     * APWG.  
     * FBI IC3.  
     * Among others.  
  3. The timeframe considered for the reports is between \[start date\] and \[end date\].

* **Inclusion criteria:**  
  1. The report must be based on real-life cases (Rule \#2).  
  2. The report must cover a single campaign with an identifiable sequence of events, i.e., enough detail on channel, role and pretext (Rule \#3).  
  3. The report must contain explicit evidence that the organization, sector, or role was deliberately selected (Test for targeting).  
  4. The impersonation of a person, role, organization, or service must be part of the attack path.

* **Exclusion criteria:**  
  1. A campaign is excluded when any of these “*OUT OF SCOPE*” results appears. Each exclusion is logged in the Exclusion Log:

| Variable | Result that triggers Exclusion | Rule |
| :---- | :---- | :---- |
| attack\_classification | No target selection (OUT OF SCOPE) Impersonation unnecessary (OUT OF SCOPE) | Rule \#1 |
| case\_source\_type | Non-real life case (OUT OF SCOPE) | Rule \#2 |
| campaign\_specificity | Multi-Campaign aggregate / Generalized trend (OUT OF SCOPE) | Rule \#3 |

* **Eligibility check:** Each candidate report is evaluated in specific order:  
  1. Rule \#1 \- Attack Classification.  
  2. Rule \#2 \- Case Source Type.  
  3. Rule \#3 \- Campaign Specificity

  If a candidate is excluded, coding stops and it is recorded in the Exclusion Log with the rule triggered, the reason, the date and the evaluator.


* **Selection method:** All reports from the aforementioned sources meet the inclusion criteria.

* **Planned size:** Up to 10 campaigns, corresponding to the 10 candidate reports in the list below. The final N is fixed after the eligibility check and equals the number of candidates that pass Rules \#1 to \#3, because the selection method includes every eligible public report from the listed publishers in the time window instead of a sample. The size is limited by the number of eligible public reports available, not by a target set in advance..

* **Campaign list:**  
  The candidate reports identified so far are listed below. A “*campaign\_id*” is assigned only when a candidate passes the eligibility check. Excluded candidates are move to the Exclusion Log.

| \# | Candidate report | Publisher | Status |
| :---- | :---- | :---- | :---- |
| 1 | Financially Motivated Threat Actor BREEZE COMET Targets Brazil \| Google Cloud Blog | Mandiant | Pending eligibility check |
| 2 | Lumma Stealer: Breaking down the delivery techniques and capabilities of a prolific infostealer \| Microsoft Security Blog | Microsoft Threat Intelligence | Pending eligibility check |
| 3 | Investigating targeted “payroll pirate” attacks affecting US universities \| Microsoft Security Blog | Microsoft Threat Intelligence | Pending eligibility check |
| 4 | Investigating Storm-2755: “Payroll pirate” attacks targeting Canadian employees \| Microsoft Security Blog | Microsoft Threat Intelligence | Pending eligibility check |
| 5 | SMBs Phishing Prevention, Analysis, \&amp; More \| Proofpoint US | Proofpoint | Pending eligibility check |
| 6 | TA453 Uses Impersonation to Capitalize on FOMO \| Proofpoint US | Proofpoint | Pending eligibility check |
| 7 | As Delta Variant Spreads, COVID-19 Themes Make Resurgence In Email Threats \| Proofpoint US | Proofpoint | Pending eligibility check |
| 8 | Security Brief: French BEC Threat Actor Targets Property Payments \| Proofpoint US | Proofpoint | Pending eligibility check |
| 9 | Security Brief: Job-themed email threats remain a preferred theme for threat actors \| Proofpoint US | Proofpoint | Pending eligibility check |
| 10 | TA4903: Actor Spoofs U.S. Government, Small Businesses in Phishing, BEC Bids \| Proofpoint US | Proofpoint | Pending eligibility check |

## Unit of Coding and Special Cases**

* **Unit of coding:** One campaign, identified by “*campaign\_id*”. Aggregated reports (statistics over a period and region) are not campaigns: they go to the Reports table, one row per report (“*report\_id*”).

* **Several reports on the same campaign:** Information is consolidated into a single row. The most detailed report is assigned as the primary source (“*publisher*”, “*publication\_date*”, “*information\_website*”), and additional reports are cited in “*note\_on\_ambiguity*”. If they disagree, both data points are documented.

* **Illustrative cases:** A case inside an aggregate report is coded only if it contains enough detail for channel, role, and pretext.  
    
* **Missing information:** For the “*agreement\_rate*” variable, the default value is “*N/A*”. For all other variables, missing data is coded as “*Not specified in the report*”. Variables such as channel, role, pretext, and timing must never be inferred.  
    
* **Ambiguous information:**  
  * The “*persuasion\_principles*” variable is the only one permitted to be inferred, but this inference must be strictly and exclusively grounded in the explicit text of the pretext or request (e.g., Authority only if an executive is impersonated, Urgency only if a deadline is stated). If inferred, it must be explicitly marked in the “*note\_on\_ambiguity*” variable as “*Inferred*”  
  * If a role is only mentioned generically (e.g., “*executive*”), it is coded “*Executive (unspecified)*”  
  * If a specific ambiguity is not covered by any existing rule, it must be documented in “*note\_on\_ambiguity*” and recorded in the Decision Log to serve as a precedent.  
* **Multiple labels:** For multi-label variables (persuasion\_principles, tactics), all applicable values are recorded. For single-value variables, a value is never chosen arbitrarily: If the information conflicts, it is coded as “*Conflicting (see note)*”, both data points are documented, and no averaging or estimation is used.

## Agreement Measures

| Variable | Measure | Interpretation criterion |
| :---- | :---- | :---- |
| attack\_classification | Cohen’s kappa and % agreement | $\kappa \ \geq \ 0.60$ |
| Hybrid other vector | % agreement after normalizing vector names | $\geq \ [80%]$ |
| targeting\_evidence | Cohen’s kappa on presence/absence of explicit evidence, plus % agreement | $\kappa \ \geq \ 0.60$ |
| persuasion\_principles | Cohen’s kappa per label (each label as present / absent) | $\kappa \ \geq \ 0.60$ per label |
| tactics | Cohen’s kappa per label (each label as present / absent) | $\kappa \ \geq \ 0.60$ per label |
| Row (all variables) | % agreement after coding all variable in the row | $\geq \ [80%]$ |

Reference scale:** Landis and Koch, fixed in advance.

**Unit of comparison:** The dual-coded rows. Row-level “*agreement\_rate*” is the number of compared variables with identical values divided by the number of variables compared. Cohen’s kappa is computed per variable across the dual-coded sample and reported in the coding and agreement protocol, not stored in the row. Labels that appear fewer than \[5\] times in the samples are reported with % agreement only.

**When computed:** After the pilot and when coding is complete, always on the coders’ original values (before discussion).

**If a variable does not reach the threshold:** The definition is reviewed and the pilot subset recoded; if it still does not reach the threshold in the main run, the variable is reported as exploratory and the limitation is stated.

## Independence, Discrepancies and Changes**  
### Independence:** 

* Each coder must work independently and blind to the other’s results. A row can only be coded as “*Dual coded*” if the second coder has never reviewed the first coder’s output or the LLM’s output.  
* A row where a human only verifies the LLM’s coding output must be marked as “*Human verified*”, never as “*Dual coded*”.


### Resolving discrepancies:**   
The values coded by each coder must be preserved as evidence in separate documents, and discrepancies must be recorded prior to any discussion or reconciliation. Afterward, the coders discuss the issues; If discrepancies persist, the Judge makes the final decision. Ultimately, the records must include both the original independent codings and the final resolved outcome.

### Documenting changes:**

* Every change must be documented in the Decision Log, including the date, reason, and schema version used.  
* Any deviation that occurs during the execution of this protocol must be recorded as such.  
* After the pilot test, the schema is frozen, and any subsequent changes must be logged.  
* If a closed category changes during the main coding phase, the change must be recorded in the Decision Log, and all rows must be re-evaluated.

## Registration and Archiving**

* **Registration platform: \[Registration Platform\]**  
* **Date and time:** 2026-10-19T08:36:47Z  
* **Deposited files:**   
  * Freeze Coding Schema V2.  
  * Dataset Schema V2.  
  * Decision Log.  
  * Exclusion Log.  
  * Registered Protocol V1 (This document).

## Version History**

| Version | Date | Change |
| :---- | :---- | :---- |
| 1.0 | 2026-10-18 | Initial registration |

