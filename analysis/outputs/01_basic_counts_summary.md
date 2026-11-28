# Week 11 — Basic Univariate & Multi-Value Counts (OSP Campaign Atlas)

- **Frozen Dataset:** `data/dataset_v1_FROZEN.csv` (read-only)
- **SHA-256:** `07d49ea72da442e971ff266deac3f612c4a985dd307db0e1e05c99acf774e249`
- **Denominator:** `N = 69` in-scope campaigns (Exclusion Log records strictly excluded)

## 1. Univariate Distributions (N = 69)

### `attack_classification_family` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Pure Spear Phishing (Targeted lure + Impersonation) | 31 / 69 | 44.9% |
| Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM) | 19 / 69 | 27.5% |
| Pure BEC (Impersonation + Fraud) | 19 / 69 | 27.5% |

### `attack_classification_detailed` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Pure Spear Phishing (Targeted lure + Impersonation) | 31 / 69 | 44.9% |
| Pure BEC (Impersonation + Fraud) | 19 / 69 | 27.5% |
| Hybrid Campaign - Targeting and impersonation necessary (Compromised legitimate account (ATO)) | 8 / 69 | 11.6% |
| Hybrid Campaign - Targeting and impersonation necessary (Compromised legitimate account) | 3 / 69 | 4.3% |
| Hybrid Campaign - Targeting and impersonation necessary (Compromised third-party vendor account) | 3 / 69 | 4.3% |
| Hybrid Campaign - Targeting and impersonation necessary (AiTM, Compromised third-party vendor) | 2 / 69 | 2.9% |
| Hybrid Campaign - Targeting and impersonation necessary (Adversary-in-the-Middle (AiTM) proxies) | 1 / 69 | 1.4% |
| Hybrid Campaign - Targeting and impersonation necessary (AiTM) | 1 / 69 | 1.4% |
| Hybrid Campaign - Targeting and impersonation necessary (SEO poisoning / malvertising, AiTM) | 1 / 69 | 1.4% |

### `channel_transition` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Multiple transitions | 34 / 69 | 49.3% |
| None (single channel throughout) | 32 / 69 | 46.4% |
| Different email thread/domain | 2 / 69 | 2.9% |
| Other (specify) - Messaging app > Corporate email | 1 / 69 | 1.4% |

### `case_source_type` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Standalone campaign report | 35 / 69 | 50.7% |
| Illustrative case within aggregate report | 34 / 69 | 49.3% |

### `campaign_specificity` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Single campaign | 69 / 69 | 100.0% |

### `publisher` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Abnormal | 33 / 69 | 47.8% |
| Proofpoint | 16 / 69 | 23.2% |
| Microsoft Threat Intelligence | 12 / 69 | 17.4% |
| FBI IC3 | 4 / 69 | 5.8% |
| Mandiant | 4 / 69 | 5.8% |

### `publisher_type` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Vendor | 65 / 69 | 94.2% |
| Government | 4 / 69 | 5.8% |

### `outcome` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Not specified in the report | 61 / 69 | 88.4% |
| Successful (funds/data/credentials/access obtained) | 5 / 69 | 7.2% |
| Thwarted / Prevented | 3 / 69 | 4.3% |

### `timing_grouped` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Not specified in the report | 42 / 69 | 60.9% |
| Invoice payment cycle | 11 / 69 | 15.9% |
| Other specific operational/event window | 9 / 69 | 13.0% |
| Payroll cycle | 7 / 69 | 10.1% |

### `timing_detailed` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Not specified in the report | 42 / 69 | 60.9% |
| Invoice payment cycle | 11 / 69 | 15.9% |
| Payroll cycle | 7 / 69 | 10.1% |
| Other (specify) - Approaching bank account closure date ('permanently closed as of 06/27/22') | 1 / 69 | 1.4% |
| Other (specify) - Early March 2022 (during the initial phase of the Russian invasion) | 1 / 69 | 1.4% |
| Other (specify) - End-of-quarter (Q4) | 1 / 69 | 1.4% |
| Other (specify) - European Defense and Security Summit timeframe | 1 / 69 | 1.4% |
| Other (specify) - Immediate aftermath of the Russian invasion of Ukraine (late February 2022) | 1 / 69 | 1.4% |
| Other (specify) - Leading up to the busiest travel days (December) | 1 / 69 | 1.4% |
| Other (specify) - Monthly/Periodic financial reporting cycle (September/October following the end of August) | 1 / 69 | 1.4% |
| Other (specify) - Ongoing COVID audit | 1 / 69 | 1.4% |
| Other (specify) - Tax / fiscal year-end | 1 / 69 | 1.4% |

