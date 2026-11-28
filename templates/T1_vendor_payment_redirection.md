# Canonical Template T1 — B2B Payment Redirection & Vendor Banking Change (Single-Channel BEC)

## 1. Quantitative Metadata
- **Template ID:** `T1`
- **Frozen Dataset Prevalence:** **12 / 69 campaigns (17.4%)**
- **Backing Campaign IDs:** `CMP-0004`, `CMP-0018`, `CMP-0019`, `CMP-0027`, `CMP-0029`, `CMP-0035`, `CMP-0053`, `CMP-0054`, `CMP-0058`, `CMP-0065`, `CMP-0068`, `CMP-0069`
- **Attack Classification Breakdown:**
  - `Pure BEC (Impersonation + Fraud)`: 9 / 12
  - `Hybrid Campaign` (combining compromised legitimate or third-party vendor accounts): 3 / 12

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `None (single channel)` — the entire interaction and document exchange occurs strictly within corporate email without external web login pivots.
- **Impersonated Role:** `External vendor / Business partner` (accounts receivable contact, account manager, or finance representative at an `[EXTERNAL_VENDOR]`).
- **Pretext:** `Invoice payment / Vendor banking change` (ongoing accounting audit, migration between banking institutions, account deposit restriction, or past-due B2B invoice cycle).
- **Request:** `Redirect / execute B2B payment or bank update` (update vendor banking master records for ACH/wire remittances or remit open invoice balances to an `[ALTERNATE_BANK_ACCOUNT]`).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Typosquatting / lookalike domain` (10 / 12)
  - `Malicious attachment` — falsified banking-change letters or modified vendor invoice PDFs containing attacker banking coordinates (8 / 12)
  - `Fake reply-chain / thread hijacking` (3 / 12) and `Compromised legitimate account (ATO)` (3 / 12)
  - `Display - name spoofing` (2 / 12) and `Purely text-based social engineering` (1 / 12)
- **Persuasion Principles:**
  - `Authority` (10 / 12) paired with `Urgency` (9 / 12), supplemented by `Social Proof` (2 / 12) and operational `Reason / Justification` (1 / 12).
- **Typical Target Profile:** Accounts Payable (`AP`) personnel, treasury analysts, and finance staff authorized to modify supplier remittance instructions.

## 4. Abstract Structural Pattern (Defensive View)
1. The threat actor maps an active commercial relationship (`[TARGET_ORGANIZATION]` <-> `[EXTERNAL_VENDOR]`) using lookalike infrastructure or a compromised supplier mailbox.
2. The actor introduces an administrative pretext anchored to legitimate billing cycles (`[BILLING_CYCLE]`), deliberately omitting external phishing URLs that trigger web sandboxing.
3. Supporting formal artifacts (altered invoice PDFs, vendor letterhead updates, or copied legitimate invoices) are attached or appended to stolen email threads to establish authenticity.
4. The recipient is asked to modify master payment records or process an upcoming wire/ACH disbursement to an `[ALTERNATE_BANK_ACCOUNT]`.

## 5. Recommended Defensive Controls & Detection
- **Out-of-Band Callback Verification:** Prohibit vendor banking master updates based solely on email or PDF attachments; require voice confirmation using a trusted directory number stored in the ERP prior to the request.
- **Domain Authentication & Lookalike Monitoring:** Enforce DMARC (`p=reject`), monitor newly registered lookalike domains resembling strategic suppliers, and trigger external/thread-mismatch warnings when `Reply-To` or `CC` domains diverge mid-thread.
- **Financial Anomaly Detection Rules:** Flag inbound emails combining payment/banking update terminology with newly observed sending domains or zero prior SMTP correspondence history.
- **Separation of Duties (Dual Control):** Enforce dual ERP authorization separating staff who modify supplier bank profiles from staff who release wire/ACH payment batches.
