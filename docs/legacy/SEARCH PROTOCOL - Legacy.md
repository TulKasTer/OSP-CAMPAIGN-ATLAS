# Search protocol (Legacy)
**Version:** 1.0-Legacy \
**Date:** 2026-08-21

## Sources

* FBI IC3  
  * Government institution (US institution).  
  * URL: [https\://www\.ic3.gov/](https://www.ic3.gov/)   
  * Type: B \- Aggregate (almost no individual campaigns; scan for embedded illustrative cases).  
  * Search terms:  
    * “business email compromise”  
    * “BEC”  
    * “BEC fraud”  
  *   
* Microsoft  
  * Vendor institution (Microsoft).  
  * Microsoft Threat Intelligence: [https\://www\.microsoft.com/en-us/security/blog/topic/threat-intelligence/](https://www.microsoft.com/en-us/security/blog/topic/threat-intelligence/)  
  * Type: A \- Narrative.  
  * Applied filters:  
    * Business email compromises  
* APWG  
  * Nonprofit global coalition.  
  * URL: [https\://apwg.org/](https://apwg.org/)   
  * Type: B \- Aggregate.  
  * Only quarterly reports appear.  
* Proofpoint  
  * Vendor institution (Proofpoint).  
  * URL: [https\://www\.proofpoint.com/us/blog/threat-insight](https://www.proofpoint.com/us/blog/threat-insight)  
  * Type: A \- Narrative.  
  * Search Terms:  
    * “business email compromise”  
    * “BEC”  
    * “BEC fraud”  
    * “BEC campaign”  
    * “executive impersonation”  
    * “payroll diversion”  
    * “payroll fraud”  
    * “wire transfer fraud”  
* Abnormal  
  * Vendor institution (Abnormal Security).  
  * URL: [https\://abnormal.ai/es/blog/category/business-email-compromise](https://abnormal.ai/es/blog/category/business-email-compromise)   
  * Type: A \- Narrative.  
  * Selected category:  
    * Business Email Compromise  
* Mandiant  
  * Vendor institution (Google).  
  * Threat Intelligence Blog URL: [https\://cloud.google.com/blog/topics/threat-intelligence](https://cloud.google.com/blog/topics/threat-intelligence)   
  * Type: A \- Narrative.  
* Cofense  
  * Vendor institution (Cofense)  
  * URL: [https\://cofense.com/](https://cofense.com/)   
  * Type: B \- Aggregate  
  * Search terms:  
    * “business email compromise”  
    * “BEC”  
    * “BEC fraud”  
    * “BEC campaign”  
    * “vendor impersonation”  
    * “CEO fraud”  
    * “executive impersonation”  
    * “payroll fraud”  
    * “wire transfer fraud”

## Inclusion Criteria

* Public BEC report.  
* Request for money or data.  
* Sufficient detail to code channel, rol y pretext.  
* Presents a sequence of events.  
* In the campaign, there is a hybrid attack (BEC \+ other attack type): Impersonation was necessary for the fraud.  
* Si es un reporte agregado: Incluye al menos un caso ilustrativo codificable.  
* If it is an aggregated report: Includes at least one codable illustrative case.

## Exclusion Criteria

* Mass Phishing without impersonation.  
* Reports without sufficient information to code.  
* Campaigns where the fraud is committed without relying on identity impersonation via messaging.  
* Purely statistical/aggregated reports without an illustrative case. 