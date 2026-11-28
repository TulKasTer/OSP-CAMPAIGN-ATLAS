# Canonical Template T2 — Internal Executive Payroll / Direct Deposit Redirection

## 1. Quantitative Metadata
- **Template ID:** `T2`
- **Frozen Dataset Prevalence:** **5 / 69 campaigns (7.2%)**
- **Backing Campaign IDs:** `CMP-0032`, `CMP-0034`, `CMP-0056`, `CMP-0057`, `CMP-0064`
- **Attack Classification Breakdown:**
  - `Pure BEC (Impersonation + Fraud)`: 5 / 5 (100% pure text-based social engineering without malware payloads or credential harvesting links).

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `None (single channel)` — executed entirely via conversational email exchange.
- **Impersonated Role:** `Internal executive (C-suite / VP)` (`[INTERNAL_EXECUTIVE]`).
- **Pretext:** `Payroll / Direct deposit bank update` (personal bank transition, compromise of a prior personal bank account, and time-sensitive need to route salary before the upcoming payroll cutoff).
- **Request:** `Update payroll / direct deposit details` (provide a direct deposit authorization form or manually update the executive's payroll account prior to the current pay cycle).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Display - name spoofing` (5 / 5 — observed in 100% of campaigns in this template)
  - `Other - Purely text-based social engineering (BEC)` lacking traditional file or URL IOCs (3 / 5; includes AI-assisted prose generation and two-step rapport escalation beginning with a benign pay-stub request)
- **Persuasion Principles:**
  - `Authority` (5 / 5) as the core compliance driver, reinforced by `Urgency` tied to `[PAYROLL_CYCLE]` deadlines (2 / 5) and `Liking` / polite conversational framing (1 / 5).
- **Typical Target Profile:** Human Resources (`HR`) specialists and Payroll administrators.

## 4. Abstract Structural Pattern (Defensive View)
1. The actor sends a concise, purely text-based message from external or webmail infrastructure while spoofing the display name of an `[INTERNAL_EXECUTIVE]`.
2. Initial messages frequently start with low-friction engagement (asking when direct deposit cutoff dates fall, requesting a blank form, or requesting historical pay records) before supplying the `[ALTERNATE_BANK_ACCOUNT]`.
3. Because the lure contains no malicious URLs or attachments, signature-based and sandbox perimeter controls routinely permit delivery.
4. Time pressure around `[PAYROLL_CYCLE]` cutoffs and organizational hierarchy discourage the recipient from challenging the request.

## 5. Recommended Defensive Controls & Detection
- **Mandatory Phishing-Resistant Self-Service:** Eliminate email-driven payroll changes; require employees and executives to update direct deposit details exclusively inside an HRIS/ERP portal protected by phishing-resistant MFA (`FIDO2/WebAuthn`).
- **VIP / Executive Display-Name Spoofing Detection:** Deploy inbound mail policies comparing display names of internal executives and key personnel against external sender domains, displaying prominent impersonation warnings.
- **Dual Out-of-Band Payroll Alerts:** Automatically notify the employee's verified corporate email and registered phone number whenever a direct deposit change is initiated or modified.
- **Role-Specific HR / Payroll Training:** Run targeted tabletop exercises conditioning HR/payroll teams to escalate linkless, attachment-free executive email requests.
