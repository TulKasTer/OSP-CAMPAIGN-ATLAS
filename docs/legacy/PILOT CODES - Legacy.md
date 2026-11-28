# Pilot Codes (Legacy)
**Version:** 1.0-Legacy \
**Date:** 2026-09-05 \ 

## Campaign Table Prompt V1

```
START OF PROMPT FOR GEMINI - CAMPAIGNS TABLE 
Role and Objective: Act as an expert cyber threat intelligence and qualitative coding analyst. Your objective is to read the public cybersecurity report provided at the end of this prompt and systematically extract the details of a Business Email Compromise (BEC) campaign based strictly on a predefined coding scheme.
Critical Extraction Rules (Zero-Inference):
Do not invent or assume information. If the value for a channel, role, pretext, or timing does not appear explicitly in the text, you must code it as "Not specified in report".
Absolute precision: The codings must preserve the exact level of detail found in the text. If the text mentions "an executive" without specifying the title, code it as "Executive (unspecified)". Do not assume it is the CEO or CFO.
Multiple values: If a campaign uses multiple channels, techniques, or involves multiple roles, record all applicable values. Do not choose just one.
Handling conflicts: If the report presents contradictory data regarding the same incident, document the contradiction in the "Note on Ambiguity" variable. Do not attempt to deduce the correct value.
Order of evaluation: You must evaluate the "Hybrid Classification" variable first. If the fraud could be carried out without relying on identity impersonation via messaging, classify it and stop the extraction of the remaining variables.
Required Output Structure (Generate a JSON block with the following fields):
"Campaign_name": Name of the campaign (Open response).
"Advisor": Institution publishing the report (e.g., Microsoft, FBI IC3, Proofpoint, Abnormal, Mandiant, Cofense).
"Case_Source_Type": "Standalone campaign report" or "Illustrative case within aggregate report".
"Target": Target demographic, industry, or region (Open response).
"Hybrid_Classification": "BEC Pure" or "Hybrid - Impersonation necessary". (Note: If it is hybrid but impersonation was not necessary, mark "Out of Scope" and stop coding).
"Channel_Transition": Communication medium or vector. e.g., "Email > Phone call", "Email > Messaging app", "None", "Not specified in report". Record all channels if there is a transition.
"Tactics": Specific techniques. Options: Typosquatting / lookalike domain, Homoglyph domain spoofing, Fake reply-chain / thread hijacking, Compromised legitimate account (ATO), Mailbox rule manipulation, Adversary-in-the-middle (AiTM), Spoofed sender display name, Compromised third-party vendor account, or "Other (specify)".
"Roles": (Sub-fields):
"Attacker": Identity of the attacker.
"Impersonated_Role": Impersonated entity.
"Victim": Targeted employee/entity.
"Request": The final action requested of the victim (Open response).
"Pretext": The fabricated story or social engineering lure (Open response).
"Persuasion": Psychological principle. Options: Authority, Urgency, Conformity, Reciprocity, Commitment, Liking, Scarcity.
"Timing": Moment of the attack. e.g., "Real estate closing", "Invoice payment cycle", "Holiday", "Payroll cycle", "Not specified in report".
"Impact": Final consequence or damage (Open response).
"Note_on_Ambiguity": Document any situation where there is insufficient or contradictory information preventing a clear classification.
Report to analyze: [Paste the full text of the threat report here]
END OF PROMPT - CAMPAIGNS TABLE
```

### Campaign Extractions

