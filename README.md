# HMIS System Performance Analysis
### Sacramento Continuum of Care — Work Sample
**Analyst:** Yesica Mendoza | **Reporting Period:** January 2023 – June 2025

---

## Project Overview

This project analyzes a synthetic HMIS (Homeless Management Information System) dataset structured to follow **HUD Data Standards** — the same schema used by real Continuum of Care organizations like Sacramento Steps Forward.

The goal was to transform raw enrollment data into clear, actionable performance insights for both technical and non-technical audiences, including:

- A **Looker Studio interactive dashboard** for operational monitoring
- A **PowerPoint presentation** for community stakeholders
- A **documented Python analysis pipeline** for reproducibility

> ⚠️ **Data notice:** All data is 100% synthetic. No real client information was used. Field names, categories, and structure follow HUD Data Standards conventions to mirror real HMIS environments.

---

## Live Dashboard

📊 **[View the Looker Studio Dashboard](https://datastudio.google.com/reporting/f29cdd42-4d35-44be-b893-24f9e43a0330)**

> No Google account required to view. If charts appear blank due to corporate firewall restrictions, all findings are documented in the presentation and this README.

**Dashboard pages:**
- **Page 1 — System Overview:** KPI scorecards, monthly entries trend, exit destination distribution, length of stay by program type, capacity utilization table
- **Page 2 — Provider Performance:** Total exits vs. permanent exits by provider, permanent exit rate ranking

---

## Key Findings

| Metric | Value | Notes |
|---|---|---|
| Total Unique Clients | 2,625 | Active in system |
| Active Enrollments | 640 | No exit date recorded |
| Total Bed Capacity | 355 | Across 14 projects |
| Total Exits | 4,596 | During reporting period |
| **Permanent Exit Rate** | **34.9%** | Based on most recent exit per client |
| **180-Day Return Rate** | **34.7%** | HUD System Performance Measure |
| Top Provider | Sac Community Shelter | 41.1% permanent exit rate |

### Notable findings

**1. Permanent placements are not holding.** 34.7% of clients who exited to permanent housing returned to the homelessness system within 180 days — more than 1 in 3. This exceeds the HUD national benchmark target of ~20% and warrants investigation by project type and provider.

**2. Capacity utilization flags a data quality issue.** Several projects show active clients exceeding stated bed capacity — in one case by 533% (River City Recovery Homes, PSH). This most likely reflects open enrollments never formally closed in HMIS, not actual overcrowding.

**3. Provider performance varies meaningfully.** Sac Community Shelter leads all providers at 41.1% permanent exit rate, nearly 7 points above the system average. Providers with low rates (Family Promise Sacramento, Second Chance Sacramento) are emergency/outreach programs — a different mission, not a performance gap.

**4. June 2025 entries drop sharply.** The system shows only 89 entries in June 2025 vs. ~180–200 in prior months. This is flagged as likely incomplete data for the most recent month, not a real trend reversal.

---

## Repository Structure

```
hmis-system-performance-analysis/
│
├── README.md                          ← This file
│
├── analysis/
│   └── hmis_analysis.py               ← Main Python script (fully commented)
│
├── data/
│   ├── hmis_practice_clients.csv      ← 2,625 synthetic clients
│   ├── hmis_practice_enrollments.csv  ← 5,236 enrollment records
│   └── hmis_practice_projects.csv     ← 14 projects / providers
│
└── outputs/
    ├── sheet_kpis.csv                 ← System KPIs (wide format for Looker Studio)
    ├── sheet_monthly_entries.csv      ← Monthly enrollment trend
    ├── sheet_exit_destinations.csv    ← Exit destination distribution
    ├── sheet_provider_performance.csv ← Provider-level performance metrics
    ├── sheet_los_by_type.csv          ← Length of stay by program type
    └── sheet_utilization.csv          ← Bed capacity vs. active clients
```

---

## Data Schema

### `hmis_practice_clients.csv`
One row per unique client. Contains demographic information.

| Field | Description |
|---|---|
| ClientID | Unique client identifier |
| DOB | Date of birth |
| Gender | Gender identity |
| RaceEthnicity | Race/ethnicity category |
| VeteranStatus | Whether the client is a veteran |
| DisablingCondition | Whether a disabling condition is present |

### `hmis_practice_enrollments.csv`
One row per enrollment (a client can have multiple enrollments over time). This is the central table.

| Field | Description |
|---|---|
| EnrollmentID | Unique enrollment identifier |
| ClientID | Links to clients table |
| ProjectID | Links to projects table |
| HouseholdID | Identifies household group |
| RelationshipToHoH | Role in household (Head of Household, Child, etc.) |
| EntryDate | Date client entered the program |
| ExitDate | Date client left (blank = currently active) |
| ExitDestination | Full destination description |
| ExitDestinationCategory | Simplified category: Permanent / Temporary / Homeless / Unknown / Other |

### `hmis_practice_projects.csv`
One row per project. Contains program type and capacity.

| Field | Description |
|---|---|
| ProjectID | Unique project identifier |
| ProjectName | Full project name |
| Provider | Organization operating the project |
| ProjectType | HUD code: ES / TH / PH / PSH / SO |
| ProjectTypeDesc | Full description of program type |
| BedCapacity | Maximum number of clients the project can serve simultaneously |

**Project types:**

| Code | Type | Purpose |
|---|---|---|
| ES | Emergency Shelter | Short-term crisis response |
| TH | Transitional Housing | Bridge program toward permanent housing |
| PH | Permanent Housing | Permanent placement without ongoing subsidy |
| PSH | Permanent Supportive Housing | Permanent placement with continuous support services |
| SO | Street Outreach | Field-based engagement with unsheltered individuals |

---

## Analysis Methodology

### Tools used
- **Python 3** with pandas for data cleaning, transformation, and metric calculation
- **Google Sheets** as the data layer connecting Python outputs to Looker Studio
- **Looker Studio** for interactive dashboard visualization (Owner's credentials configured for public access)

### Key methodological decisions

**Permanent Exit Rate (34.9%)**
Calculated on each client's **most recent exit only** — not all exits ever recorded. This prevents inflating the rate for clients with multiple program cycles. Base: 2,119 unique clients with at least one recorded exit.

**180-Day Return Rate (34.7%)**
Follows the **HUD System Performance Measure** definition: of all clients who ever exited to a permanent destination, how many re-entered the homelessness system within 180 days? Calculated on unique clients, not enrollment events. Base: 1,184 unique clients with at least one permanent exit.

> These two metrics intentionally use different base populations, which is why both are documented here with explicit denominators.

**Utilization Rate**
Active clients (no exit date) divided by stated bed capacity per project. Values above 100% are treated as **data quality flags**, not operational overcrowding, pending validation against current program rosters.

**Length of Stay**
Calculated only for completed enrollments (those with a recorded exit date). Reported as average days by project type.

---

## How to Reproduce This Analysis

1. Clone this repository
2. Place the 3 CSV files from `/data` in the same directory as the script
3. Run: `python3 analysis/hmis_analysis.py`
4. Output tables will be saved to `/outputs`

**Requirements:** Python 3.8+, pandas

```bash
pip install pandas
python3 analysis/hmis_analysis.py
```

---

## Contact

**Yesica Mendoza**
yesicanmendoza@gmail.com | [LinkedIn](https://www.linkedin.com/in/yesicanmendoza) | [GitHub](https://github.com/Yesicanmendoza)

*This project was completed as a work sample for a Data Analyst position at Sacramento Steps Forward.*
