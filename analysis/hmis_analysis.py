"""
HMIS System Performance Analysis
Sacramento Steps Forward — Work Sample
Analyst: Yesica Mendoza
Data: Synthetic HMIS dataset (HUD Data Standards structure)

This script takes the 3 HMIS CSV files and produces 6 clean tables
ready to load into Google Sheets and connect to Looker Studio.
"""

import pandas as pd
from datetime import datetime
import os

# =============================================================
# SECTION 1: LOAD THE DATA
# =============================================================
# Load the 3 CSV files into pandas DataFrames.
# Each DataFrame works like a table in a database.

clients     = pd.read_csv('/hmis_practice_clients.csv')
enrollments = pd.read_csv('/hmis_practice_enrollments.csv')
projects    = pd.read_csv('/hmis_practice_projects.csv')

# Convert text dates into real date objects so we can
# calculate the number of days between dates.
enrollments['EntryDate'] = pd.to_datetime(enrollments['EntryDate'])
enrollments['ExitDate']  = pd.to_datetime(enrollments['ExitDate'])

print("✅ Data loaded:")
print(f"   Clients:     {len(clients):,} rows")
print(f"   Enrollments: {len(enrollments):,} rows")
print(f"   Projects:    {len(projects):,} rows")
print()

# =============================================================
# SECTION 2: SPLIT ACTIVE vs EXITED ENROLLMENTS
# =============================================================
# An enrollment WITHOUT an ExitDate = client still in the program (active)
# An enrollment WITH an ExitDate = client who has already left (exited)
# This distinction is foundational for every HMIS metric below.

active = enrollments[enrollments['ExitDate'].isna()].copy()
exited = enrollments[enrollments['ExitDate'].notna()].copy()

print(f"✅ Active enrollments (no exit date):     {len(active):,}")
print(f"   Enrollments with a recorded exit:      {len(exited):,}")
print()

# =============================================================
# SECTION 3: CALCULATE LENGTH OF STAY (LOS)
# =============================================================
# LOS = number of days between EntryDate and ExitDate.
# Only applies to enrollments that have already ended (exited).
# This is a key HUD metric — it measures how long people
# stay enrolled in each type of program.

exited['LOS_Days'] = (exited['ExitDate'] - exited['EntryDate']).dt.days

# Join with projects to know the program type for each enrollment
exited = exited.merge(
    projects[['ProjectID', 'ProjectType', 'ProjectTypeDesc', 'Provider']],
    on='ProjectID',
    how='left'
)

# =============================================================
# SECTION 4: CALCULATE RETURNS TO HOMELESSNESS (180 days)
# =============================================================
# This is the most complex and most important HUD metric.
# Question: Of the clients who exited to PERMANENT housing,
# how many returned to the system within 180 days?
#
# Step-by-step logic:
# 1. Filter every exit with a "Permanent" destination
# 2. For each of those clients, look for a NEW EntryDate
#    that happened after that permanent exit
# 3. Calculate the number of days between the exit and the return
# 4. Count how many returned in <= 180 days

# Step 1: Get every permanent exit
# NOTE ON NAMING: this counts EVERY permanent exit a client ever had
# (not just their most recent one), which is a different — and larger —
# population than "PermanentExits" in Table 1 (766), which only looks at
# each client's MOST RECENT exit. Named "AllTime" here on purpose so the
# two are never confused with each other.
all_time_permanent_exits = exited[exited['ExitDestinationCategory'] == 'Permanent'][
    ['ClientID', 'ExitDate']
].rename(columns={'ExitDate': 'PermanentExitDate'})

# Step 2: Cross-reference with ALL entry dates in the system
# (we're looking for whether that client came back later)
all_entries = enrollments[['ClientID', 'EntryDate']]
returns = all_time_permanent_exits.merge(all_entries, on='ClientID', how='left')

# Step 3: We only care about re-entries AFTER the permanent exit
returns = returns[returns['EntryDate'] > returns['PermanentExitDate']]

# Step 4: Calculate days until the return
returns['DaysToReturn'] = (
    returns['EntryDate'] - returns['PermanentExitDate']
).dt.days

# Step 5: Keep only the ones who returned within 180 days
returns_180 = returns[returns['DaysToReturn'] <= 180]

# Count unique clients (a client can appear more than once)
n_returned         = returns_180['ClientID'].nunique()
n_all_time_perm_exits = all_time_permanent_exits['ClientID'].nunique()
return_rate         = round(n_returned / n_all_time_perm_exits * 100, 1)

