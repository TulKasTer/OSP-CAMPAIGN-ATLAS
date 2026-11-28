# Canonical Template T5 — Vendor Shared-Document Lure to Fake Login / AiTM Credential Harvest

## 1. Quantitative Metadata
- **Template ID:** `T5`
- **Frozen Dataset Prevalence:** **3 / 69 campaigns (4.3%)**
- **Backing Campaign IDs:** `CMP-0012`, `CMP-0016`, `CMP-0021`
- **Attack Classification Breakdown:**
  - `Hybrid Campaign (Targeting + Impersonation + Technical Compromise/AiTM)`: 3 / 3 (combines third-party vendor account compromise with real-time credential/token interception).

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `Web / Cloud lure -> Fake login page` (transition through legitimate SaaS/cloud hosting intermediaries or HTML lures to a credential/MFA capture portal).
- **Impersonated Role:** `External vendor / Business partner` (compromised mailbox or active commercial relationship from an `[EXTERNAL_VENDOR]`).
- **Pretext:** `Shared business document / Proposal / RFQ` (business proposal, NDA, incoming fax document, or shared project files requiring recipient sign-in).
- **Request:** `Open link / HTML & enter credentials (phishing/AiTM)` (follow the shared-document link or open a cloud intermediary preview and authenticate at a `[SPOOFED_AUTH_PORTAL]`).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Malicious link / redirect` (3 / 3)
  - `Compromised third-party vendor account` (3 / 3 — exploiting trusted external mailboxes with valid SPF/DKIM/DMARC authentication)
  - `Adversary-in-the-middle (AiTM)` (2 / 3), `Compromised legitimate account (ATO)` (2 / 3), and `Mailbox rule manipulation` (2 / 3 — suppressing replies/notifications post-compromise)
  - `Other - Abuse of legitimate cloud services` as intermediate document-preview hosts evading domain age filters (1 / 3)
- **Persuasion Principles:**
  - Explicit commercial `Authority` (1 / 3), while 2 / 3 rely primarily on frictionless routine business document workflows without overt urgency cues (`Not specified in the report`).
- **Typical Target Profile:** Employees in energy, banking, financial services, and contracting sectors handling frequent third-party documentation.

## 4. Abstract Structural Pattern (Defensive View)
1. The attacker compromises an authentic `[EXTERNAL_VENDOR]` mailbox so lures originate from trusted senders and pass standard email authentication checks.
2. The email points to a legitimate cloud design, CRM, or file-preview URL (or triggers an HTML credential-harvest file download) mimicking enterprise document sharing.
3. Subsequent redirection lands on a reverse-proxy `AiTM` portal or spoofed identity provider login form that captures credentials, MFA challenges, and session cookies.
4. Once compromised, hidden inbox rules are deployed on the victim mailbox to conceal unauthorized activity and enable lateral B2B BEC/phishing propagation.

## 5. Recommended Defensive Controls & Detection
- **Session-Bound Authentication (`FIDO2 / WebAuthn` + Compliant Device):** Prevent `AiTM` proxy token replay via hardware-bound origin verification and token-binding Conditional Access rules.
- **Automated Inbox Rule & ATO Telemetry:** Trigger immediate SOC alerts when users create hidden mail-routing/deletion rules (e.g., moving messages to RSS Feeds or Deleted Items) or authenticate from anomalous proxy/VPS ASNs.
- **Cloud-Hosted Link & HTML Smuggling Inspection:** Perform deep time-of-click URL traversal across reputable SaaS platforms and block unsolicited HTML credential-harvest downloads in email attachments or auto-downloads.
- **Third-Party Sender Behavioral Monitoring:** Baseline communications with trusted vendors to surface unexpected cloud-service links or atypical document-sharing patterns.