### `coder` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| Human coded | 69 / 69 | 100.0% |

### `publication_year` (N = 69)

| Category | Count ($n$) | Percentage ($n/N$) |
| --- | ---: | ---: |
| 2022 | 16 / 69 | 23.2% |
| 2026 | 14 / 69 | 20.3% |
| 2024 | 13 / 69 | 18.8% |
| 2023 | 11 / 69 | 15.9% |
| 2025 | 10 / 69 | 14.5% |
| 2021 | 5 / 69 | 7.2% |

## 2. Multi-Value Variables via `explode()` (Percentages Can Exceed 100%)

> **Methodological Note:** Because a single campaign often combines multiple MITRE/coding tactics or multiple Cialdini persuasion principles, each cell was split with `explode()` (`explode_multivalue`). Percentages report the proportion of the `N = 69` campaigns exhibiting each technique; therefore, column totals exceed 100%.

### `tactics_grouped` — 189 total tags across N = 69 campaigns (avg 2.74 per campaign, percentage sum = 273.9%)

| Category | Campaigns ($n$) | % of N = 69 |
| --- | ---: | ---: |
| Display - name spoofing | 30 / 69 | 43.5% |
| Malicious attachment | 26 / 69 | 37.7% |
| Malicious link / redirect | 24 / 69 | 34.8% |
| Typosquatting / lookalike domain | 21 / 69 | 30.4% |
| Compromised legitimate account (ATO) | 16 / 69 | 23.2% |
| Fake login / credential-collection page | 14 / 69 | 20.3% |
| Fake reply-chain / thread hijacking | 9 / 69 | 13.0% |
| Other - Specialized evasion / delivery technique | 9 / 69 | 13.0% |
| Other - Quishing (QR code phishing) | 8 / 69 | 11.6% |
| Adversary-in-the-middle (AiTM) | 7 / 69 | 10.1% |
| Compromised third-party vendor account | 5 / 69 | 7.2% |
| Other - Purely text-based social engineering (BEC) | 5 / 69 | 7.2% |
| Mailbox rule manipulation | 4 / 69 | 5.8% |
| Other - ClickFix / Fake CAPTCHA command execution | 3 / 69 | 4.3% |
| Other - Multi-persona impersonation (MPI) | 3 / 69 | 4.3% |
| Other - Abuse of legitimate cloud services | 2 / 69 | 2.9% |
| Other - Remote Template Injection | 2 / 69 | 2.9% |
| Domain spoofing | 1 / 69 | 1.4% |

### `tactics_detailed` — 191 total tags across N = 69 campaigns (avg 2.77 per campaign, percentage sum = 276.8%)

