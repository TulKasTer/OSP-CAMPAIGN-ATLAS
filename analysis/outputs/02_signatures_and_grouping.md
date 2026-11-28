# Week 11 — 5-Variable Signatures, Homologation, Canonical Templates & Outliers

- **Denominator:** `N = 69` in-scope campaigns
- **Pre-registered Threshold:** $n \ge 3$ campaigns (`log/decision_log.md`)
- **Canonical Templates Found (T1–T6):** 6 templates covering **30/69 (43.5%)** campaigns
- **Non-Template / Outlier Campaigns:** **39/69 (56.5%)** across 34 distinct signatures ($n = 2$ near-misses: 5; $n = 1$ singletons: 29)

## 1. Canonical Templates ($n \ge 3$)

| Template | Count | % of N=69 | Signature (`Initial -> Next -> Impersonated Role -> Pretext -> Request`) | Campaign IDs |
| --- | ---: | ---: | --- | --- |
| **T1** | 12 / 69 | 17.4% | `Email -> None (single channel) -> External vendor / Business partner -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0004, CMP-0018, CMP-0019, CMP-0027, CMP-0029, CMP-0035, CMP-0053, CMP-0054, CMP-0058, CMP-0065, CMP-0068, CMP-0069 |
| **T2** | 5 / 69 | 7.2% | `Email -> None (single channel) -> Internal executive (C-suite / VP) -> Payroll / Direct deposit bank update -> Update payroll / direct deposit details` | CMP-0032, CMP-0034, CMP-0056, CMP-0057, CMP-0064 |
| **T3** | 4 / 69 | 5.8% | `Email -> None (single channel) -> Internal executive + External vendor (dual) -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0017, CMP-0031, CMP-0036, CMP-0059 |
| **T4** | 3 / 69 | 4.3% | `Email -> Mobile / QR code -> Web portal -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Scan QR code (credential / session capture)` | CMP-0022, CMP-0023, CMP-0040 |
| **T5** | 3 / 69 | 4.3% | `Email -> Web / Cloud lure -> Fake login page -> External vendor / Business partner -> Shared business document / Proposal / RFQ -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0012, CMP-0016, CMP-0021 |
| **T6** | 3 / 69 | 4.3% | `Email -> Web / Cloud lure -> Fake login page -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0037, CMP-0038, CMP-0043 |

## 2. Campaigns Outside Canonical Templates (Outliers, $n < 3$)