1. Business email compromise campaign targets wide range of orgs with gift card scam \[cite: 1\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Microsoft Threat Intelligence",
  "Case_Source_Type": "Standalone campaign report",
  "Target": "Organizations in the consumer goods, process manufacturing and agriculture, real estate, discrete manufacturing, professional services sectors, and K-12 education institutions",
  "Hybrid_Classification": "BEC Pure",
  "Channel_Transition": "None",
  "Tactics": [
    "Typosquatting / lookalike domain",
    "Fake reply-chain / thread hijacking",
    "Spoofed sender display name"
  ],
  "Roles": {
    "Attacker": "Not specified in report",
    "Impersonated_Role": "Executive, Teacher at a K-12 institution",
    "Victim": "Employee who worked with the impersonated executive, Unspecified recipient in education sector"
  },
  "Request": "Purchase a physical gift card (such as an iTunes gift card)",
  "Pretext": "Started with a vague request like 'I need you to do a task for me' or 'Let me know if you’re available', followed by claims of being sick with the flu, unable to leave the house, and needing a gift card for a nephew's birthday",
  "Persuasion": [
    "Authority",
    "Urgency"
  ],
  "Timing": "Not specified in report",
  "Impact": "Gift card theft, where codes are redeemed and converted to cryptocurrency or foreign currencies, then transferred to untraceable attacker-owned accounts",
  "Note_on_Ambiguity": "The report opens with a hypothetical executive assistant (EA) scenario for illustrative purposes, which could be confused with the actual campaign data. The extracted data relies only on the specific campaign artifacts provided later in the report (e.g., the K-12 teacher and the executive named 'Steve')."
}
```

2. Mailbox rules in O365—a post-exploitation tactic in cloud ATO \[cite: 2\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Proofpoint",
  "Case_Source_Type": "Illustrative case within aggregate report",
  "Target": "Accounting Specialist, Assistant to the CEO, third-party vendors, students, faculty, and retired staff",
  "Hybrid_Classification": "BEC Pure",
  "Channel_Transition": "None",
  "Tactics": [
    "Compromised legitimate account (ATO)",
    "Mailbox rule manipulation",
    "Homoglyph domain spoofing",
    "Fake reply-chain / thread hijacking",
    "Adversary-in-the-middle (AiTM)"
  ],
  "Roles": {
    "Attacker": "Not specified in report",
    "Impersonated_Role": "Accounting Specialist, Assistant to the CEO, and legitimate tenant",
    "Victim": "Assistant to the CEO, payroll specialist, third-party vendor, and university community members"
  },
  "Request": "Initiate a fraudulent payroll-related action, request a duplicate payment to an attacker-controlled account, and request upfront fees or personal information",
  "Pretext": "FW: Payment Receipt, Payroll enrollment, inquiring about the status of a transaction, fake job postings, scholarship scams, and fraudulent marketplace listings",
  "Persuasion": "Not specified in report",
  "Timing": "Semester start dates or graduation season",
  "Impact": "Fraudulent payroll actions, potential duplicate payments to attacker-controlled accounts, and mass spam distribution",
  "Note_on_Ambiguity": "The report provides an aggregate analysis of mailbox rule abuse and highlights three distinct illustrative scenarios (Payroll Fraud, Email Hijacking, and University Account Takeover). The extracted values represent a combined coding of these specific examples as no single named campaign encompasses all details."
}
```

3. File hosting services misused for identity phishing \[cite: 14\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Microsoft Threat Intelligence",
  "Case_Source_Type": "Illustrative case within aggregate report",
  "Target": "Organizations and enterprise accounts",
  "Hybrid_Classification": "Hybrid - Impersonation necessary",
  "Channel_Transition": "Email > File hosting app (SharePoint, OneDrive, Dropbox) > AiTM phishing page",
  "Tactics": [
    "Compromised third-party vendor account",
    "Adversary-in-the-middle (AiTM)",
    "Spoofed sender display name",
    "Other (Hosting files with restricted access and view-only restrictions to evade email detonation systems)"
  ],
  "Roles": {
    "Attacker": "Not specified in report",
    "Impersonated_Role": "User within a trusted vendor, administrators, help desk, or IT support personnel",
    "Victim": "Target organization and targeted recipient"
  },
  "Request": "Verify identity by providing an email address, enter a one-time password (OTP), click a malicious access link within a view-only document, and submit password and MFA credentials",
  "Pretext": "Automated file sharing notifications containing familiar topics based on existing conversations (e.g., 'Audit Report 2024'), current context (e.g., 'IT Filing Support 2024', 'Forms related to Tax submission'), or urgency (e.g., 'Urgent:Attention Required', 'Compromised Password Reset')",
  "Persuasion": [
    "Urgency"
  ],
  "Timing": "Not specified in report",
  "Impact": "Compromised identities and devices, business email compromise (BEC) attacks, financial fraud, data exfiltration, and lateral movement to endpoints",
  "Note_on_Ambiguity": "Not specified in report"
}
```

4. Business email compromise campaign targets wide range of orgs with gift card scam \[cite: 15\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Microsoft Threat Intelligence",
  "Case_Source_Type": "Standalone campaign report",
  "Target": "Organizations in the consumer goods, process manufacturing and agriculture, real estate, discrete manufacturing, and professional services sectors, and K-12 institutions",
  "Hybrid_Classification": "BEC Pure",
  "Channel_Transition": "None (single channel throughout)",
  "Tactics": [
    "Typosquatting / lookalike domain",
    "Spoofed sender display name",
    "Fake reply-chain / thread hijacking"
  ],
  "Roles": {
    "Attacker": "Not specified in report",
    "Impersonated_Role": "Executive (unspecified), teacher at a K-12 institution",
    "Victim": "Someone who worked with the impersonated executive, email recipient"
  },
  "Request": "Purchase gift cards, purchase a physical gift card, get an iTunes gift card",
  "Pretext": "Give to the team as an incentive for their hard work during the pandemic, unable to leave their house to buy a gift card, down with the flu and seriously ill, needing a gift card for a nephew's birthday",
  "Persuasion": [
    "Authority",
    "Urgency"
  ],
  "Timing": "Not specified in report",
  "Impact": "Gift card theft, where stolen gift card codes are redeemed, converted to cryptocurrency or other foreign currencies, and transferred to attacker-owned accounts untraceably",
  "Note_on_Ambiguity": "Not specified in report"
}
```

