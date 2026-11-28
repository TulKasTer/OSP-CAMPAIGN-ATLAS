# Frozen Dataset V1 \- OSP CAMPAIGN ATLAS
**Author:** JFBV  
**Version:** 1.0  
**Date:** 2026-11-22

## Summary  
The project includes a dataset of campaigns, reports, excluded campaigns, and the sources from which the coded campaigns were obtained. Initially, 20 campaign report sources were found manually, 10 of which remained in the final dataset. Next, the LLM models ***Anthropic Claude Sonnet 5.5*** and ***Google Gemini 4 Argon*** were used to search for additional campaign report sources; *Claude* yielded 68 campaign links, while *Gemini* yielded 16 , resulting in a list of 94 links.  
Regarding reports, 11 data report links were collected manually. The same LLM procedure was applied, this time using only *Claude*, which yielded 1 report links, bringing the total to 12 report sources.  
Using these links, the coding process began for campaigns, reports, and excluded campaigns. Ultimately, 54 unique campaign links and 12 report links were validated, while 50 links were placed in the exclusion log (excluded campaigns).  
In the end, 69 campaigns, 12 reports and 63 excluded campaigns were obtained for ATLAS.

## Frozen Dataset
[Frozen Dataset.csv](../data/dataset_v1_FROZEN.csv)


## PRISMA Diagram  
![](./image/PRISMA-diagram-2026-11-22-135904.png)