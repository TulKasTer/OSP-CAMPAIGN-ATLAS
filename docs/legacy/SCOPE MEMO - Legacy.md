# Scope Memo (Legacy)
**Version:** 1.0-Legacy \
**Date:** 2026-08-21

## Project Definition 
“This project aims to map the structure of real, publicly reported BEC campaigns, considering their channels, roles, requests, pretexts, and timing.”

## BEC fraud definition  
“It is when a criminal impersonates a trusted individual (executive, supplier, or partner) to induce a victim to transfer money or provide information. This is typically carried out through a sequence of messages that may involve one or more channels.”

## Project boundaries

| In scope | Out of scope |
| ----- | ----- |
| Public BEC report. | Mass Phishing without impersonation. |
| Request for money or data. | Reports without sufficient information to code. |
| Campaigns with sufficient details to code the channel, role, and pretext. | Campaigns where the fraud is committed without relying on identity impersonation via messaging. |
| Campaigns featuring a sequence of events. | Purely statistical/aggregated reports without an illustrative case. |

In the event of a hybrid campaign, where a BEC campaign is combined with another type of attack (e.g., account takeover, ransomware, credential theft), it is considered within scope if the impersonation component was necessary for the fraud to succeed. 

**Note:** Whether or not the BEC campaign was successful, this does not exclude it from the scope.

## Unit of analysis

Each row in the dataset represents an individual BEC campaign, being a specific and distinguishable case with its own sequence of channels, roles, pretexts, requests, and timing. Purely statistical or aggregated reports (annual or quarterly reports, or any format covering a specific timeframe) are excluded as rows. If an aggregated report includes an illustrative case with enough information to code its channel, roles, and pretext, this individual case can indeed be considered a row, regardless of whether it is used solely as context within the report.

## Expected sources

* FBI IC3  
* Microsoft  
* APWG  
* Proofpoint  
* Abnormal  
* Mandiant  
* Cofense

## Identified Ambiguities
“In the project, ambiguity is defined as any situation in which the report does not provide sufficient information, or presents contradictory information, that prevent the clear assignment of a value to the core variables of the project (channel, roles, requests, pretexts, and timing.)”