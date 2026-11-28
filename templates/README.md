# Defensive Canonical Templates — Week 11 (OSP Campaign Atlas)

This directory documents the **6 repeatable canonical templates (`T1`–`T6`)** identified across the frozen dataset `data/dataset_v1_FROZEN.csv` (`N = 69` in-scope campaigns under Schema V2.1 - OSP) using the pre-registered threshold of **$n \ge 3$ campaigns** (`log/decision_log.md`).

## Defensive Authoring Principles
1. **Strict Abstraction:** No template sheet includes real individual names, target/vendor company names, real domains, exact financial amounts, or operational indicators.
2. **No Copy-Paste Lure Content:** No literal email subject lines, message drafts, or actionable social-engineering scripts are provided; each sheet captures **abstract structural sequences, behavioral mechanisms, and verifiable defensive controls**.
3. **Quantitative Traceability:** Every sheet documents its exact prevalence over the frozen denominator ($n / 69$), the homologated 5-variable signature (`Initial Channel -> Next Channel(s) -> Impersonated Role -> Pretext -> Request`), backing dataset IDs (`CMP-XXXX`), and prioritized detection/mitigation controls.

## Index of Canonical Templates ($30 / 69$ campaigns, $43.5\%$)

| ID | Abstract Template Title | Count ($n / N$) | % | Dominant Attack Classification | File |
| --- | --- | ---: | ---: | --- | --- |
| **T1** | B2B Payment Redirection & Vendor Banking Change (Single-Channel BEC) | 12 / 69 | 17.4% | Pure BEC (9) / Hybrid ATO (3) | [T1](T1_vendor_payment_redirection.md) |
| **T2** | Internal Executive Payroll / Direct Deposit Redirection | 5 / 69 | 7.2% | Pure BEC (5) | [T2](T2_executive_payroll_redirection.md) |
| **T3** | Dual-Persona (Executive + Vendor) Forwarded Invoice Fraud | 4 / 69 | 5.8% | Pure BEC (2) / Hybrid ATO (2) | [T3](T3_dual_impersonation_invoice_fraud.md) |
| **T4** | Authority Consultation / Event Quishing (QR-to-Portal Session/Credential Capture) | 3 / 69 | 4.3% | Pure Spear Phishing (3) | [T4](T4_authority_quishing_consultation.md) |
| **T5** | Vendor Shared-Document Lure to Fake Login / AiTM Credential Harvest | 3 / 69 | 4.3% | Hybrid Compromise + AiTM (3) | [T5](T5_vendor_shared_document_credential_harvest.md) |
| **T6** | Diplomatic / Policy Consultation Lure to Fake Login / AiTM Credential Harvest | 3 / 69 | 4.3% | Pure Spear Phishing (3) | [T6](T6_authority_consultation_credential_harvest.md) |