print(f"✅ Returns to Homelessness (180 days):")
print(f"   Clients with a permanent exit (all-time): {n_all_time_perm_exits:,}")
print(f"   Returned within ≤180 days:                {n_returned:,}")
print(f"   Return rate:                               {return_rate}%")
print()

# =============================================================
# SECTION 5: CALCULATE UTILIZATION BY PROJECT
# =============================================================
# Utilization = active clients / bed capacity
# A value >100% is a data-quality signal:
# it can indicate enrollments missing an exit date

active_by_project = active.groupby('ProjectID').size().reset_index(
    name='ActiveClients'
)

utilization = projects.merge(active_by_project, on='ProjectID', how='left')
utilization['ActiveClients']   = utilization['ActiveClients'].fillna(0).astype(int)
utilization['UtilizationRate'] = (
    utilization['ActiveClients'] / utilization['BedCapacity'] * 100
).round(1)
utilization['UtilizationFlag'] = utilization['UtilizationRate'].apply(
    lambda x: 'Over Capacity ⚠️' if x > 100 else 'Normal ✅'
)

# =============================================================
# SECTION 6: BUILD THE 6 TABLES FOR GOOGLE SHEETS
# =============================================================

# --- TABLE 1: System KPIs ---
# One row per metric — easy to connect each column to its own
# Scorecard in Looker Studio.
#
# IMPORTANT — consistency fix:
# PermanentExitRate_Pct and ReturnRate_180Day_Pct must be built on
# the SAME unit of analysis (unique clients), not one on exit events
# and the other on unique clients, or the two KPIs on the Overview
# page are not actually comparable to each other.
#
# For "Permanent Exit Rate" we use each client's MOST RECENT exit
# only (not "did this client EVER have a permanent exit?", which
# inflates the result because the same client can have several
# exits with different destinations over time).

total_exits = len(exited)  # event-level count, kept for context only

latest_exit_per_client = exited.sort_values('ExitDate').groupby('ClientID').tail(1)
total_exited_clients   = latest_exit_per_client['ClientID'].nunique()
perm_exits_n            = (latest_exit_per_client['ExitDestinationCategory'] == 'Permanent').sum()
perm_rate               = round(perm_exits_n / total_exited_clients * 100, 1)

# WIDE FORMAT: one column per metric, a single row.
# This lets Looker Studio connect each column to its own Scorecard
# without summing values. Each column = one independent KPI.
sheet_kpis = pd.DataFrame([{
    'TotalClients':          len(clients),
    'ActiveEnrollments':     len(active),
    'TotalBedCapacity':      int(projects['BedCapacity'].sum()),
    'TotalExits':            total_exits,            # event-level (context only)
    'UniqueClientsExited':   total_exited_clients,   # shared base for the two rates below
    'PermanentExits':        int(perm_exits_n),
    'PermanentExitRate_Pct': perm_rate,              # basis: unique client, most recent exit
    'ClientsWhoReturned':    n_returned,
    'ReturnRate_180Day_Pct': return_rate,             # basis: unique client with a permanent exit
}])

print("✅ Table 1 (KPIs) ready:")
print(sheet_kpis.to_string(index=False))
print()

# --- TABLE 2: Monthly entries ---
# Group by EntryDate month to see the trend across the system

enrollments['EntryMonth'] = enrollments['EntryDate'].dt.to_period('M')
monthly = (
    enrollments
    .groupby('EntryMonth')
    .size()
    .reset_index(name='NewEnrollments')
)
monthly['EntryMonth'] = monthly['EntryMonth'].astype(str)

# Keep only months with meaningful data (>50 entries)
# The most recent months have incomplete data — flag them
monthly = monthly[monthly['NewEnrollments'] > 50].copy()
monthly['DataQualityFlag'] = monthly['NewEnrollments'].apply(
    lambda x: 'Incomplete - verify before reporting' if x < 150 else 'Complete'
)

sheet_monthly = monthly.copy()

print("✅ Table 2 (Monthly Entries) ready:")
print(sheet_monthly.to_string(index=False))
print()

# --- TABLE 3: Exit Destination distribution ---
# How many exits happened for each destination category.
# NOTE: this table is intentionally event-level (not unique-client),
# because its purpose is different from Table 1 — it shows the
# distribution of ALL exit events across the system, not a rate
# meant to be compared side-by-side against the Return Rate KPI.