| Category | Campaigns ($n$) | % of N = 69 |
| --- | ---: | ---: |
| Display - name spoofing | 30 / 69 | 43.5% |
| Malicious attachment | 26 / 69 | 37.7% |
| Malicious link / redirect | 24 / 69 | 34.8% |
| Typosquatting / lookalike domain | 21 / 69 | 30.4% |
| Compromised legitimate account (ATO) | 16 / 69 | 23.2% |
| Fake login / credential-collection page | 14 / 69 | 20.3% |
| Fake reply-chain / thread hijacking | 9 / 69 | 13.0% |
| Adversary-in-the-middle (AiTM) | 7 / 69 | 10.1% |
| Compromised third-party vendor account | 5 / 69 | 7.2% |
| Mailbox rule manipulation | 4 / 69 | 5.8% |
| Other (specify) - QR code (Quishing) | 4 / 69 | 5.8% |
| Other (specify) - Quishing (QR Code Phishing) | 4 / 69 | 5.8% |
| Other (specify) - Multi-persona impersonation (MPI) | 3 / 69 | 4.3% |
| Other (specify) - Remote Template Injection | 2 / 69 | 2.9% |
| Domain spoofing | 1 / 69 | 1.4% |
| Other (specify) - Abuse of legitimate cloud services (Google Docs and Google Apps Script) | 1 / 69 | 1.4% |
| Other (specify) - Abuse of legitimate cloud services (Salesforce free trial) | 1 / 69 | 1.4% |
| Other (specify) - Benign conversational lure to establish trust before payload delivery | 1 / 69 | 1.4% |
| Other (specify) - Captive portal hijack via compromised edge devices (AitM) | 1 / 69 | 1.4% |
| Other (specify) - ClickFix (Fake CAPTCHA / manual command execution via clipboard) | 1 / 69 | 1.4% |
| Other (specify) - ClickFix (Fake error / manual command execution) | 1 / 69 | 1.4% |
| Other (specify) - ClickFix / Fake CAPTCHA (Social engineering payload execution) | 1 / 69 | 1.4% |
| Other (specify) - Conversation starter / Intentional broken QR code to solicit reply | 1 / 69 | 1.4% |
| Other (specify) - Device code phishing / Token theft | 1 / 69 | 1.4% |
| Other (specify) - Evasion / cloaking (Cloudflare Turnstile check) | 1 / 69 | 1.4% |
| Other (specify) - Execution via NTFS Alternate Data Streams (ADS) | 1 / 69 | 1.4% |
| Other (specify) - Homographic evasion (Cyrillic and Armenian character substitution) | 1 / 69 | 1.4% |
| Other (specify) - Malicious code repository (GitHub) and trojanized IDE extension (VSIX) | 1 / 69 | 1.4% |
| Other (specify) - Purely text-based social engineering | 1 / 69 | 1.4% |
| Other (specify) - Purely text-based social engineering / Data theft lure | 1 / 69 | 1.4% |
| Other (specify) - Purely text-based social engineering / Two-step BEC | 1 / 69 | 1.4% |
| Other (specify) - Purely text-based social engineering using AI-generated content | 1 / 69 | 1.4% |
| Other (specify) - Purely text-based social engineering without traditional IOCs | 1 / 69 | 1.4% |
| Other (specify) - SEO poisoning / malvertising | 1 / 69 | 1.4% |
| Other (specify) - Smishing (SMS Phishing) | 1 / 69 | 1.4% |
| Other (specify) - WhatsApp Web session hijacking (Linked device QR code) | 1 / 69 | 1.4% |

### `persuasion_principles_grouped` — 114 total tags across N = 69 campaigns (avg 1.65 per campaign, percentage sum = 165.2%)

| Category | Campaigns ($n$) | % of N = 69 |
| --- | ---: | ---: |
| Authority | 58 / 69 | 84.1% |
| Urgency | 30 / 69 | 43.5% |
| Liking | 8 / 69 | 11.6% |
| Social Proof | 5 / 69 | 7.2% |
| Not specified in the report | 4 / 69 | 5.8% |
| Other - Curiosity / Financial incentive | 3 / 69 | 4.3% |
| Other - Technical deception | 2 / 69 | 2.9% |
| Scarcity | 2 / 69 | 2.9% |
| Consistency | 1 / 69 | 1.4% |
| Other - Reason / Justification | 1 / 69 | 1.4% |

### `persuasion_principles_detailed` — 114 total tags across N = 69 campaigns (avg 1.65 per campaign, percentage sum = 165.2%)

