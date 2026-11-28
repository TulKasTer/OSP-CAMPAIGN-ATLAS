# Decision Log — (OSP Campaign Atlas)

## Week 02
---

### Entry 1 — BEC Campaign and Report Scope Criteria

**Date:** 2026-08-21 \
**Decision:** A BEC campaign is within the project scope if it meets all of the following criteria: \
- It includes at least one email with fraudulent intent.
- The fraudulent emails use social engineering techniques.
- The attacker’s objective is financial or informational gain.
- There is at least one instance of impersonation within the campaign.
- The campaign is excluded if the fraud can be carried out without relying on identity impersonation via messaging. This criterion arose from the analysis of the “Storm-2755” campaign: the attacker group already had some access to the systems and acted without needing to carry out a BEC, which can make the latter seem negligible.
Reports are within scope only if they focus on a specific campaign.
**Rationale:** These criteria define the campaign characteristics and report specificity required for inclusion in the project.

---

## Week 03
---

### Entry 1 — Including Quantitative Data from Reports

**Date:** 2026-08-26 \
**Decision:** Include data from annual, quarterly, and landscape reports within scope, and present it in a section separate from campaign analyses. \
**Rationale:** Hard numbers, such as the number of incidents and the financial losses caused by BEC fraud, are important to justify why BEC remains an ongoing problem. The project will therefore have one section for campaigns and another for reports with hard data.

---



## Week 04
---

**Date:** 2026-08-21 \
**Decision:**
**Rationale:**


## Week 05
---

### Entry 1 — Scope Criteria and Persuasion Taxonomy

**Date:** 2026-09-10 \
**Decision:** Taking into account the points sent in the “Week 4 Review” email, add the following criteria for a campaign to be considered in scope. These criteria were included in the first dry-run agreement from this point onward: \
- The campaign must begin with identity impersonation intended to manipulate an organization member so that the attacker can obtain financial or informational resources.
- The campaign must be based on a real campaign, not a fictional case.
- Campaigns must have a distinguishable and individual sequence of events.
Modify “Coding Scheme V1” by adopting the persuasion-principle taxonomy from the paper “Cognitive triaging of phishing attacks,” because it provides a definition and examples of phishing text related to each principle. The values previously considered in Coding Scheme V1 were taken from “On the anatomy of social engineering attacks—A literature-based dissection of successful attacks.” Both papers represent the same principles, which they draw from Cialdini’s book “Influence: The Psychology of Persuasion.”
**Rationale:** The new scope criteria were added following the Week 4 review. The taxonomy change provides definitions and examples for coding persuasion principles.

---


## R01
---

### Entry 1 — Scope Expansion and Persuasion-Principle Coding

**Date:** 2026-09-20 \
**Decision:**
- Slightly expand the scope. When reviewing BEC campaign documents, many campaigns were considered out of scope because hybrid campaigns had to meet the combination (Tactic + Impersonation + Fraud), which applied to very few tactics, mostly name & domain spoofing and lookalike domains. This was because the focus was on campaigns exhibiting traditional BEC fraud. Therefore, include ATO, AiTM, mailbox rule manipulation, and compromise of a third-party vendor account as tactics, allowing more campaigns to be coded while still seeking campaigns that follow a path similar to BEC campaigns (Impersonation + Fraud).
- Update the persuasion-principle taxonomy. Analysis of reports previously considered “OUT OF SCOPE” showed that some principles were not being identified correctly, even after strengthening Coding Scheme V1 with the taxonomy. For example, urgency is indirectly associated with scarcity. Although this was detected during review, it showed that further adjustments to Coding Scheme V1 are needed: if the LLM cannot detect an indirect principle, another person using the scheme may also miss it, which ideally should not happen.
- For exceptional cases, allow the persuasion principles in emails to be inferred. A simple test with a campaign continued to miss persuasion principles, including urgency, which had been added to improve coverage. Since the expected result was not achieved, allow this variable to be inferred when supported by report materials, such as email images or transcripts.
**Rationale:** The scope expansion makes relevant hybrid campaigns codable, while the taxonomy update and allowance for evidence-based inference address gaps in persuasion-principle detection.

---


## Week 06
---

