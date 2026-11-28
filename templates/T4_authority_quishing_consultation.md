# Canonical Template T4 — Authority Consultation / Event Quishing (QR-to-Portal Session/Credential Capture)

## 1. Quantitative Metadata
- **Template ID:** `T4`
- **Frozen Dataset Prevalence:** **3 / 69 campaigns (4.3%)**
- **Backing Campaign IDs:** `CMP-0022`, `CMP-0023`, `CMP-0040`
- **Attack Classification Breakdown:**
  - `Pure Spear Phishing (Targeted lure + Impersonation)`: 3 / 3 (highly tailored espionage/intelligence-oriented multi-channel social engineering).

## 2. Canonical 5-Variable Signature
- **Initial Channel:** `Email` (corporate email)
- **Next Channel(s):** `Mobile / QR code -> Web portal` (deliberate cross-device transition from enterprise email to an unmanaged mobile camera/browser or QR device-linking portal).
- **Impersonated Role:** `Government / Diplomatic / Policy-Academic authority` (`[DIPLOMATIC_OFFICIAL]`, `[GOVERNMENT_ADVISOR]`, or `[POLICY_RESEARCH_PEER]`).
- **Pretext:** `Policy / Academic / Event consultation` (request for domain expertise, collaborative policy questionnaire, or invitation to a restricted coordination group or shared workspace).
- **Request:** `Scan QR code (credential / session capture)` (scan an embedded or follow-up QR code using a mobile device to open the external questionnaire, shared drive, or messaging session).

## 3. Tactical & Persuasion Profile
- **Predominant Tactics:**
  - `Other - Quishing (QR code phishing)` — embedding QR codes to bypass URL rewriting/sandboxing in email gateways (3 / 3; includes multi-turn lures using an intentionally broken QR code to elicit a reply before sending a linked-device session-hijack QR code)
  - `Malicious link / redirect` (2 / 3) and `Display - name spoofing` (1 / 3)
- **Persuasion Principles:**
  - `Authority` (3 / 3 — institutional, diplomatic, or scholarly credibility tailored to the victim's specialization) and `Liking` (1 / 3 — personalized rapport-building dialogue).
- **Typical Target Profile:** Policy researchers, think-tank fellows/leaders, and diplomatic or defense analysts.

## 4. Abstract Structural Pattern (Defensive View)
1. The actor conducts open-source reconnaissance on the victim's research domain (`[STRATEGIC_POLICY_TOPIC]`) to craft a highly credible consultation inquiry.
2. Either in the initial lure or after establishing conversational trust, the actor avoids placing clickable malicious URLs directly in the email body by encoding the target destination inside a QR image.
3. Scanning the QR code on a personal mobile phone shifts user interaction outside corporate browser isolation, endpoint EDR, and network DNS/proxy inspection.
4. The resulting mobile web page harvests cloud account credentials or tricks the target into authorizing a linked web messaging session controlled by the attacker.

## 5. Recommended Defensive Controls & Detection
- **QR Inspection in Secure Email Gateways (SEG):** Automatically decode QR codes inside inbound images and PDFs, inspecting extracted URLs against threat intelligence and time-of-click sandboxes.
- **Origin-Bound Phishing-Resistant MFA & MDM Controls:** Enforce `FIDO2/WebAuthn` hardware keys and Conditional Access policies restricting enterprise sessions to managed, compliant mobile devices.
- **Linked-Device & Session Hygiene:** Monitor and alert users/administrators on newly linked web messaging devices and unexpected OAuth device-code/session grants.
- **Targeted Advisory Briefings:** Train high-risk policy, diplomatic, and executive staff to reject external workflows requiring mobile QR scans to view documents or join working groups.
