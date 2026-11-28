# Canonical Template T3 — Dual-Persona (Executive + Vendor) Forwarded Invoice Fraud

## 1. Quantitative Metadata
- **Template ID:** `T3`
- **Frozen Dataset Prevalence:** **4 / 69 campaigns (5.8%)**
- **Backing Campaign IDs:** `CMP-0017`, `CMP-0031`, `CMP-0036`, `CMP-0059`
- **Attack Classification Breakdown:**
  - `Pure BEC (Impersonation + Fraud)`: 2 / 4
  - `Hybrid Campaign` (incorporating compromised internal executive/employee accounts): 2 / 4

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `None (single channel)` — multi-persona deception and falsified billing attachment delivery remain self-contained inside email.
- **Impersonated Role:** `Internal executive + External vendor (dual)` (combined impersonation of an `[INTERNAL_EXECUTIVE]` forwarding or instructing payment on behalf of an `[EXTERNAL_VENDOR]`).
- **Pretext:** `Invoice payment / Vendor banking change` (final overdue notice, threat of imminent service suspension, or alleged transition of vendor billing strictly to electronic ACH/wire settlement).
- **Request:** `Redirect / execute B2B payment or bank update` (expedite payment of an attached overdue invoice or configure ACH transfer instructions toward an `[ALTERNATE_BANK_ACCOUNT]`).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Malicious attachment` — fabricated or modified invoice PDF embedded inside the forwarded message thread (3 / 4)
  - `Fake reply-chain / thread hijacking` — forged or replayed conversation history creating the illusion of prior management approval (3 / 4)
  - `Typosquatting / lookalike domain` for the vendor identity inside the quoted thread or sender address (3 / 4)
  - `Compromised legitimate account (ATO)` (2 / 4) and `Display - name spoofing` (2 / 4)
- **Persuasion Principles:**
  - `Authority` (4 / 4 — dual-layer authority combining internal executive directive with vendor billing formality) and `Urgency` (3 / 4 — same-day cutoff or service cutoff framing).
- **Typical Target Profile:** Accounts Payable (`AP`) staff and personnel authorized to initiate ACH or bank wires.

## 4. Abstract Structural Pattern (Defensive View)
1. The attacker fuses two complementary trust anchors: executive command inside `[TARGET_ORGANIZATION]` and commercial obligation toward `[EXTERNAL_VENDOR]`.
2. A synthetic forwarded email thread (`Forwarded conversation`) is constructed or sent from a hijacked internal mailbox so the analyst perceives that executive due diligence has already occurred.
3. An attached invoice document carries falsified remittance routing details alongside an urgent instruction for same-day settlement.

## 5. Recommended Defensive Controls & Detection
- **Prohibit Forwarded Threads as Payment Authorization:** Enforce finance policy stating that internally forwarded emails never satisfy invoice approval; require structured workflow sign-off within the procurement/ERP platform (`3-way PO match`).
- **Thread Integrity & Header Telemetry:** Inspect discrepancies between MIME thread headers (`In-Reply-To`, `References`) and embedded inline `From:` / `Sent:` reply blocks (`Fake Reply-Chain Detection`).
- **Executive Account Protection (ATO Prevention):** Harden executive mailboxes with FIDO2/WebAuthn MFA, impossible-travel alerting, and suspicious forwarding/inbox-rule telemetry so genuine internal accounts cannot be weaponized for forwarded lures.
- **Bank Coordinate Verification:** Cross-check banking coordinates on attached PDFs against pre-approved vendor master files before releasing disbursements.