**Date:** 2026-08-21
**Decision:**
**Rationale:**


## Week 07
---

**Date:** 2026-08-21
**Decision:**
**Rationale:**


## Week 08
---

### Entry 1 — Removing the License Variable

**Date:** 2026-10-11 \
**Decision:** Remove the License variable from both tables (campaign and report). \
**Rationale:** This variable is often not explicitly provided on the page where reports are checked, leaving the license type to the analyst’s interpretation or research. This was also considered from the LLM perspective: the value may always require human verification, and allowing the model to determine it could lead to hallucinations if the model is not fully calibrated.

---


## Week 09
---

**Date:** 2026-08-21 \
**Decision:**
**Rationale:**


## Week 10
---

**Date:** 2026-08-21 \
**Decision:**
**Rationale:**


## Week 11
---

### Entry 1 — Minimum Threshold Definition for Canonical Templates

**Date:** 2026-11-22 \
**Decision:** Set a minimum threshold of 3 campaigns to consolidate a canonical template. \
**Rationale:** Prevent creating templates from isolated incidents and ensure that every canonical pattern reflects genuine recurrence across the frozen dataset.
Alternatives Considered and Rejected: A threshold of 2 campaigns (overly sensitive to minor coincidences) or a fixed percentage threshold chosen after inspecting signature dispersion.
Impact on Data and Results: Signatures with fewer than 3 campaigns are documented separately as outlier/non-template cases that do not fit any canonical template.

---

### Entry 2 — Freezing the In-Scope Dataset (V2.1 - OSP)

**Date:** 2026-11-22 \
**Decision:** Freeze the analysis snapshot at `data/dataset_v1_FROZEN.csv` in read-only mode (`0o444`, SHA-256 `07d49ea72da442e971ff266deac3f612c4a985dd307db0e1e05c99acf774e249`) derived from `data/dataset/campaigns-dataset.json`. \
**Rationale:** Enforce strict reproducibility and immutability during Week 11 frequency counts while verifying in-scope eligibility under the frozen coding scheme (V2.1 - OSP).
Alternatives Considered and Rejected: Running scripts directly against mutable JSON working files or including pending LLM-assisted review candidates or generalized trend reports lacking an isolable campaign case.
Impact on Data and Results: Fixes the constant denominator at `N = 69` valid in-scope campaigns (`campaign_specificity == "Single campaign"` and `case_source_type` in `{"Standalone campaign report", "Illustrative case within aggregate report"}`), with `0` ID overlap against the `63` Exclusion Log records in `data/dataset/exclusion-log.json`. Confirmed that `9` aggregate report URLs appear in both `campaigns-dataset.json` (illustrative single campaigns coded under Decision Rule #8) and `exclusion-log.json` (generalized sections/cases excluded from the same source), keeping both record sets strictly separated.

---

### Entry 3 — Five-Variable Signature Homologation Rules and Multi-Value Handling via `explode()`

**Date:** 2026-11-22 \
**Decision:** Standardize the 5-variable campaign signature (`initial_channel -> next_channels -> role_impersonated -> pretext -> request`) via explicit deterministic rules in `analysis/canonical_analysis.py`, and expand multi-valued fields (`tactics`, `persuasion_principles`) using `explode_multivalue()` (`explode()`). \
**Rationale:** Collapse semantically equivalent label variants (e.g., partner/vendor naming differences, internal C-suite titles, or equivalent billing/payroll banking change phrasing) while preserving full auditability back to raw signatures and maintaining the `N = 69` denominator.
Alternatives Considered and Rejected: Grouping solely on exact raw text strings (yields 69 unique singletons due to descriptive narrative phrasing in `pretext` and `request`) or collapsing overly coarse categories (such as merging external vendor impersonation with dual executive+vendor impersonation or conflating credential capture pages with direct B2B wire redirection).
Impact on Data and Results: All mapping rules are version-controlled in executable code, yielding 40 distinct homologated signatures across 6 next-channel families, 9 impersonated-role classes (explicitly separating `Internal executive + External vendor (dual)` from external `vendor executives`), 12 pretexts, and 10 request classes. Multi-valued variables report prevalence over `N = 69`, explicitly noting that category percentages sum above 100% due to tactic co-occurrence.