5. Security Brief: French BEC Threat Actor Targets Property Payments \[cite: 16\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Proofpoint",
  "Case_Source_Type": "Standalone campaign report",
  "Target": "People in France and occasionally in Canada",
  "Hybrid_Classification": "BEC Pure",
  "Channel_Transition": "None (single channel throughout)",
  "Tactics": [
    "Compromised legitimate account (ATO)"
  ],
  "Roles": {
    "Attacker": "TA2900",
    "Impersonated_Role": "Rental company, rental property management, or real estate management accounting",
    "Victim": "People in France and occasionally in Canada"
  },
  "Request": "Send their next rent payment to a new account using the International Bank Account Number (IBAN) details provided by the attacker, reply to the email to receive new bank account details, or reply with evidence of their latest rental payment and authorization for automatic payment of future rent installments",
  "Pretext": "The rental installment for their property has not been received and they need to submit payment immediately, and the rental company's bank account details have changed",
  "Persuasion": [
    "Urgency"
  ],
  "Timing": "Not specified in report",
  "Impact": "Financial theft",
  "Note_on_Ambiguity": "Not specified in report"
}
```

6. TA4903: Actor Spoofs U.S. Government, Small Businesses in Phishing, BEC Bids \[cite: 17\]

```json
{
  "Campaign_name": "Not specified in report",
  "Advisor": "Proofpoint",
  "Case_Source_Type": "Illustrative case within aggregate report",
  "Target": "Organizations located in the United States and occasionally globally, including small and medium-sized businesses (SMBs) across sectors such as construction, manufacturing, energy, finance, healthcare, food and beverage, and others",
  "Hybrid_Classification": "Hybrid - Impersonation necessary",
  "Channel_Transition": "None (single channel throughout)",
  "Tactics": [
    "Compromised legitimate account (ATO)",
    "Adversary-in-the-middle (AiTM)",
    "Typosquatting / lookalike domain",
    "Fake reply-chain / thread hijacking",
    "Other (QR codes in credential phishing)"
  ],
  "Roles": {
    "Attacker": "TA4903",
    "Impersonated_Role": "U.S. government entities (including the Department of Labor, Housing and Urban Development, Transportation, Commerce, Agriculture, and Small Business Administration), small and medium-sized businesses (SMBs), produce and manufacturing companies, and likely suppliers",
    "Victim": "Entities in the U.S. and occasionally globally, as well as business partners and financial institutions of original credential phishing victims"
  },
  "Request": "Provide payment and banking details, update banking information, download bid documents, scan QR codes, and provide username and password credentials",
  "Pretext": "Government bid proposal lures, confidential documents, ACH payments, and secure message lures, alerts stating the sender's organization suffered a cyberattack requiring urgent banking information updates, and invoicing or remittance themes",
  "Persuasion": [
    "Authority",
    "Urgency"
  ],
  "Timing": "Not specified in report",
  "Impact": "Stolen corporate credentials, infiltrated mailboxes, and follow-on business email compromise (BEC) activity such as invoice fraud or payroll redirect",
  "Note_on_Ambiguity": "Not specified in report"
}
```

7. Look What You Made Me Do: TA453 Uses Multi-Persona Impersonation to Capitalize on FOMO \[cite: 18\]

```json
{
  "Campaign_name": "Group Project / BadBlood",
  "Advisor": "Proofpoint",
  "Case_Source_Type": "Standalone campaign report",
  "Target": "Academics, policymakers, diplomats, journalists, and human rights workers, medical personnel specializing in genome research, and academics involved in nuclear arms control",
  "Hybrid_Classification": "Hybrid - Impersonation necessary",
  "Channel_Transition": "None (single channel throughout)",
  "Tactics": [
    "Spoofed sender display name",
    "Other (Multi-Persona Impersonation / using at least two actor-controlled personas on a single email thread)",
    "Other (Credential harvesting links and Remote Template Injection macros)"
  ],
  "Roles": {
    "Attacker": "TA453 (also tracked as Charming Kitten, PHOSPHORUS, and APT42)",
    "Impersonated_Role": "Journalist or policy adjacent individual, Aaron Stein, Director of Research at FRPI, Richard Wike, director of global attitudes research at PEW Research Center, Harald Ott, a fellow in cardiothoracic surgery, Claire Parry, Assistant Director at the Centre for Universal Health, Dr. Andrew Marshall, chief editor of Nature Biotechnology, Carroll Doherty, Director of Political Research, Daniel Krcmaric, and Sharan Grewal",
    "Victim": "Researchers, target specializing in genome research, and a prominent academic involved in nuclear arms control"
  },
  "Request": "Answer questions to ponder about Iraq's position, have a chat or provide comments, or read an article and make an outline",
  "Pretext": "Collaborate on research about issues relating to the Middle East, discuss organ regeneration as a theoretical alternative to transplantation, or discuss a possible US versus Russia clash",
  "Persuasion": [
    "Conformity",
    "Liking"
  ],
  "Timing": "Not specified in report",
  "Impact": "Credential harvesting, and data exfiltration (username, list of running processes, and public IP) to support intelligence priorities",
  "Note_on_Ambiguity": "Not specified in report"
}
```

8. As Delta Variant Spreads, COVID-19 Themes Make Resurgence In Email Threats \[cite: 19\]  
   

```json
{
  "Campaign_name": "Not specified in report[cite: 19]",
  "Advisor": "Proofpoint[cite: 19]",
  "Case_Source_Type": "Illustrative case within aggregate report[cite: 19]",
  "Target": "Thousands of organizations globally[cite: 19]",
  "Hybrid_Classification": "Hybrid - Impersonation necessary[cite: 19]",
  "Channel_Transition": "None (single channel throughout)[cite: 19]",
  "Tactics": [
    "Spoofed sender display name[cite: 19]",
    "Other (fake Microsoft authentication page)[cite: 19]"
  ],
  "Roles": {
    "Attacker": "Not specified in report[cite: 19]",
    "Impersonated_Role": "Target entities' human resources divisions[cite: 19]",
    "Victim": "Thousands of organizations globally[cite: 19]"
  },
  "Request": "Visit a URL likely leading to a fake Microsoft authentication page designed to harvest user credentials[cite: 19]",
  "Pretext": "Vaccination self-compliance reports[cite: 19]",
  "Persuasion": [
    "Authority[cite: 19]"
  ],
  "Timing": "Not specified in report[cite: 19]",
  "Impact": "Harvest user credentials[cite: 19]",
  "Note_on_Ambiguity": "Not specified in report[cite: 19]"
}
```

9. BEC Taxonomy: Gift Carding \[cite: 20\]

```json
{
  "Campaign_name": "Not specified in report[cite: 20]",
  "Advisor": "Proofpoint[cite: 20]",
  "Case_Source_Type": "Illustrative case within aggregate report[cite: 20]",
  "Target": "Not specified in report[cite: 20]",
  "Hybrid_Classification": "BEC Pure[cite: 20]",
  "Channel_Transition": "None[cite: 20]",
  "Tactics": [
    "Spoofed sender display name[cite: 20]",
    "Other (Domain spoofing)[cite: 20]",
    "Other (Reply-to manipulation)[cite: 20]",
    "Other (Quick task email to test receptivity before the main request)[cite: 20]"
  ],
  "Roles": {
    "Attacker": "Not specified in report[cite: 20]",
    "Impersonated_Role": "A person in leadership or a position of authority within a company[cite: 20], close friends and family members[cite: 20], President[cite: 20], or President & Chief Executive Officer[cite: 20]",
    "Victim": "Email recipient[cite: 20] or employees[cite: 20]"
  },
  "Request": "Purchasing gift cards and sending the gift card number and PIN to the threat actor[cite: 20], make arrangements for donations (gift cards) to Veterans at Hospice care units[cite: 20], get a Target gift card from any nearby Grocery store or CVS[cite: 20], or get a purchase done on behalf of the sender[cite: 20]",
  "Pretext": "A hospice situation[cite: 20], being out of town and in isolation and unable to get a gift for a niece's upcoming birthday[cite: 20], or distributing gift cards to employees as a thank you for their work ahead of the Fourth of July celebration[cite: 20]",
  "Persuasion": [
    "Authority[cite: 20]",
    "Urgency[cite: 20]",
    "Liking[cite: 20]"
  ],
  "Timing": "Holiday[cite: 20], Fourth of July celebration in the United States[cite: 20], or niece's upcoming birthday[cite: 20]",
  "Impact": "Financial extraction[cite: 20], costing on average $840 per incident[cite: 20]",
  "Note_on_Ambiguity": "Not specified in report[cite: 20]"
}
```

10. Security Brief: Job-themed email threats remain a preferred theme for threat actors \[cite: 21\]

```json
{
  "Campaign_name": "Not specified in report[cite: 21]",
  "Advisor": "Proofpoint[cite: 21]",
  "Case_Source_Type": "Illustrative case within aggregate report[cite: 21]",
  "Target": "Businesses of all sizes and across industries[cite: 21]",
  "Hybrid_Classification": "BEC Pure[cite: 21]",
  "Channel_Transition": "None[cite: 21]",
  "Tactics": [
    "Other (Fake job postings using free email services such as Yahoo or Outlook)[cite: 21]"
  ],
  "Roles": {
    "Attacker": "Business Email Compromise (BEC) threat actors[cite: 21]",
    "Impersonated_Role": "Employer offering an employment opportunity[cite: 21], a government official, a legal representative, or a person in a dire situation[cite: 21]",
    "Victim": "Email recipient[cite: 21]"
  },
  "Request": "Submit your Resume if you have an interest to our email[cite: 21], click on malicious links, download attachments, send personal data[cite: 21], or pay an upfront fee[cite: 21]",
  "Pretext": "Fake job postings[cite: 21], such as fitting the requirements for an employment opportunity of Retail Buyer based at home[cite: 21], or a story for how they have received a large amount of money[cite: 21]",
  "Persuasion": [
    "Not specified in report[cite: 21]"
  ],
  "Timing": "Not specified in report[cite: 21]",
  "Impact": "Steal personally identifiable information[cite: 21], recruit Money Mules to move funds around and obfuscate the fund origin[cite: 21], or advance-fee fraud (AFF) to steal money from victims[cite: 21]",
  "Note_on_Ambiguity": "Not specified in report[cite: 21]"
}
```

11. Phishing Campaigns Targeting Higher Education Institutions \- Case Study 1: Google Forms Phishing Campaign  \[cite: 22\]

```json
{
  "Campaign_name": "Case Study 1: Google Forms Phishing Campaign[cite: 22]",
  "Advisor": "Mandiant[cite: 22]",
  "Case_Source_Type": "Illustrative case within aggregate report[cite: 22]",
  "Target": "Education industry, specifically U.S.-based universities[cite: 12]",
  "Hybrid_Classification": "Hybrid - Impersonation necessary[cite: 22]",
  "Channel_Transition": "Email > Google Form[cite: 22]",
  "Tactics": [
    "Other (Malicious Google Forms hosted on compromised educational institutions)[cite: 22]"
  ],
  "Roles": {
    "Attacker": "Not specified in report[cite: 22]",
    "Impersonated_Role": "University communications[cite: 22], school[cite: 22], and financial distribution partner[cite: 22]",
    "Victim": "Students[cite: 22]"
  },
  "Request": "Follow the instructions to validate school account[cite: 22], provide the required documentation or verification information for a refund[cite: 22], provide the login details for both accounts[cite: 22], or review and update financial institution information[cite: 22]",
  "Pretext": "School account requires validation[cite: 22], refund request is currently pending[cite: 22], Office 365 account is associated with logins from two separate university portals[cite: 22], or an outstanding issue regarding the distribution of financial aid[cite: 22]",
  "Persuasion": [
    "Urgency[cite: 22]"
  ],
  "Timing": "Beginning of the school year[cite: 22] and financial aid deadlines[cite: 22]",
  "Impact": "Payment redirection attacks[cite: 22]",
  "Note_on_Ambiguity": "Not specified in report[cite: 22]"
}
```

12. Phishing Campaigns Targeting Higher Education Institutions \- Case Study 3: Two-Step Phishing Campaign  \[cite: 22\]

```json
{
  "Campaign_name": "Case Study 3: Two-Step Phishing Campaign Targeting Staff and Students[cite: 22]",
  "Advisor": "Google's Workspace Trust and Safety team[cite: 22]",
  "Case_Source_Type": "Illustrative case within aggregate report[cite: 22]",
  "Target": "Thousands of educational institution users per month[cite: 22]",
  "Hybrid_Classification": "Hybrid - Impersonation necessary[cite: 22]",
  "Channel_Transition": "Email > Phishing form[cite: 22]",
  "Tactics": [
    "Compromised legitimate account (ATO)[cite: 22]",
    "Other (Phishing forms designed to look like job applications)[cite: 22]"
  ],
  "Roles": {
    "Attacker": "Cyber threat actors[cite: 22]",
    "Impersonated_Role": "HR Department[cite: 22] and school HR[cite: 22]",
    "Victim": "Faculty and staff[cite: 22], and students[cite: 22]"
  },
  "Request": "Provide login credentials in order to view a document about a raise or bonus[cite: 22], and provide personal and financial information[cite: 22]",
  "Pretext": "A formal notification regarding prioritized payroll adjustment and benefits update[cite: 22], and a flexible part-time job opportunity (2025 ONLINE WORK FROM HOME JOB) affiliated with the school HR[cite: 22]",
  "Persuasion": [
    "Authority[cite: 22]",
    "Urgency[cite: 22]"
  ],
  "Timing": "Beginning of the school year[cite: 22] and financial aid deadlines[cite: 22]",
  "Impact": "Account hijacking[cite: 22] and payment redirection attacks[cite: 22]",
  "Note_on_Ambiguity": "Not specified in report[cite: 22]"
}
```

## Report Table Prompt V1

```
START OF PROMPT FOR GEMINI - REPORTS TABLE
Role and Objective: Act as an expert analyst in threat intelligence and quantitative data. Your objective is to read the aggregated cybersecurity report provided at the end of this prompt and systematically extract the macro statistics and report metadata, based strictly on our coding scheme for the Reports Table.
Critical Extraction Rules (Zero-Inference):
Do not assume statistical data. If the number of BEC incidents or financial losses are not explicitly broken down for "Business Email Compromise" (or accepted equivalent terms), code it as "Not specified in the report". Do not attempt to calculate or deduce figures from general totals.
Adherence to closed categories: For variables like "Report Type" or "Data source", use only the permitted options.
Handling overlaps (Ambiguity): If the report presents figures that overlap with other categories (e.g., combining BEC with real estate fraud without breaking it down), do not invent the division. Extract the provided number but mandatorily document it in "Note_on_Ambiguity".
Required Output Structure (Generate a JSON block with the following fields):
"Report_Name": Official name of the report (Open response).
"Report_Type": Options: "Trimestral", "Landscape", "Annual".
"Period_Report": Options: "Annual", "Q1", "Q2", "Q3", "Q4".
"Report_year": Year of the report in YYYY format.
"Geographic_Scope": Options: "Global", "U.S.", "Other", or specific region.
"Advisor": Organization publishing the report (e.g., FBI IC3, Microsoft, APWG, Proofpoint, Abnormal, Mandiant, Cofense).
"Advisor_Type": Options: "Government", "Vendor", "Academic", "Non-profit".
"Data_source": Options: "Self-reported victims", "Vendor customer telemetry", "Not specified in the report".
"Incident_counts": Exact integer number of reported incidents, or "Not specified in the report".
"Financials_loss": Exact monetary amount (including currency, e.g., USD $3,046,598,558), or "Not specified in the report".
"Information_website": URL of the report.
"Note_on_Ambiguity": Describe any situation where it is unclear if a figure corresponds exclusively to BEC, if the data sourcing is unspecified, or if there are overlapping figures.
Aggregated report to analyze: [Paste the full text or statistical excerpt of the report here]
END OF PROMPT - REPORTS TABLE
```

### Reports Extractions**

1. Internet Crime Report 2025\. Internet Crime Complaint Center (IC3) \[cite: 3\]

```json
{
  "Report_Name": "2025 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2025",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 24768,
  "Financials_loss": "USD $3,046,598,558",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly breaks down the overall macro statistics for Business Email Compromise with 24,768 incidents and $3,046,598,558 in losses[cite: 3]. However, overlapping categorization occurs in the 'FFKC in Elder Fraud' section, where the report combines figures as 'BEC (BEC/Real Estate)' for 104 FFKC incidents[cite: 3]."
}
```

2. Internet Crime Report 2024\. Internet Crime Complaint Center (IC3) \[cite: 4\]

```json
{
  "Report_Name": "2024 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2024",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 21442,
  "Financials_loss": "USD $2,770,151,146",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly breaks down the overall macro statistics for Business Email Compromise with 21,442 incidents[cite: 4] and $2,770,151,146 in losses[cite: 4]. A caveat in the Elder Fraud section notes that BEC counts for the 60+ demographic include complainants reporting on behalf of a business or personally, but this does not create a category overlap for the general macro statistics[cite: 4]."
}
```

3. Internet Crime Report 2023\. Internet Crime Complaint Center (IC3) \[cite: 5\]

```json
{
  "Report_Name": "2023 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2023",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 21489,
  "Financials_loss": "USD $2,946,830,270",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2023_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly breaks down the overall macro statistics for Business Email Compromise (BEC) with 21,489 incidents[cite: 5] and $2,946,830,270 in losses[cite: 5]. While the narrative sections mention that BEC schemes historically involve the targeting of the real estate sector, the overall quantitative figures for BEC and Real Estate are separated in the final macro statistics tables without overlapping[cite: 5]."
}
```

4. Internet Crime Report 2022\. Internet Crime Complaint Center (IC3) \[cite: 6\]

```json
{
  "Report_Name": "2022 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2022",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 21832,
  "Financials_loss": "USD $2,742,354,049",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2022_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly breaks down the overall macro statistics for Business Email Compromise with 21,832 incidents and $2,742,354,049 in losses[cite: 6]. While the narrative mentions that BEC schemes historically involve the targeting of the real estate sector, the overall quantitative tables separate BEC and Real Estate without overlapping the main figures[cite: 6]."
}
```

5. Internet Crime Report 2021\. Internet Crime Complaint Center (IC3) \[cite: 7\]

```json
{
  "Report_Name": "2021 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2021",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 19954,
  "Financials_loss": "USD $2,395,953,296",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2021_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 19,954 incidents[cite: 7] and $2,395,953,296 in losses[cite: 7]. There is no further breakdown separating BEC from EAC[cite: 7]."
}
```

6. Internet Crime Report 2020\. Internet Crime Complaint Center (IC3) \[cite: 8\]

```json
{
  "Report_Name": "2020 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2020",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 19369,
  "Financials_loss": "USD $1,866,642,107",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2020_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 19,369 incidents[cite: 8] and $1,866,642,107 in losses[cite: 8]. There is no further quantitative breakdown separating BEC from EAC[cite: 8]."
}
```

7. Internet Crime Report 2019\. Internet Crime Complaint Center (IC3) \[cite: 9\]

```json
{
  "Report_Name": "2019 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2019",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 23775,
  "Financials_loss": "USD $1,776,549,688",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2019_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 23,775 incidents[cite: 9] and $1,776,549,688 in losses[cite: 9]. There is no further quantitative breakdown separating BEC from EAC[cite: 9]."
}
```

8. Internet Crime Report 2018\. Internet Crime Complaint Center (IC3) \[cite: 10\]

```json
{
  "Report_Name": "2018 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2018",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 20373,
  "Financials_loss": "USD $1,297,803,489",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2018_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 20,373 incidents[cite: 10] and $1,297,803,489 in losses[cite: 10]. There is no further quantitative breakdown separating BEC from EAC[cite: 10]."
}
```

9. Internet Crime Report 2017\. Internet Crime Complaint Center (IC3) \[cite: 11\]

```json
{
  "Report_Name": "2017 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2017",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 15690,
  "Financials_loss": "USD $676,151,185",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2017_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 15,690 incidents[cite: 11] and $676,151,185 in losses[cite: 11]. There is no further quantitative breakdown separating BEC from EAC[cite: 11]."
}
```

10. Internet Crime Report 2016\. Internet Crime Complaint Center (IC3) \[cite: 12\]

```json
{
  "Report_Name": "2016 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2016",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 12005,
  "Financials_loss": "USD $360,513,961",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2016_IC3Report.pdf",
  "Note_on_Ambiguity": "The report explicitly groups Business Email Compromise (BEC) with Email Account Compromise (EAC) into a single category for its macro statistics, reporting a combined 12,005 incidents[cite: 12] and $360,513,961 in losses[cite: 12]. There is no further quantitative breakdown separating BEC from EAC[cite: 12]."
}
```

11. Internet Crime Report 2015\. Internet Crime Complaint Center (IC3) \[cite: 13\]

```json
{
  "Report_Name": "2015 Internet Crime Report",
  "Report_Type": "Annual",
  "Period_Report": "Annual",
  "Report_year": "2015",
  "Geographic_Scope": "Global",
  "Advisor": "FBI IC3",
  "Advisor_Type": "Government",
  "Data_source": "Self-reported victims",
  "Incident_counts": 7837,
  "Financials_loss": "USD $246,226,016",
  "Information_website": "https://www.ic3.gov/AnnualReport/Reports/2015_IC3Report.pdf",
  "Note_on_Ambiguity": "The report presents conflicting figures for Business Email Compromise (BEC)[cite: 13]. The narrative text states there were 7,838 BEC complaints with losses over $263 million[cite: 13]. However, the '2015 Crime Types' tables list 7,837 victims[cite: 11] and $246,226,016 in losses for Business Email Compromise[cite: 13]. Furthermore, Email Account Compromise (EAC) is tracked separately in the narrative with 281 complaints and over $11 million in losses[cite: 13], but EAC does not appear as a distinct category in the overall crime type tables[cite: 13]."
}
```

## References

1. Miron, A. A. P. A. A. Y. (2026, April 13). Mailbox rules in O365—a post-exploitation tactic in cloud ATO. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/mailbox-rules-o365-post-exploitation-tactic-cloud-ato](https://www.proofpoint.com/us/blog/threat-insight/mailbox-rules-o365-post-exploitation-tactic-cloud-ato)   
2. Response, M. I. (2026, April 9). Investigating Storm-2755: “Payroll pirate” attacks targeting Canadian employees. Microsoft Security Blog. [https\://www\.microsoft.com/en-us/security/blog/2026/04/09/investigating-storm-2755-payroll-pirate-attacks-targeting-canadian-employees/](https://www.microsoft.com/en-us/security/blog/2026/04/09/investigating-storm-2755-payroll-pirate-attacks-targeting-canadian-employees/)   
3. Federal Bureau of Investigation (FBI). (2026, April 6). Federal Bureau of Investigation \- Internet Crime Report 2025\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2025\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf)  
4. Federal Bureau of Investigation (FBI). (2025, April 23). Federal Bureau of Investigation \- Internet Crime Report 2024\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2024\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2024_IC3Report.pdf)   
5. Federal Bureau of Investigation (FBI). (2024, March 6). Federal Bureau of Investigation \- Internet Crime Report 2023\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2023\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2023_IC3Report.pdf)   
6. Federal Bureau of Investigation (FBI). (2023, April 10). Federal Bureau of Investigation \- Internet Crime Report 2022\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2022\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2022_IC3Report.pdf)   
7. Federal Bureau of Investigation (FBI). (2022, March 22). Federal Bureau of Investigation \- Internet Crime Report 2021\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2021\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2021_IC3Report.pdf)   
8. Federal Bureau of Investigation (FBI). (2021, March 17). Federal Bureau of Investigation \- Internet Crime Report 2020\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2020\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2020_IC3Report.pdf)   
9. Federal Bureau of Investigation (FBI). (2020, February 11). Federal Bureau of Investigation \- Internet Crime Report 2019\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2019\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2019_IC3Report.pdf)   
10. Federal Bureau of Investigation (FBI). (2019, April 22). Federal Bureau of Investigation \- Internet Crime Report 2018\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2018\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2018_IC3Report.pdf)   
11. Federal Bureau of Investigation (FBI). (2018, May 7). Federal Bureau of Investigation \- Internet Crime Report 2017\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2017\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2017_IC3Report.pdf)   
12. Federal Bureau of Investigation (FBI). (2017, June 22). Federal Bureau of Investigation \- Internet Crime Report 2016\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2016\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2016_IC3Report.pdf)   
13. Federal Bureau of Investigation (FBI). (2016, May). Federal Bureau of Investigation \- Internet Crime Report 2015\. Internet Crime Complaint Center (IC3). [https\://www\.ic3.gov/AnnualReport/Reports/2015\_IC3Report.pdf](https://www.ic3.gov/AnnualReport/Reports/2015_IC3Report.pdf)   
14. Intelligence, M. T. (2024, October 8). File hosting services misused for identity phishing. Microsoft Security Blog. [https\://www\.microsoft.com/en-us/security/blog/2024/10/08/file-hosting-services-misused-for-identity-phishing/](https://www.microsoft.com/en-us/security/blog/2024/10/08/file-hosting-services-misused-for-identity-phishing/)   
15. Intelligence, M. T. (2021, May 6). Business email compromise campaign targets wide range of orgs with gift card scam. Microsoft Security Blog. [https\://www\.microsoft.com/en-us/security/blog/2021/05/06/business-email-compromise-campaign-targets-wide-range-of-orgs-with-gift-card-scam/](https://www.microsoft.com/en-us/security/blog/2021/05/06/business-email-compromise-campaign-targets-wide-range-of-orgs-with-gift-card-scam/)   
16. Sabotka, S., & Team, P. T. R. (2025, April 28). Security Brief:  French BEC Threat Actor Targets Property Payments. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/security-brief-french-bec-threat-actor-targets-property-payments](https://www.proofpoint.com/us/blog/threat-insight/security-brief-french-bec-threat-actor-targets-property-payments)   
17. Miller, S. L. J. G. A. D. (2024, May 6). TA4903: Actor Spoofs U.S. Government, Small Businesses in Phishing, BEC Bids. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/ta4903-actor-spoofs-us-government-small-businesses-phishing-bec-bids](https://www.proofpoint.com/us/blog/threat-insight/ta4903-actor-spoofs-us-government-small-businesses-phishing-bec-bids)   
18. Rausch, J. M. K. E. A. A. (2022, September 13). Look What You Made Me Do: TA453 Uses Multi-Persona Impersonation to Capitalize on FOMO. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/ta453-uses-multi-persona-impersonation-capitalize-fomo](https://www.proofpoint.com/us/blog/threat-insight/ta453-uses-multi-persona-impersonation-capitalize-fomo)   
19. Larson, S. (2021, August 24). As Delta Variant Spreads, COVID-19 Themes Make Resurgence In Email Threats. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/delta-variant-spreads-covid-19-themes-make-resurgence-email-threats](https://www.proofpoint.com/us/blog/threat-insight/delta-variant-spreads-covid-19-themes-make-resurgence-email-threats)   
20. Scholten, S., & Giering, C. (2021, July 31). BEC Taxonomy: Gift Carding. Proofpoint. [https\://www\.proofpoint.com/us/blog/threat-insight/bec-taxonomy-gift-carding](https://www.proofpoint.com/us/blog/threat-insight/bec-taxonomy-gift-carding)  
21. Scholten, S. L. A. S. (2021, June 3). Security Brief: Job-themed email threats remain a preferred theme for threat actors. Proofpoint. [https\://www\.proofpoint.com/us/blog/security-briefs/job-themed-email-threats-remain-preferred-theme-threat-actors](https://www.proofpoint.com/us/blog/security-briefs/job-themed-email-threats-remain-preferred-theme-threat-actors)   
22. Mandiant. (2025, February 24). Phishing Campaigns Targeting Higher Education Institutions. Google Cloud Blog. [https\://cloud.google.com/blog/topics/threat-intelligence/phishing-targeting-higher-education](https://cloud.google.com/blog/topics/threat-intelligence/phishing-targeting-higher-education)