| Category | Campaigns ($n$) | % of N = 69 |
| --- | ---: | ---: |
| Authority | 58 / 69 | 84.1% |
| Urgency | 30 / 69 | 43.5% |
| Liking | 8 / 69 | 11.6% |
| Social Proof | 5 / 69 | 7.2% |
| Not specified in the report | 4 / 69 | 5.8% |
| Other (specify) - Curiosity | 2 / 69 | 2.9% |
| Scarcity | 2 / 69 | 2.9% |
| Consistency | 1 / 69 | 1.4% |
| Other (specify) - Greed/Curiosity (Incoming payment notification) | 1 / 69 | 1.4% |
| Other (specify) - Reason / Justification (COVID audit) | 1 / 69 | 1.4% |
| Other (specify) - Technical deception (Fake human-verification process) | 1 / 69 | 1.4% |
| Other (specify) - Technical deception / System prompt | 1 / 69 | 1.4% |

## 3. Answering RQ1: Persuasion Principles by Attack Classification & Co-occurrence

> **RQ1:** *Which persuasion principles predominate in OSP campaigns, and how do they vary by classification (Pure BEC, Pure Spear Phishing, Hybrid)?*

| Persuasion Principle (`grouped`) | Global ($N = 69$) | Pure BEC ($n = 19$) | Pure Spear Phishing ($n = 31$) | Hybrid Campaign ($n = 19$) |
| --- | ---: | ---: | ---: | ---: |
| Authority | 58/69 (84.1%) | 18/19 (94.7%) | 26/31 (83.9%) | 14/19 (73.7%) |
| Urgency | 30/69 (43.5%) | 12/19 (63.2%) | 8/31 (25.8%) | 10/19 (52.6%) |
| Liking | 8/69 (11.6%) | 1/19 (5.3%) | 6/31 (19.4%) | 1/19 (5.3%) |
| Social Proof | 5/69 (7.2%) | 2/19 (10.5%) | 3/31 (9.7%) | 0/19 (0.0%) |
| Not specified in the report | 4/69 (5.8%) | 0/19 (0.0%) | 2/31 (6.5%) | 2/19 (10.5%) |
| Other - Curiosity / Financial incentive | 3/69 (4.3%) | 0/19 (0.0%) | 2/31 (6.5%) | 1/19 (5.3%) |
| Other - Technical deception | 2/69 (2.9%) | 0/19 (0.0%) | 1/31 (3.2%) | 1/19 (5.3%) |
| Scarcity | 2/69 (2.9%) | 0/19 (0.0%) | 2/31 (6.5%) | 0/19 (0.0%) |
| Consistency | 1/69 (1.4%) | 0/19 (0.0%) | 1/31 (3.2%) | 0/19 (0.0%) |
| Other - Reason / Justification | 1/69 (1.4%) | 0/19 (0.0%) | 0/31 (0.0%) | 1/19 (5.3%) |

### Top Co-Occurring Persuasion Principle Sets Within a Single Campaign ($N = 69$)

| Persuasion Principle Set | Campaigns ($n / 69$) | Percentage |
| --- | ---: | ---: |
| `Authority + Urgency` | 24 / 69 | 34.8% |
| `Authority` | 14 / 69 | 20.3% |
| `Authority + Liking` | 7 / 69 | 10.1% |
| `Authority + Social Proof` | 5 / 69 | 7.2% |
| `Urgency` | 5 / 69 | 7.2% |
| `Not specified in the report` | 4 / 69 | 5.8% |
| `Authority + Other - Curiosity / Financial incentive` | 3 / 69 | 4.3% |
| `Authority + Other - Technical deception` | 2 / 69 | 2.9% |

## 4. Answering RQ2: Tactic Co-occurrence & Combinations Within a Single Campaign

> **RQ2:** *Which tactics appear most frequently, and how do they combine within a single campaign?*

- **Multi-tactic prevalence:** **63 / 69 (91.3%)** campaigns combine **2 or more tactics** simultaneously.

### 4.1 Number of Tactics Combined per Campaign ($N = 69$)

| Tactics per Campaign ($k$) | Campaigns ($n / 69$) | Percentage |
| ---: | ---: | ---: |
| 1 | 6 / 69 | 8.7% |
| 2 | 28 / 69 | 40.6% |
| 3 | 19 / 69 | 27.5% |
| 4 | 11 / 69 | 15.9% |
| 5 | 4 / 69 | 5.8% |
| 6 | 1 / 69 | 1.4% |

### 4.2 Tactic Density by Attack Classification Family

