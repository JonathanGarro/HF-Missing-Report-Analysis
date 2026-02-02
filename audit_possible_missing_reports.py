"""
missing reports analysis
identifies grants that are missing expected reporting requirements
based on grant characteristics (type of support, term length, expenditure responsibility)
"""

import pandas as pd
import os
from datetime import datetime

# create outputs directory if it doesn't exist
os.makedirs('outputs', exist_ok=True)

# load the combined data
print("loading combined grants and requirements data...")
combined_df = pd.read_csv('outputs/combined_grants_and_requirements.csv', encoding='utf-8', encoding_errors='replace')

print(f"loaded {len(combined_df):,} rows representing {combined_df['Request: Reference Number'].nunique():,} unique grants")

# filter out declined and pending grants
print("\nfiltering out declined and pending grants...")
initial_grants = combined_df['Request: Reference Number'].nunique()

if 'Stage' in combined_df.columns:
    combined_df = combined_df[~combined_df['Stage'].isin(['Declined', 'Pending'])].copy()
    filtered_grants = combined_df['Request: Reference Number'].nunique()
    print(f"  removed {initial_grants - filtered_grants:,} grants with stage = declined or pending")
    print(f"  {filtered_grants:,} grants remaining")
else:
    print("  warning: 'Stage' column not found - skipping filter")

# get unique grants for analysis
print("\nextracting unique grant records...")
grant_cols = [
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
    'Stage'
]

# only include columns that exist
grant_cols = [col for col in grant_cols if col in combined_df.columns]

# get unique grants (one row per grant)
grants_df = combined_df[grant_cols].drop_duplicates(subset=['Request: Reference Number']).copy()
print(f"analyzing {len(grants_df):,} unique grants")

# for each grant, get the list of requirement names that exist
print("\ncataloguing existing requirements for each grant...")
existing_requirements = combined_df.groupby('Request: Reference Number')['Requirement Name'].apply(
    lambda x: set(x.dropna())
).to_dict()

# define helper function to check if a requirement exists
def has_requirement(ref_num, requirement_patterns):
    """
    check if a grant has any requirement matching the given patterns
    requirement_patterns: list of strings to search for in requirement names
    """
    if ref_num not in existing_requirements:
        return False

    reqs = existing_requirements[ref_num]
    for req in reqs:
        for pattern in requirement_patterns:
            if pattern.lower() in str(req).lower():
                return True
    return False

# initialize flags
grants_df['Missing Interim Report'] = False
grants_df['Missing Final Report'] = False
grants_df['Missing Interim Fiscal Year Report'] = False
grants_df['Missing Final Fiscal Year Report'] = False

# counter for analysis
missing_counts = {
    'interim': 0,
    'final': 0,
    'interim_fy': 0,
    'final_fy': 0
}

for idx, grant in grants_df.iterrows():
    ref_num = grant['Request: Reference Number']
    type_of_support = grant.get('Type of Support', '')
    duration_days = grant.get('Project Duration (Days)', 0)
    exp_responsibility = grant.get('Expenditure Responsibility', 0)

    # convert expenditure responsibility to boolean
    is_exp_resp = exp_responsibility == 1 or exp_responsibility == '1' or exp_responsibility == True

    # check for interim reports
    # required if: Type of Support = General Support/Organization, General Support/Program, or Project
    # AND term > 18 months (547.5 days)
    if pd.notna(type_of_support) and pd.notna(duration_days):
        if type_of_support in ['General Support/Organization', 'General Support/Program', 'Project']:
            if duration_days > 547.5:  # 18 months * 30.42 days/month
                # check if interim report exists
                if not has_requirement(ref_num, ['interim', 'progress']):
                    grants_df.loc[idx, 'Missing Interim Report'] = True
                    missing_counts['interim'] += 1

    # check for final reports
    # required if: Type of Support = General Support/Organization, General Support/Program, or Project
    if pd.notna(type_of_support):
        if type_of_support in ['General Support/Organization', 'General Support/Program', 'Project']:
            # check if final report exists
            if not has_requirement(ref_num, ['final']):
                grants_df.loc[idx, 'Missing Final Report'] = True
                missing_counts['final'] += 1

    # check for interim fiscal year reports
    # required if: Expenditure Responsibility = true AND term > 12 months (365 days)
    if is_exp_resp and pd.notna(duration_days):
        if duration_days > 365:
            # check if interim fiscal year report exists
            if not has_requirement(ref_num, ['interim fiscal', 'interim fy']):
                grants_df.loc[idx, 'Missing Interim Fiscal Year Report'] = True
                missing_counts['interim_fy'] += 1

    # check for final fiscal year reports
    # required if: Expenditure Responsibility = true
    if is_exp_resp:
        # check if final fiscal year report exists
        if not has_requirement(ref_num, ['final fiscal', 'final fy']):
            grants_df.loc[idx, 'Missing Final Fiscal Year Report'] = True
            missing_counts['final_fy'] += 1

# create overall missing any requirement flag
print("\ncreating 'Missing Any Requirement' column...")
grants_df['Missing Any Requirement'] = (
    grants_df['Missing Interim Report'] |
    grants_df['Missing Final Report'] |
    grants_df['Missing Interim Fiscal Year Report'] |
    grants_df['Missing Final Fiscal Year Report']
)

# print summary
print("missing requirements summary:")
print(f"grants missing interim reports: {missing_counts['interim']:,}")
print(f"grants missing final reports: {missing_counts['final']:,}")
print(f"grants missing interim fiscal year reports: {missing_counts['interim_fy']:,}")
print(f"grants missing final fiscal year reports: {missing_counts['final_fy']:,}")

# calculate totals
total_missing = sum(missing_counts.values())
grants_with_missing = grants_df['Missing Any Requirement'].sum()

print(f"\ntotal missing requirements: {total_missing:,}")
print(f"grants with at least one missing requirement: {grants_with_missing:,}")
print(f"percentage of grants with missing requirements: {(grants_with_missing/len(grants_df)*100):.1f}%")

# save the results
output_file = 'outputs/grants_missing_requirements.csv'
grants_df.to_csv(output_file, index=False)
print(f"\nsaved analysis to: {output_file}")

# create a summary breakdown by program
if 'Top Level Primary Program' in grants_df.columns:
    print("missing requirements by program:")

    program_summary = grants_df[grants_df['Missing Any Requirement']].groupby('Top Level Primary Program').agg({
        'Request: Reference Number': 'count',
        'Missing Interim Report': 'sum',
        'Missing Final Report': 'sum',
        'Missing Interim Fiscal Year Report': 'sum',
        'Missing Final Fiscal Year Report': 'sum'
    }).rename(columns={'Request: Reference Number': 'Total Grants with Missing'})

    program_summary = program_summary.sort_values('Total Grants with Missing', ascending=False)

    for program, row in program_summary.iterrows():
        print(f"\n{program}:")
        print(f"  total grants with missing requirements: {int(row['Total Grants with Missing']):,}")
        print(f"  missing interim reports: {int(row['Missing Interim Report']):,}")
        print(f"  missing final reports: {int(row['Missing Final Report']):,}")
        print(f"  missing interim fy reports: {int(row['Missing Interim Fiscal Year Report']):,}")
        print(f"  missing final fy reports: {int(row['Missing Final Fiscal Year Report']):,}")

    # save program summary
    program_summary.to_csv('outputs/missing_requirements_by_program.csv')
    print(f"\nsaved program summary to: outputs/missing_requirements_by_program.csv")