| Signature Count | Homologated Signature | Campaign IDs | Classification Note |
| ---: | --- | --- | --- |
| 2 / 69 (2.9%) | `Email -> Attachment / Download -> Local payload -> Government / Diplomatic / Policy-Academic authority -> Public safety / Crisis emergency notice -> Open attachment / link delivering malware` | CMP-0049, CMP-0051 | NEAR_MISS_N2 |
| 2 / 69 (2.9%) | `Email -> Email (different thread/domain) -> External vendor / Business partner -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0020, CMP-0026 | NEAR_MISS_N2 |
| 2 / 69 (2.9%) | `Email -> None (single channel) -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Open attachment / link delivering malware` | CMP-0009, CMP-0010 | NEAR_MISS_N2 |
| 2 / 69 (2.9%) | `Email -> Web / Cloud lure -> Fake login page -> Internal IT / Automated system -> IT / Security / System notification -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0060, CMP-0062 | NEAR_MISS_N2 |
| 2 / 69 (2.9%) | `Email -> Web lure -> Local OS command (ClickFix) -> External brand / Service / Organization -> Commercial / Booking / Subscription alert -> Execute manual command (ClickFix malware)` | CMP-0003, CMP-0048 | NEAR_MISS_N2 |
| 1 / 69 (1.4%) | `Email -> Attachment / Download -> Local payload -> External brand / Service / Organization -> HR / Compensation / Employment notice -> Open attachment / link delivering malware` | CMP-0050 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Attachment / Download -> Local payload -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Open attachment / link delivering malware` | CMP-0044 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Attachment / Download -> Local payload -> Government / Diplomatic / Policy-Academic authority -> Shared business document / Proposal / RFQ -> Open attachment / link delivering malware` | CMP-0046 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Attachment / Download -> Local payload -> Internal HR / Payroll / Admin -> HR / Compensation / Employment notice -> Open attachment / link delivering malware` | CMP-0045 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Code repository / IDE -> External brand / Service / Organization -> Recruitment / Technical assessment -> Open attachment / link delivering malware` | CMP-0039 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> HR SaaS portal -> Internal HR / Payroll / Admin -> HR / Compensation / Employment notice -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0002 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Mobile / QR code -> Web portal -> External brand / Service / Organization -> Policy / Academic / Event consultation -> Scan QR code (credential / session capture)` | CMP-0042 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Mobile / QR code -> Web portal -> Government / Diplomatic / Policy-Academic authority -> Not specified -> Scan QR code (credential / session capture)` | CMP-0024 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Mobile / QR code -> Web portal -> Internal IT / Automated system -> IT / Security / System notification -> Scan QR code (credential / session capture)` | CMP-0061 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Mobile / QR code -> Web portal -> Not specified -> Policy / Academic / Event consultation -> Scan QR code (credential / session capture)` | CMP-0025 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> External brand / Service / Organization -> HR / Compensation / Employment notice -> Open attachment / link delivering malware` | CMP-0011 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> External brand / Service / Organization -> Health / Compliance notice -> Open attachment / link delivering malware` | CMP-0007 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> External brand / Service / Organization -> IT / Security / System notification -> Open attachment / link delivering malware` | CMP-0041 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Engage in conversation / elicit intelligence` | CMP-0008 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> Internal HR / Payroll / Admin -> HR / Compensation / Employment notice -> Open attachment / link delivering malware` | CMP-0006 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> Internal executive (C-suite / VP) -> Executive gift card request -> Purchase gift cards & send codes` | CMP-0013 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> Internal executive (C-suite / VP) -> Financial report / Accounting review -> Send sensitive financial / invoice data` | CMP-0067 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> None (single channel) -> Internal executive (C-suite / VP) -> Invoice payment / Vendor banking change -> Redirect / execute B2B payment or bank update` | CMP-0033 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web / Cloud lure -> Fake login page -> Internal HR / Payroll / Admin -> HR / Compensation / Employment notice -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0028 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web / Cloud lure -> Fake login page -> Internal HR / Payroll / Admin -> Health / Compliance notice -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0005 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web / Cloud lure -> Fake login page -> Internal IT / Automated system -> Incoming payment / Financial notice -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0066 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web / Cloud lure -> Fake login page -> Internal executive (C-suite / VP) -> Financial report / Accounting review -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0055 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web / Cloud lure -> Fake login page -> Internal finance / Accounting -> Financial report / Accounting review -> Open link / HTML & enter credentials (phishing/AiTM)` | CMP-0063 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Email -> Web lure -> Local OS command (ClickFix) -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Execute manual command (ClickFix malware)` | CMP-0047 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Messaging app -> Corporate email -> Government / Diplomatic / Policy-Academic authority -> Policy / Academic / Event consultation -> Enter device code (session hijacking)` | CMP-0014 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Network edge / Captive portal -> Attachment / Download -> Local payload -> External brand / Service / Organization -> IT / Security / System notification -> Open attachment / link delivering malware` | CMP-0052 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `SMS / Text -> None (single channel) -> Internal IT / Automated system -> IT / Security / System notification -> Open attachment / link delivering malware` | CMP-0015 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Search engine / Malvertising -> HR SaaS portal -> Internal employee -> Payroll / Direct deposit bank update -> Update payroll / direct deposit details` | CMP-0001 | SINGLETON_N1 |
| 1 / 69 (1.4%) | `Webform -> Mobile / QR code -> Web portal -> External vendor / Business partner -> Shared business document / Proposal / RFQ -> Scan QR code (credential / session capture)` | CMP-0030 | SINGLETON_N1 |