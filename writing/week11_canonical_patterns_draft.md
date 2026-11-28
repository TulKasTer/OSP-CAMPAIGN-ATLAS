# Week 11 — Canonical Template Extraction & Descriptive Counts (OSP Campaign Atlas V2.1)

**Frozen Dataset:** [`data/dataset_v1_FROZEN.csv`](../data/dataset_v1_FROZEN.csv) (`0o444`, read-only)  
**SHA-256:** `07d49ea72da442e971ff266deac3f612c4a985dd307db0e1e05c99acf774e249`  
**Constant Analysis Denominator:** **$N = 69$ in-scope campaigns (Coding Scheme V2.1 - OSP)**  
**Reproducible Script:** [`analysis/canonical_analysis.py`](../analysis/canonical_analysis.py)  
**Decision Log:** [`log/decision_log.md`](../log/decision_log.md)

---

## 1. Frozen Dataset Integrity and V2.1 Scope Verification

Prior to quantitative aggregation, [`analysis/freeze_dataset.py`](../analysis/freeze_dataset.py) validated all three V2.1 eligibility gates:

1. **Single-campaign specificity:** **100.0% ($69 / 69$)** of included records describe distinct, isolable campaigns (`campaign_specificity == "Single campaign"`).
2. **Valid case source types:** **$35 / 69$ ($50.7\%$)** originate from dedicated single-campaign disclosures (`Standalone campaign report`), and **$34 / 69$ ($49.3\%$)** represent sufficiently detailed illustrative cases extracted from aggregate threat reports (`Illustrative case within aggregate report`).
3. **Strict Exclusion Log separation:** **`0` campaigns** overlap by record ID with the `63` excluded entries in `data/dataset/exclusion-log.json` (`9` aggregate report URLs appear in both datasets solely because they contain both an isolable case coded under Decision Rule #8 and separate out-of-scope sections logged in the Exclusion Log).

All records are human-coded (`coder = "Human coded"`, `69 / 69`) across threat intelligence disclosures published between **2021 and 2026** (`65 / 69`, `94.2%`, security vendors; `4 / 69`, `5.8%`, government advisories).

---

## 2. Basic Descriptive Counts with Explicit Denominator ($N = 69$)

### 2.1 Single-Value Variables

| Variable / Category | Count ($n / N$) | Percentage |
| --- | ---: | ---: |
| **Attack Classification Family** | | |
| Pure Spear Phishing (Targeted lure + Impersonation) | 31 / 69 | 44.9% |
| Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM) | 19 / 69 | 27.5% |
| Pure BEC (Impersonation + Fraud) | 19 / 69 | 27.5% |
| **Channel Transition (`channel_transition`)** | | |
| Multiple transitions | 34 / 69 | 49.3% |
| None (single channel throughout) | 32 / 69 | 46.4% |
| Different email thread/domain | 2 / 69 | 2.9% |
| Other (`Messaging app > Corporate email`) | 1 / 69 | 1.4% |
| **Operational Timing (`timing_grouped`)** | | |
| Not specified in the report | 42 / 69 | 60.9% |
| Invoice payment cycle | 11 / 69 | 15.9% |
| Other specific operational/event window | 9 / 69 | 13.0% |
| Payroll cycle | 7 / 69 | 10.1% |
| **Reported Outcome (`outcome`)** | | |
| Not specified in the report | 61 / 69 | 88.4% |
| Successful (funds/data/credentials/access obtained) | 5 / 69 | 7.2% |
| Thwarted / Prevented | 3 / 69 | 4.3% |

![Figure 1 — Attack Classifications](../figures/fig1_attack_classifications.svg)

The corpus demonstrates a nearly symmetric split between single-channel administrative deception (`None (single channel throughout)`: `32 / 69`, `46.4%`) and multi-stage technical or cross-channel pivoting (`Multiple transitions`: `34 / 69`, `49.3%`). Meanwhile, high non-reporting rates for `outcome` (`88.4%`) and `timing` (`60.9%`) highlight that public threat disclosures predominantly document TTP mechanics and social pretexts rather than confirmed post-incident outcomes.

### 2.2 Multi-Value Variables via `explode()` (Percentages Exceed 100%)

To analyze `tactics` and `persuasion_principles`, `explode_multivalue()` expands each pipe-delimited cell into individual campaign-label pairs. Because campaigns routinely combine multiple tactics and psychological levers, percentages computed against **$N = 69$** exceed **100%**:

