"""
grant reporting analysis
combines requests (grants) and requirements (reports) data for exploration
"""

import pandas as pd
import os
import re
from datetime import datetime
from glob import glob

# create outputs directory if it doesn't exist
os.makedirs('outputs', exist_ok=True)

# find the data files using pattern matching
requests_files = glob('*requests*.csv')
requirements_files = glob('*requirements*.csv')

if not requests_files:
    raise FileNotFoundError("cannot find requests csv file. please ensure it's in the same directory as this script.")
if not requirements_files:
    raise FileNotFoundError("cannot find requirements csv file. please ensure it's in the same directory as this script.")

requests_file = requests_files[0]
requirements_file = requirements_files[0]

print(f"found requests file: {requests_file}")
print(f"found requirements file: {requirements_file}")

# load the data
requests_df = pd.read_csv(requests_file, encoding='utf-8', encoding_errors='replace')
requirements_df = pd.read_csv(requirements_file, encoding='utf-8', encoding_errors='replace')

print(f"loaded {len(requests_df):,} grant requests")
print(f"loaded {len(requirements_df):,} requirements (reports)")

# filter to 2023, 2024, and 2025 based on President Approval/Award Date
print("\nfiltering to grants from 2023, 2024, and 2025...")
if 'President Approval/Award Date' in requests_df.columns:
    # convert date column to datetime
    requests_df['President Approval/Award Date'] = pd.to_datetime(
        requests_df['President Approval/Award Date'],
        errors='coerce'
    )

    # filter to 2023-2025
    requests_df = requests_df[
        requests_df['President Approval/Award Date'].dt.year.isin([2023, 2024, 2025])
    ].copy()

    print(f"filtered to {len(requests_df):,} grants approved/awarded in 2023-2025")
else:
    print("warning: 'President Approval/Award Date' column not found - using all grants")

# basic info about the datasets
print("requests dataset info:")
print(f"columns: {list(requests_df.columns)}")
print(f"\nfirst few rows:")
print(requests_df.head(3))

print("requirements dataset info:")
print(f"columns: {list(requirements_df.columns)}")
print(f"\nfirst few rows:")
print(requirements_df.head(3))

# identify the join key
join_key = 'Request: Reference Number'
print(f"joining on: {join_key}")

# check for join key in both datasets
print(f"unique requests in requests_df: {requests_df[join_key].nunique():,}")
print(f"unique requests in requirements_df: {requirements_df[join_key].nunique():,}")

# perform the join
print("\nperforming left join (keeping all requests)...")
combined_df = requests_df.merge(
    requirements_df,
    on=join_key,
    how='left',
    suffixes=('_request', '_requirement')
)

print(f"combined dataset has {len(combined_df):,} rows")
print(f"this represents {combined_df[join_key].nunique():,} unique grants")

# data transformations
print("\napplying data transformations...")

# extract year from President Approval/Award Date
if 'President Approval/Award Date' in combined_df.columns:
    combined_df['Approval Year'] = combined_df['President Approval/Award Date'].dt.year
    print("  - extracted approval year")

# calculate project duration in days
if 'Project Start Date' in combined_df.columns and 'Project End Date' in combined_df.columns:
    # convert to datetime
    combined_df['Project Start Date'] = pd.to_datetime(
        combined_df['Project Start Date'],
        errors='coerce'
    )
    combined_df['Project End Date'] = pd.to_datetime(
        combined_df['Project End Date'],
        errors='coerce'
    )

    # calculate duration in days
    combined_df['Project Duration (Days)'] = (
        combined_df['Project End Date'] - combined_df['Project Start Date']
    ).dt.days

    print("  - calculated project duration in days")

# clean requirement name from html
if 'Requirement Name' in combined_df.columns:
    # extract text between > and </a> tags
    combined_df['Requirement Name'] = combined_df['Requirement Name'].apply(
        lambda x: re.search(r'>([^<]+)</a>', str(x)).group(1) if pd.notna(x) and re.search(r'>([^<]+)</a>', str(x)) else x
    )
    print("  - cleaned requirement name from html")

# remove duplicate Stage column (Stage.1)
if 'Stage.1' in combined_df.columns:
    combined_df = combined_df.drop(columns=['Stage.1'])
    print("  - removed duplicate stage column")