| Attack Classification Family | Campaigns ($n$) | Total Tactic Mentions | Avg Tactics / Campaign | Top 3 Dominant Tactics Within Family |
| --- | ---: | ---: | ---: | --- |
| Pure BEC (Impersonation + Fraud) | 19 | 40 | **2.11** | `Typosquatting / lookalike domain` (13/19, 68.4%), `Display - name spoofing` (11/19, 57.9%), `Malicious attachment` (7/19, 36.8%) |
| Pure Spear Phishing (Targeted lure + Impersonation) | 31 | 86 | **2.77** | `Malicious link / redirect` (17/31, 54.8%), `Display - name spoofing` (16/31, 51.6%), `Fake login / credential-collection page` (12/31, 38.7%) |
| Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM) | 19 | 63 | **3.32** | `Compromised legitimate account (ATO)` (15/19, 78.9%), `Malicious attachment` (10/19, 52.6%), `Malicious link / redirect` (7/19, 36.8%) |

### 4.3 Top Pairwise Tactic Combinations Within a Single Campaign ($N = 69$)

| Rank | Co-Occurring Tactic Pair $(t_i + t_j)$ | Campaigns ($n / 69$) | Percentage |
| ---: | --- | ---: | ---: |
| 1 | `Malicious attachment + Typosquatting / lookalike domain` | 12 / 69 | 17.4% |
| 2 | `Display - name spoofing + Malicious link / redirect` | 11 / 69 | 15.9% |
| 3 | `Display - name spoofing + Fake login / credential-collection page` | 10 / 69 | 14.5% |
| 4 | `Display - name spoofing + Malicious attachment` | 10 / 69 | 14.5% |
| 5 | `Compromised legitimate account (ATO) + Malicious attachment` | 8 / 69 | 11.6% |
| 6 | `Display - name spoofing + Typosquatting / lookalike domain` | 8 / 69 | 11.6% |
| 7 | `Fake login / credential-collection page + Malicious link / redirect` | 7 / 69 | 10.1% |
| 8 | `Fake reply-chain / thread hijacking + Malicious attachment` | 7 / 69 | 10.1% |
| 9 | `Fake reply-chain / thread hijacking + Typosquatting / lookalike domain` | 7 / 69 | 10.1% |
| 10 | `Compromised legitimate account (ATO) + Malicious link / redirect` | 5 / 69 | 7.2% |
| 11 | `Malicious link / redirect + Other - Specialized evasion / delivery technique` | 5 / 69 | 7.2% |
| 12 | `Adversary-in-the-middle (AiTM) + Compromised legitimate account (ATO)` | 4 / 69 | 5.8% |

### 4.4 Top Three-Tactic Combinations (Triples) Within a Single Campaign ($N = 69$)

| Rank | Co-Occurring Tactic Triple $(t_i + t_j + t_k)$ | Campaigns ($n / 69$) | Percentage |
| ---: | --- | ---: | ---: |
| 1 | `Display - name spoofing + Fake login / credential-collection page + Malicious link / redirect` | 6 / 69 | 8.7% |
| 2 | `Fake reply-chain / thread hijacking + Malicious attachment + Typosquatting / lookalike domain` | 5 / 69 | 7.2% |
| 3 | `Adversary-in-the-middle (AiTM) + Compromised legitimate account (ATO) + Mailbox rule manipulation` | 4 / 69 | 5.8% |
| 4 | `Display - name spoofing + Fake login / credential-collection page + Malicious attachment` | 4 / 69 | 5.8% |
| 5 | `Display - name spoofing + Malicious attachment + Typosquatting / lookalike domain` | 4 / 69 | 5.8% |
| 6 | `Adversary-in-the-middle (AiTM) + Display - name spoofing + Fake login / credential-collection page` | 3 / 69 | 4.3% |
| 7 | `Compromised legitimate account (ATO) + Fake reply-chain / thread hijacking + Malicious attachment` | 3 / 69 | 4.3% |
| 8 | `Display - name spoofing + Malicious link / redirect + Other - Specialized evasion / delivery technique` | 3 / 69 | 4.3% |