exit_counts = exited['ExitDestinationCategory'].value_counts().reset_index()
exit_counts.columns = ['ExitDestinationCategory', 'Count']
exit_counts['Percentage'] = (exit_counts['Count'] / total_exits * 100).round(1)
exit_counts['SortOrder'] = range(1, len(exit_counts) + 1)

sheet_exit_destinations = exit_counts.copy()

print("✅ Table 3 (Exit Destinations) ready:")
print(sheet_exit_destinations.to_string(index=False))
print()

# --- TABLE 4: Provider performance ---
# For each provider: total exits, permanent exits, rate, average LOS

provider_perf = (
    exited
    .groupby('Provider')
    .agg(
        TotalExits=('ExitDestinationCategory', 'count'),
        PermanentExits=('ExitDestinationCategory', lambda x: (x == 'Permanent').sum()),
        AvgLOS_Days=('LOS_Days', 'mean')
    )
    .reset_index()
)
provider_perf['PermanentRate_Pct'] = (
    provider_perf['PermanentExits'] / provider_perf['TotalExits'] * 100
).round(1)
provider_perf['AvgLOS_Days'] = provider_perf['AvgLOS_Days'].round(0).astype(int)

# Sort from best to worst permanent-exit rate
provider_perf = provider_perf.sort_values('PermanentRate_Pct', ascending=False)

# Flag performance relative to the system-wide average
# (uses the event-level system rate, since this table is event-level too)
system_perm_rate_event_level = round(
    exited[exited['ExitDestinationCategory'] == 'Permanent'].shape[0] / total_exits * 100, 1
)
provider_perf['PerformanceVsSystem'] = provider_perf['PermanentRate_Pct'].apply(
    lambda x: 'Above Average ✅' if x > system_perm_rate_event_level else 'Below Average ⚠️'
)

sheet_provider_performance = provider_perf.copy()

print("✅ Table 4 (Provider Performance) ready:")
print(sheet_provider_performance.to_string(index=False))
print()

# --- TABLE 5: Length of Stay by project type ---
# Average days enrolled by program type (ES, TH, PH, PSH, SO)

los_by_type = (
    exited
    .groupby('ProjectTypeDesc')
    .agg(
        AvgLOS_Days=('LOS_Days', 'mean'),
        MedianLOS_Days=('LOS_Days', 'median'),
        TotalExits=('LOS_Days', 'count')
    )
    .reset_index()
)
los_by_type['AvgLOS_Days']    = los_by_type['AvgLOS_Days'].round(1)
los_by_type['MedianLOS_Days'] = los_by_type['MedianLOS_Days'].round(1)
los_by_type = los_by_type.sort_values('AvgLOS_Days')

sheet_los_by_type = los_by_type.copy()

print("✅ Table 5 (LOS by Project Type) ready:")
print(sheet_los_by_type.to_string(index=False))
print()

# --- TABLE 6 (bonus): Utilization by project ---
sheet_utilization = utilization[[
    'ProjectName', 'ProjectTypeDesc', 'Provider',
    'BedCapacity', 'ActiveClients', 'UtilizationRate', 'UtilizationFlag'
]].copy()

print("✅ Table 6 (Utilization) ready:")
print(sheet_utilization.to_string(index=False))
print()

# =============================================================
# SECTION 7: EXPORT TO CSV
# =============================================================
# Create an 'outputs' folder and save each table

os.makedirs('outputs', exist_ok=True)

sheet_kpis.to_csv('outputs/sheet_kpis.csv', index=False)
sheet_monthly.to_csv('outputs/sheet_monthly_entries.csv', index=False)
sheet_exit_destinations.to_csv('outputs/sheet_exit_destinations.csv', index=False)
sheet_provider_performance.to_csv('outputs/sheet_provider_performance.csv', index=False)
sheet_los_by_type.to_csv('outputs/sheet_los_by_type.csv', index=False)
sheet_utilization.to_csv('outputs/sheet_utilization.csv', index=False)

print("=" * 60)
print("✅ EXPORT COMPLETE")
print("   6 files saved to the 'outputs/' folder:")
print("   1. sheet_kpis.csv")
print("   2. sheet_monthly_entries.csv")
print("   3. sheet_exit_destinations.csv")
print("   4. sheet_provider_performance.csv")
print("   5. sheet_los_by_type.csv")
print("   6. sheet_utilization.csv")
print()
print("NEXT STEP: Load these 6 CSVs into Google Sheets")
print("(one CSV per tab, exact names, no spaces)")