- **`tactics_grouped`**: **189 normalized tactic tags** across $N = 69$ campaigns (**2.74 tactics per campaign**, percentage sum = **273.9%**; ungrouped `tactics_detailed` yields **191 mentions**, `276.8%`).
  - `Display - name spoofing`: **30 / 69 (43.5%)**
  - `Malicious attachment`: **26 / 69 (37.7%)**
  - `Malicious link / redirect`: **24 / 69 (34.8%)**
  - `Typosquatting / lookalike domain`: **21 / 69 (30.4%)**
  - `Compromised legitimate account (ATO)`: **16 / 69 (23.2%)**
  - `Fake login / credential-collection page`: **14 / 69 (20.3%)**
  - `Fake reply-chain / thread hijacking`: **9 / 69 (13.0%)** and `Other - Specialized evasion / delivery technique`: **9 / 69 (13.0%)**
  - `Other - Quishing (QR code phishing)`: **8 / 69 (11.6%)**
  - `Adversary-in-the-middle (AiTM)`: **7 / 69 (10.1%)**
  - `Compromised third-party vendor account`: **5 / 69 (7.2%)** and `Other - Purely text-based social engineering (BEC)`: **5 / 69 (7.2%)**
- **`persuasion_principles_grouped`**: **114 total tags** across $N = 69$ campaigns (**1.65 principles per campaign**, percentage sum = **165.2%**).
  - `Authority`: **58 / 69 (84.1%)** — dominant anchor across organizational spear phishing and BEC.
  - `Urgency`: **30 / 69 (43.5%)** — second major trigger, concentrated in payment and payroll workflows.
  - `Liking`: **8 / 69 (11.6%)**, `Social Proof`: **5 / 69 (7.2%)**, `Not specified`: **4 / 69 (5.8%)**, `Curiosity / Financial incentive`: **3 / 69 (4.3%)**, `Technical deception`: **2 / 69 (2.9%)**, `Scarcity`: **2 / 69 (2.9%)**, `Consistency`: **1 / 69 (1.4%)**, `Reason / Justification`: **1 / 69 (1.4%)**.

![Figure 2 — Exploded Tactics & Persuasion Principles](../figures/fig2_tactics_persuasion_exploded.svg)

### 2.3 Answering RQ1: Persuasion Principles by Attack Classification

> **RQ1:** *Which persuasion principles predominate in OSP campaigns, and how do they vary by classification (Pure BEC, Pure Spear Phishing, Hybrid)?*

Cross-tabulating `persuasion_principles_grouped` across the three attack classification families ([`analysis/outputs/rq1_persuasion_by_classification.csv`](../analysis/outputs/rq1_persuasion_by_classification.csv)) exposes distinct psychological profiles per threat category:

| Persuasion Principle (`grouped`) | Global ($N = 69$) | Pure BEC ($n = 19$) | Pure Spear Phishing ($n = 31$) | Hybrid Campaign ($n = 19$) |
| --- | ---: | ---: | ---: | ---: |
| **Authority** | 58 / 69 (84.1%) | **18 / 19 (94.7%)** | **26 / 31 (83.9%)** | **14 / 19 (73.7%)** |
| **Urgency** | 30 / 69 (43.5%) | **12 / 19 (63.2%)** | **8 / 31 (25.8%)** | **10 / 19 (52.6%)** |
| **Liking** | 8 / 69 (11.6%) | 1 / 19 (5.3%) | **6 / 31 (19.4%)** | 1 / 19 (5.3%) |
| **Social Proof** | 5 / 69 (7.2%) | 2 / 19 (10.5%) | 3 / 31 (9.7%) | 0 / 19 (0.0%) |
| **Not specified in the report** | 4 / 69 (5.8%) | 0 / 19 (0.0%) | 2 / 31 (6.5%) | 2 / 19 (10.5%) |
| **Other - Curiosity / Financial incentive** | 3 / 69 (4.3%) | 0 / 19 (0.0%) | 2 / 31 (6.5%) | 1 / 19 (5.3%) |
| **Scarcity** | 2 / 69 (2.9%) | 0 / 19 (0.0%) | 2 / 31 (6.5%) | 0 / 19 (0.0%) |
| **Other - Technical deception** | 2 / 69 (2.9%) | 0 / 19 (0.0%) | 1 / 31 (3.2%) | 1 / 19 (5.3%) |
| **Consistency** | 1 / 69 (1.4%) | 0 / 19 (0.0%) | 1 / 31 (3.2%) | 0 / 19 (0.0%) |
| **Other - Reason / Justification** | 1 / 69 (1.4%) | 0 / 19 (0.0%) | 0 / 31 (0.0%) | 1 / 19 (5.3%) |