# reorder columns to specified order
desired_columns = [
    'Request: Reference Number',
    'Request: ID',
    'Top Level Primary Program',
    'Primary Strategy',
    'Organization: Organization Name',
    'Grant Type',
    'Request Type',
    'Type of Support',
    'Expenditure Responsibility',
    'President Approval/Award Date',
    'Approval Year',
    'Project Start Date',
    'Project End Date',
    'Project Duration (Days)',
    'Project Title',
    'Amount',
    'Stage',
    'PA_request',
    'PO_request',
    'GO_request',
    'PA_requirement',
    'PO_requirement',
    'GO_requirement',
    'PD',
    'Requirement Name',
    'Requirement: Owner Role',
    'Current Owner Role',
    'Status',
    'Is Final Report?',
    'Waive',
    'Reason for Waiving Requirement',
    'Due Date',
    'Submitted Date',
    'Days Overdue',
    'Due Date Expired',
    'Days Due',
    'Submitted By',
    'Closed Date',
    'Closed By',
    'GO Approved',
    'Comms',
    'CO Review',
    'CO Review Updated By',
    'Reporting Period - Start Date',
    'Reporting Period - End Date',
    'Is Proposal Reviewed?',
    'Grant Report Review Rejected',
    'Legal',
    'Legal Approved Date',
    'Legal Report Review',
    'Legal Report Approved',
    'Legal Review Status',
    'Number of Consultant Reviews',
    'OE',
    'OE-PO Report Review',
    'PO Approved',
    'Type',
    'Requirement: Requirement Number'
]

# only include columns that exist in the dataframe
existing_columns = [col for col in desired_columns if col in combined_df.columns]
# add any remaining columns that weren't in the desired list
remaining_columns = [col for col in combined_df.columns if col not in existing_columns]
final_column_order = existing_columns + remaining_columns

combined_df = combined_df[final_column_order]
print(f"  - reordered columns ({len(existing_columns)} specified, {len(remaining_columns)} additional)")

# save the combined dataset
output_file = 'outputs/combined_grants_and_requirements.csv'
combined_df.to_csv(output_file, index=False)
print(f"\nsaved combined dataset to: {output_file}")

# create a summary
print("summary statistics:")

# reports per grant
reports_per_grant = combined_df.groupby(join_key).size()
print(f"\nreports per grant:")
print(f"  mean: {reports_per_grant.mean():.2f}")
print(f"  median: {reports_per_grant.median():.0f}")
print(f"  min: {reports_per_grant.min():.0f}")
print(f"  max: {reports_per_grant.max():.0f}")

# project duration statistics
if 'Project Duration (Days)' in combined_df.columns:
    duration_stats = combined_df['Project Duration (Days)'].dropna()
    if len(duration_stats) > 0:
        print(f"\nproject duration (days):")
        print(f"  mean: {duration_stats.mean():.0f}")
        print(f"  median: {duration_stats.median():.0f}")
        print(f"  min: {duration_stats.min():.0f}")
        print(f"  max: {duration_stats.max():.0f}")

# report status breakdown
if 'Status' in combined_df.columns:
    print(f"\nreport status breakdown:")
    status_counts = combined_df['Status'].value_counts()
    for status, count in status_counts.items():
        pct = (count / len(combined_df)) * 100
        print(f"  {status}: {count:,} ({pct:.1f}%)")

# final report status
if 'Is Final Report?' in combined_df.columns:
    final_report_counts = combined_df['Is Final Report?'].value_counts()
    print(f"\nfinal report breakdown:")
    for val, count in final_report_counts.items():
        pct = (count / len(combined_df)) * 100
        print(f"  {val}: {count:,} ({pct:.1f}%)")

# save summary stats
summary_stats = {
    'total_grants': requests_df[join_key].nunique(),
    'total_requirements': len(requirements_df),
    'total_combined_rows': len(combined_df),
    'avg_reports_per_grant': reports_per_grant.mean(),
    'median_reports_per_grant': reports_per_grant.median(),
    'generated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
}

summary_df = pd.DataFrame([summary_stats])
summary_df.to_csv('outputs/summary_stats.csv', index=False)
print(f"\nsaved summary statistics to: outputs/summary_stats.csv")