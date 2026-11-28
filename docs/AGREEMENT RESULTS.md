# Agreement Results

## Scope and method

The comparison uses the [JFBV coding worksheet](<./dual-coded/OSP CAMPAIGNS CODING WORKSHEET - JFBV.xlsx>) and [SBS coding worksheet](<./dual-coded/OSP CAMPAIGNS CODING WORKSHEET - SBS.xlsx>). Worksheet variables were matched by their names, not by row position; nested role fields were compared individually. Rates cover the 22 analytical campaign variables used by the agreement service, excluding administrative fields. The table reports both normalized exact agreement and a conservative semantic review. For the semantic review, paraphrases count when they convey the same key fact; closed categories, dates, and taxonomy labels remain exact, and material differences or omissions (such as a different channel sequence) remain disagreements. For multi-value fields, the taxonomy labels must match; an `Other (specify)` description may be paraphrased if it identifies the same tactic. License wording counts as equivalent only when its rights category, holder, and year agree.

The JFBV worksheet values were transcribed from the existing JFBV JSON coding. Therefore, this is a comparison of the existing JFBV and SBS codings, not a fully independent recoding or an independent inter-rater reliability study. The semantic review is a single conservative review, not independent adjudication. Primary coding values remain unchanged.

## Directly matched campaigns

| Primary campaign | SBS worksheet match | Normalized exact agreement | Semantic review | Stored rate | Meets 80% semantic threshold |
| --- | --- | ---: | ---: | ---: | --- |
| CMP-0003 — Lumma | I — Lumma | 10/22 (45.45%) | 17/22 (77.27%) | 77% | No |
| CMP-0002 — Storm-2657 | J — Storm-2657 | 10/22 (45.45%) | 17/22 (77.27%) | 77% | No |
| CMP-0001 — Storm-2755 | K — Storm-2755* | 11/22 (50.00%) | 18/22 (81.82%) | 82% | Yes |
| CMP-0011 — TA444 | M — TA444 | 7/22 (31.82%) | 16/22 (72.73%) | 73% | No |
| **Total / mean** | **4 matched pairs** | **38/88 (43.18%)** | **68/88 (77.27%)** | — | **1/4** |

The dataset stores the semantic rates rounded to whole percentages. The strict rates are retained here for transparency. `Dual coded` means both codings are available; it does not itself mean that a pair reached the 80% threshold.

*The SBS column K header is misspelled `storm-2766`; its campaign title and source identify it as the Storm-2755 sample. The workbook was not altered to correct this label.*

Additional fields counted as semantically equivalent, despite wording differences:

- **CMP-0003:** `targeting_evidence`, `target`, `tactics`, `role_impersonated`, `role_victim`, `request`, `pretext`.
- **CMP-0002:** `campaign_name`, `targeting_evidence`, `target`, `role_victim`, `request`, `pretext`, `impact`.
- **CMP-0001:** `campaign_name`, `targeting_evidence`, `role_attacker`, `role_impersonated`, `request`, `pretext`, `impact`.
- **CMP-0011:** `targeting_evidence`, `target`, `channels`, `role_attacker`, `role_impersonated`, `role_victim`, `request`, `pretext`, `license`.

Fields that remained disagreements after the semantic review:

| Campaign | Fields not semantically aligned |
| --- | --- |
| CMP-0003 | `campaign_name`, `publisher`, `channels`, `role_attacker`, `persuasion_principles` |
| CMP-0002 | `publication_date`, `channels`, `tactics`, `role_impersonated`, `persuasion_principles` |
| CMP-0001 | `publisher`, `attack_classification`, `channels`, `tactics` |
| CMP-0011 | `campaign_name`, `publisher`, `publication_date`, `channel_transition`, `tactics`, `persuasion_principles` |

These include different dates, closed categories or taxonomy selections, materially different channel sequences, and cases where one field describes a report while the other names a specific campaign.

## Strict agreement by coding dimension

| Dimension | Result | Interpretation |
| --- | --- | --- |
| Attack classification | 3/4 (75%); Cohen's κ = 0.60 | Meets the protocol's κ ≥ 0.60 criterion. |
| Targeting-evidence presence | 4/4 (100%); Cohen's κ = 1.00 | All four pairs were marked present by both coders; with no negative cases, κ is not informative. |
| Exact tactics-set agreement | 0/4 (0%) | No pair had identical full tactics sets. |
| Exact persuasion-principles-set agreement | 1/4 (25%) | One pair had identical full sets. |
| Hybrid “other vector” agreement | 0/1 (0%) | Only one pair was coded as hybrid by both coders; its vectors differed. |

For taxonomy labels, the figures below are binary presence/absence agreement across the four pairs. `JFBV/SBS` gives each coder's number of positive records. Per-label κ is omitted because no label appeared in five or more records for either coder, as required by the protocol.

| Taxonomy label | JFBV/SBS occurrences | Presence agreement |
| --- | ---: | ---: |
| Display - name spoofing | 1/0 | 75% |
| Compromised legitimate account (ATO) | 2/2 | 100% |
| Mailbox rule manipulation | 2/2 | 100% |
| Adversary-in-the-middle (AiTM) | 2/2 | 100% |
| Malicious link / redirect | 2/3 | 75% |
| Fake login / credential-collection page | 0/1 | 75% |
| Other (specify) tactics | 2/3 | 75% |
| Authority | 1/1 | 100% |
| Urgency | 3/2 | 25% |
| Not specified in the report (persuasion) | 1/1 | 50% |

## Exclusion-rule comparison

Four exclusion decisions could be matched to the same source in both logs: Breeze Comet, TA2900, TA4903, and TA542. Their exclusion rules agree in all four cases (4/4, 100%).

TA4557 is not included in that rate. The JFBV entry points to Proofpoint's job-themed email-threat source, while the SBS `ta4557` exclusion-log entry points to the French BEC property-payments source (also listed as `ta2900`) and gives a different rule. The source mapping is ambiguous, so this case remains unresolved rather than being counted as agreement or disagreement.

## Records not marked dual coded

- **TA453 (CMP-0008, CMP-0009, CMP-0010):** JFBV has three distinct campaign records, while SBS has one report-level TA453 entry. There is no one-to-one mapping between the coding units.
- **TA4903 and TA542 campaign records:** the JFBV records describe specific cases from sources that SBS coded at the broader report level as out of scope. These are not direct same-unit campaign pairs.
- The report dataset was not changed; no matching report-level coding pairs were established.

## Dataset preservation

Only `coder` and `agreement_rate` were updated for CMP-0001, CMP-0002, CMP-0003, and CMP-0011. Their primary coding values, all other campaigns, the reports dataset, and the exclusion log remain unchanged.

Pre-update dataset copies are in [`data/backups/pre-dual-coded-2026-11-26/`](../data/backups/pre-dual-coded-2026-11-26/):

- [campaigns-dataset.json](../data/backups/pre-dual-coded-2026-11-26/campaigns-dataset.json)
- [reports-dataset.json](../data/backups/pre-dual-coded-2026-11-26/reports-dataset.json)
- [exclusion-log.json](../data/backups/pre-dual-coded-2026-11-26/exclusion-log.json)