1. **Pure BEC ($n = 19$) relies almost exclusively on hierarchical compliance (`Authority`: $94.7\%$) coupled with time pressure (`Urgency`: $63.2\%$):** Attackers impersonate executives or suppliers with billing authority and impose tight settlement or payroll deadlines to discourage out-of-band verification.
2. **Pure Spear Phishing ($n = 31$) cuts `Urgency` by more than half ($25.8\%$ vs. $63.2\%$ in Pure BEC) and shifts toward rapport and professional affinity (`Liking`: $19.4\%$, `Social Proof`: $9.7\%$, `Scarcity`: $6.5\%$, `Curiosity`: $6.5\%$):** When lures aim to induce link clicks, QR scans, or attachment execution (e.g., policy consultations, academic/diplomatic invitations, or collaborative feedback), overtly aggressive deadlines are often replaced by collegial rapport.
3. **Hybrid Campaigns ($n = 19$) exhibit lower `Authority` dependence ($73.7\%$) while maintaining elevated `Urgency` ($52.6\%$):** Because hybrid operations leverage compromised legitimate accounts (`ATO` or third-party vendor accounts) and hijacked threads, baseline sender trust is already technically established by the compromised channel.
4. **Co-occurring persuasion sets:** Across $N = 69$, the exact pair **`Authority + Urgency`** is the single most common psychological configuration (`24 / 69`, `34.8%`), followed by **`Authority` alone** (`14 / 69`, `20.3%`) and **`Authority + Liking`** (`7 / 69`, `10.1%`).

### 2.4 Answering RQ2: Tactic Co-occurrence & Combinations Within a Single Campaign

> **RQ2:** *Which tactics appear most frequently, and how do they combine within a single campaign?*

Analyzing within-campaign tactic sets ([`analysis/outputs/rq2_tactic_combinations.csv`](../analysis/outputs/rq2_tactic_combinations.csv)) confirms that organizational spear phishing is overwhelmingly **multi-tactical**: **$63 / 69$ ($91.3\%$) campaigns combine two or more tactics within the same incident**:

- **Distribution of tactics per campaign ($k$):** $k = 1$ tactic: `6 / 69` (`8.7%`); **$k = 2$ tactics: `28 / 69` (`40.6%`, modal class)**; **$k = 3$ tactics: `19 / 69` (`27.5%`)**; **$k = 4$ tactics: `11 / 69` (`15.9%`)**; $k = 5$ tactics: `4 / 69` (`5.8%`); $k = 6$ tactics: `1 / 69` (`1.4%`).
- **Tactic density scales with technical hybridization:**
  - **Pure BEC ($n = 19$):** Average of **2.11 tactics/campaign**, dominated by lightweight sender-identity deception (`Typosquatting / lookalike domain`: `13 / 19`, `68.4%`; `Display - name spoofing`: `11 / 19`, `57.9%`; `Malicious attachment` / fraudulent PDF invoices: `7 / 19`, `36.8%`).
  - **Pure Spear Phishing ($n = 31$):** Average of **2.77 tactics/campaign**, combining identity spoofing with payload/credential delivery (`Malicious link / redirect`: `17 / 31`, `54.8%`; `Display - name spoofing`: `16 / 31`, `51.6%`; `Fake login / credential-collection page`: `12 / 31`, `38.7%`; `Malicious attachment`: `9 / 31`, `29.0%`; `Other - Quishing (QR code phishing)`: `8 / 31`, `25.8%`).
  - **Hybrid Campaigns ($n = 19$):** Average of **3.32 tactics/campaign**, chaining account compromise with persistence and delivery (`Compromised legitimate account (ATO)`: `15 / 19`, `78.9%`; `Malicious attachment`: `10 / 19`, `52.6%`; `Malicious link / redirect`: `7 / 19`, `36.8%`; `Compromised third-party vendor account`: `5 / 19`, `26.3%`; `Fake reply-chain / thread hijacking`: `5 / 19`, `26.3%`; `Adversary-in-the-middle (AiTM)`: `4 / 19`, `21.1%`; `Mailbox rule manipulation`: `4 / 19`, `21.1%`).

