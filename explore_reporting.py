"""
grant reporting exploration queries
sample analyses you can run on the combined dataset
"""

import pandas as pd
import os

# load the combined dataset
print("loading combined dataset...")
df = pd.read_csv('outputs/combined_grants_and_requirements.csv', encoding='utf-8', encoding_errors='replace')
print(f"loaded {len(df):,} rows representing {df['Request: Reference Number'].nunique():,} unique grants\n")

# create outputs directory if needed
os.makedirs('outputs', exist_ok=True)


# example 1: overdue reports analysis
print("example 1: analyzing overdue reports")

if 'Days Overdue' in df.columns and 'Status' in df.columns:
    # filter to overdue reports
    overdue = df[df['Days Overdue'] > 0].copy()

    if len(overdue) > 0:
        print(f"\ntotal overdue reports: {len(overdue):,}")
        print(f"grants with overdue reports: {overdue['Request: Reference Number'].nunique():,}")
        print(f"\naverage days overdue: {overdue['Days Overdue'].mean():.1f}")
        print(f"median days overdue: {overdue['Days Overdue'].median():.0f}")
        print(f"maximum days overdue: {overdue['Days Overdue'].max():.0f}")

        # save overdue reports
        overdue.to_csv('outputs/overdue_reports.csv', index=False)
        print(f"\nsaved overdue reports to: outputs/overdue_reports.csv")
    else:
        print("\nno overdue reports found")

# example 2: reporting by program
print("example 2: reporting patterns by program")

if 'Top Level Primary Program' in df.columns:
    program_summary = df.groupby('Top Level Primary Program').agg({
        'Request: Reference Number': 'nunique',
        'Requirement: Requirement Number': 'count',
        'Status': lambda x: (x == 'Completed').sum() / len(x) * 100 if len(x) > 0 else 0
    }).round(1)

    program_summary.columns = ['unique_grants', 'total_requirements', 'pct_completed']
    program_summary = program_summary.sort_values('total_requirements', ascending=False)

    print("\nreporting by program:")
    print(program_summary)

    program_summary.to_csv('outputs/program_summary.csv')
    print(f"\nsaved program summary to: outputs/program_summary.csv")


# example 3: final reports status
print("example 3: final reports status")

if 'Is Final Report?' in df.columns:
    final_reports = df[df['Is Final Report?'] == '1'].copy()

    if len(final_reports) > 0:
        print(f"\ntotal final reports: {len(final_reports):,}")
        print(f"grants with final reports: {final_reports['Request: Reference Number'].nunique():,}")

        if 'Status' in final_reports.columns:
            print("\nfinal report status breakdown:")
            status_counts = final_reports['Status'].value_counts()
            for status, count in status_counts.items():
                pct = (count / len(final_reports)) * 100
                print(f"  {status}: {count:,} ({pct:.1f}%)")

        # pending final reports
        pending_final = final_reports[final_reports['Status'] == 'Pending']
        if len(pending_final) > 0:
            pending_final.to_csv('outputs/pending_final_reports.csv', index=False)
            print(f"\nsaved {len(pending_final):,} pending final reports to: outputs/pending_final_reports.csv")


# example 4: grants without any requirements
print("example 4: grants without requirements")


# identify grants with no requirement records
grants_with_reqs = df[df['Requirement: Requirement Number'].notna()]['Request: Reference Number'].unique()
all_grants = df['Request: Reference Number'].unique()
grants_without_reqs = set(all_grants) - set(grants_with_reqs)

print(f"\ngrants without requirements: {len(grants_without_reqs):,}")
print(f"percentage of grants: {len(grants_without_reqs) / len(all_grants) * 100:.1f}%")

if len(grants_without_reqs) > 0:
    no_reqs_df = df[df['Request: Reference Number'].isin(grants_without_reqs)].drop_duplicates(
        'Request: Reference Number')
    no_reqs_df.to_csv('outputs/grants_without_requirements.csv', index=False)
    print(f"saved to: outputs/grants_without_requirements.csv")


# example 5: review workflow analysis
print("example 5: review workflow patterns")

review_cols = ['CO Review', 'Legal Report Review', 'OE-PO Report Review', 'PO Approved']
present_review_cols = [col for col in review_cols if col in df.columns]

if present_review_cols:
    print(f"\nanalyzing {len(present_review_cols)} review steps:")
    for col in present_review_cols:
        approved = df[col] == '1'
        total = df[col].notna()
        if total.sum() > 0:
            pct = (approved.sum() / total.sum()) * 100
            print(f"  {col}: {approved.sum():,}/{total.sum():,} ({pct:.1f}%)")