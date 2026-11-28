# Canonical Template T6 — Diplomatic / Policy Consultation Lure to Fake Login / AiTM Credential Harvest

## 1. Quantitative Metadata
- **Template ID:** `T6`
- **Frozen Dataset Prevalence:** **3 / 69 campaigns (4.3%)**
- **Backing Campaign IDs:** `CMP-0037`, `CMP-0038`, `CMP-0043`
- **Attack Classification Breakdown:**
  - `Pure Spear Phishing (Targeted lure + Impersonation)`: 3 / 3 (precision-targeted campaigns aimed at policy specialists, AI researchers, and senior research personnel).

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `Web / Cloud lure -> Fake login page` (transition from email via URL shortener or lookalike domain into a fake document-sharing portal or `AiTM` proxy).
- **Impersonated Role:** `Government / Diplomatic / Policy-Academic authority` (`[POLICY_EXPERT]`, `[SENIOR_INDUSTRY_ANALYST]`, or `[PROMINENT_SCIENTIST]`).
- **Pretext:** `Policy / Academic / Event consultation` (invitation to an advisory committee, request for peer commentary on strategic policy drafts, or sharing a sensitive briefing document).
- **Request:** `Open link / HTML & enter credentials (phishing/AiTM)` (click a shared document link and enter institutional login credentials into a `[SPOOFED_AUTH_PORTAL]`).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Display - name spoofing` (3 / 3)
  - `Malicious link / redirect` (3 / 3)
  - `Fake login / credential-collection page` (3 / 3)
  - `Adversary-in-the-middle (AiTM)` (2 / 3), `Typosquatting / lookalike domain` (1 / 3), and anti-bot cloaking / human-verification evasion gates blocking automated scanners (1 / 3)
- **Persuasion Principles:**
  - Institutional/peer `Authority` (3 / 3), complemented by `Liking` via benign conversational pre-engagement (1 / 3) and intellectual `Curiosity` around confidential topics (1 / 3).
- **Typical Target Profile:** AI policy analysts, think-tank experts, and senior scientific/medical researchers.

## 4. Abstract Structural Pattern (Defensive View)
1. The threat actor selects recognized authorities within the victim's peer community (`[TARGET_DOMAIN_COMMUNITY]`) to lower skepticism.
2. In benign-first variants, an initial linkless conversational email verifies target engagement before delivering a shortened URL or lookalike-hosted portal in subsequent turns.
3. Landing infrastructure frequently deploys anti-bot cloaking challenges to evade automated security crawlers before displaying a spoofed cloud-drive authentication prompt.
4. Credentials and live MFA session tokens are intercepted via `AiTM` proxies or fake sign-in forms.

## 5. Recommended Defensive Controls & Detection
- **Phishing-Resistant MFA (`FIDO2 / WebAuthn`):** Neutralize credential replay and `AiTM` reverse proxies by enforcing cryptographic origin-bound authentication.
- **Remote Browser Isolation (RBI):** Route shortened links and uncategorized/newly registered domains opened by strategic research personnel through read-only isolated browser containers.
- **Conversational / Benign-First Awareness:** Train high-value analytical staff to verify unexpected expert-committee or peer-review invitations through known institutional directories before authenticating on shared links.
- **Adaptive Identity Risk Policies:** Block sign-ins originating from known proxy/VPN infrastructure or mismatched TLS/user-agent fingerprints characteristic of `AiTM` toolkits.