| Combination Type | Co-Occurring Tactics Within a Single Campaign | Count ($n / 69$) | % | Operational Mechanism |
| --- | --- | ---: | ---: | --- |
| **Pair #1** | `Typosquatting / lookalike domain` + `Malicious attachment` | 12 / 69 | 17.4% | Lookalike vendor domain delivering a fraudulent PDF invoice or archive (`T1`). |
| **Pair #2** | `Display - name spoofing` + `Malicious link / redirect` | 11 / 69 | 15.9% | Spoofed sender display name paired with an external redirect link. |
| **Pair #3** | `Display - name spoofing` + `Malicious attachment` | 10 / 69 | 14.5% | Spoofed display name carrying an attached document or payload. |
| **Pair #4** | `Display - name spoofing` + `Fake login / credential-collection page` | 10 / 69 | 14.5% | Spoofed identity directing victims to a cloned credential harvesting portal. |
| **Pair #5** | `Compromised legitimate account (ATO)` + `Malicious attachment` | 8 / 69 | 11.6% | Compromised legitimate mailbox distributing fraudulent invoices or payloads. |
| **Pair #6** | `Display - name spoofing` + `Typosquatting / lookalike domain` | 8 / 69 | 11.6% | Dual `From:` header deception combining executive/vendor display name and lookalike domain. |
| **Pair #7** | `Fake reply-chain / thread hijacking` + `Typosquatting / lookalike domain` | 7 / 69 | 10.1% | Hijacked billing thread continued from a lookalike domain. |
| **Pair #8** | `Fake reply-chain / thread hijacking` + `Malicious attachment` | 7 / 69 | 10.1% | Attached invoice or payload injected into an ongoing conversation thread. |
| **Pair #9** | `Malicious link / redirect` + `Fake login / credential-collection page` | 7 / 69 | 10.1% | Email link redirecting into a spoofed authentication page. |
| **Triple #1** | `Display - name spoofing` + `Malicious link / redirect` + `Fake login / credential-collection page` | 6 / 69 | 8.7% | End-to-end spear phishing credential harvesting chain (`T6`). |
| **Triple #2** | `Typosquatting / lookalike domain` + `Fake reply-chain / thread hijacking` + `Malicious attachment` | 5 / 69 | 7.2% | Multi-layered B2B invoice redirection chain (`T1` / `T3`). |
| **Triple #3** | `Adversary-in-the-middle (AiTM)` + `Compromised legitimate account (ATO)` + `Mailbox rule manipulation` | 4 / 69 | 5.8% | Full hybrid cloud compromise chain with MFA bypass and inbox rule hiding (`T5`). |

---

## 3. Five-Variable Signature Computation & Canonical Grouping ($n \ge 3$)

Each campaign was encoded as a 5-component behavioral signature:

$$\text{Signature} = (\text{Initial Channel} \rightarrow \text{Next Channel(s)} \rightarrow \text{Impersonated Role} \rightarrow \text{Pretext} \rightarrow \text{Request})$$

Without label homologation, the 69 campaigns yield **69 unique raw signatures** (`analysis/outputs/signature_frequencies_raw.csv`) due to case-specific narrative phrasing in pretexts and requests. Applying explicit, auditable homologation rules (`log/decision_log.md`, Entry 3) reduces the corpus to **40 unique homologated signatures**.

Applying the pre-registered threshold of **$n \ge 3$ campaigns** consolidates **6 canonical templates (`T1`–`T6`)** accounting for **`30 / 69` campaigns (`43.5%`)**, while **`39 / 69` (`56.5%`)** fall outside canonical templates (`OUTLIER`):

| ID | Abstract Template Title | Count ($n/69$) | % | Homologated 5-Variable Signature | Backing IDs |
| --- | --- | ---: | ---: | --- | --- |
| **T1** | B2B Payment Redirection (Vendor Impersonation) | 12 / 69 | 17.4% | `Email -> None (single channel) -> External vendor / Business partner -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0004, CMP-0018, CMP-0019, CMP-0027, CMP-0029, CMP-0035, CMP-0053, CMP-0054, CMP-0058, CMP-0065, CMP-0068, CMP-0069 |
| **T2** | Executive Payroll / Direct Deposit Redirection | 5 / 69 | 7.2% | `Email -> None (single channel) -> Internal executive (C-suite / VP) -> Payroll / Direct deposit bank update -> Update payroll / direct deposit details` | CMP-0032, CMP-0034, CMP-0056, CMP-0057, CMP-0064 |
| **T3** | Dual-Persona Forwarded Invoice Fraud | 4 / 69 | 5.8% | `Email -> None (single channel) -> Internal executive + External vendor (dual) -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0017, CMP-0031, CMP-0036, CMP-0059 |
| **T4** | Authority Consultation / Event Quishing (QR) | 3 / 69 | 4.3% | `Email -> Mobile / QR code -> Web portal -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Scan QR code (credential / session capture)` | CMP-0022, CMP-0023, CMP-0040 |
| **T5** | Vendor Shared-Document -> Fake Login / AiTM | 3 / 69 | 4.3% | `Email -> Web / Cloud lure -> Fake login page -> External vendor / Business partner -> Shared business document / Proposal / RFQ -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0012, CMP-0016, CMP-0021 |
| **T6** | Authority Consultation -> Fake Login / AiTM | 3 / 69 | 4.3% | `Email -> Web / Cloud lure -> Fake login page -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0037, CMP-0038, CMP-0043 |

![Figure 3 — Canonical Templates T1–T6 Coverage vs. Outliers](../figures/fig3_canonical_templates_coverage.svg)

---

## 4. Non-Template Campaigns Analysis (Outliers, $n < 3$)

Holding firm on the pre-registered $n \ge 3$ threshold avoids overfitting sparse clusters and surfaces the long tail of tactical variation (`analysis/outputs/outliers_non_template_campaigns.csv`):

1. **5 near-miss recurrent pairs ($n = 2$ each — `10 / 69`, `14.5%`):**
   - *Public crisis/emergency lures delivering downloadable archives* (`CMP-0049`, `CMP-0051`).
   - *Vendor B2B payment BEC pivoting to a separate thread/domain* (`CMP-0020`, `CMP-0026`; operationally adjacent to **T1**, differentiated by `Different email thread/domain`).
   - *Single-channel policy/academic consultations using malicious documents/remote template injection* (`CMP-0009`, `CMP-0010`).
   - *Internal IT/security alerts pivoting to spoofed credential portals* (`CMP-0060`, `CMP-0062`).
   - *Commercial/booking alerts executing manual terminal commands via ClickFix* (`CMP-0003`, `CMP-0048`).
2. **29 unique single-campaign variants ($n = 1$ each — `29 / 69`, `42.0%`):**
   Capture niche or emerging vectors that did not repeat three times in this frozen snapshot: SEO poisoning leading to payroll SaaS compromise (`CMP-0001`), webform-initiated vendor Quishing (`CMP-0030`), messaging-app rapport followed by Device Code phishing (`CMP-0014`), malicious code repositories and trojanized IDE extensions targeting software developers (`CMP-0039`), compromised network-edge captive portal hijacking (`CMP-0052`), IT helpdesk Smishing (`CMP-0015`), executive gift-card fraud (`CMP-0013`), and sensitive accounting data exfiltration lures (`CMP-0055`, `CMP-0063`, `CMP-0067`).

---

## 5. Defensive Implications & Downstream Deliverables

The **6 abstract defensive template sheets** are indexed in [`templates/README.md`](../templates/README.md). Structurally, they expose a sharp bifurcation in required enterprise defenses:

- **Single-channel financial deception cluster (`T1`–`T3`, `21 / 69 = 30.4%`):** Operates solely within corporate email (`None (single channel)`) leveraging `Authority` + `Urgency` against Finance and HR/Payroll teams. Traditional URL sandboxing offers minimal coverage here; effective prevention depends on mandatory out-of-band verification, phishing-resistant self-service portals for payroll updates, and dual-control ERP approvals.
- **Cross-channel and session/credential capture cluster (`T4`–`T6`, `9 / 69 = 13.0%`):** Exploits mobile QR pivots, legitimate cloud previews, and `AiTM` reverse proxies. Highest-leverage controls are origin-bound `FIDO2/WebAuthn` MFA, SEG optical QR decoding, and automated detection of post-compromise mailbox rule tampering.
