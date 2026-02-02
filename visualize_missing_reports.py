"""
visualize missing reports by program
creates a grouped bar chart showing percentage of missing and waived reports by type for each program
"""

import pandas as pd
import plotly.graph_objects as go
import os

# create outputs directory if it doesn't exist
os.makedirs('outputs', exist_ok=True)

print("loading data...")
grants_df = pd.read_csv('outputs/grants_missing_requirements.csv', encoding='utf-8', encoding_errors='replace')
combined_df = pd.read_csv('outputs/combined_grants_and_requirements.csv', encoding='utf-8', encoding_errors='replace')

print(f"loaded {len(grants_df):,} unique grants")
print(f"loaded {len(combined_df):,} combined grant-requirement rows")

# for each grant, determine if it has waived interim or final reports
print("\nidentifying waived reports...")

# get waived requirements by grant
waived_requirements = combined_df[combined_df['Status'] == 'Waived'].groupby('Request: Reference Number')['Requirement Name'].apply(
    lambda x: set(x.dropna())
).to_dict()

# helper function to check if a requirement is waived
def has_waived_requirement(ref_num, requirement_patterns):
    """
    check if a grant has any waived requirement matching the given patterns
    """
    if ref_num not in waived_requirements:
        return False

    reqs = waived_requirements[ref_num]
    for req in reqs:
        for pattern in requirement_patterns:
            if pattern.lower() in str(req).lower():
                return True
    return False

# add waived flags to grants_df
grants_df['Waived Interim Report'] = grants_df['Request: Reference Number'].apply(
    lambda x: has_waived_requirement(x, ['interim', 'progress'])
)
grants_df['Waived Final Report'] = grants_df['Request: Reference Number'].apply(
    lambda x: has_waived_requirement(x, ['final'])
)

print(f"  grants with waived interim reports: {grants_df['Waived Interim Report'].sum():,}")
print(f"  grants with waived final reports: {grants_df['Waived Final Report'].sum():,}")

# for each program, calculate percentages
print("\ncalculating missing and waived report percentages by program...")

def calculate_report_percentages(group):
    """
    calculate percentage of grants missing or waived for each report type
    out of grants that should have that report type
    """
    results = {}

    # interim reports: count grants where type of support qualifies AND duration > 18 months
    interim_eligible = group[
        (group['Type of Support'].isin(['General Support/Organization', 'General Support/Program', 'Project'])) &
        (group['Project Duration (Days)'] > 547.5)
    ]
    if len(interim_eligible) > 0:
        results['Interim Missing %'] = (interim_eligible['Missing Interim Report'].sum() / len(interim_eligible)) * 100
        results['Interim Waived %'] = (interim_eligible['Waived Interim Report'].sum() / len(interim_eligible)) * 100
        results['Interim Eligible'] = len(interim_eligible)
    else:
        results['Interim Missing %'] = 0
        results['Interim Waived %'] = 0
        results['Interim Eligible'] = 0

    # final reports: count grants where type of support qualifies
    final_eligible = group[
        group['Type of Support'].isin(['General Support/Organization', 'General Support/Program', 'Project'])
    ]
    if len(final_eligible) > 0:
        results['Final Missing %'] = (final_eligible['Missing Final Report'].sum() / len(final_eligible)) * 100
        results['Final Waived %'] = (final_eligible['Waived Final Report'].sum() / len(final_eligible)) * 100
        results['Final Eligible'] = len(final_eligible)
    else:
        results['Final Missing %'] = 0
        results['Final Waived %'] = 0
        results['Final Eligible'] = 0

    return pd.Series(results)

# group by program and calculate percentages
program_percentages = grants_df.groupby('Top Level Primary Program').apply(calculate_report_percentages).reset_index()

# sort by total missing + waived percentage
program_percentages['Total Issue %'] = (
    program_percentages['Interim Missing %'] + program_percentages['Interim Waived %'] +
    program_percentages['Final Missing %'] + program_percentages['Final Waived %']
) / 2  # divide by 2 to get average across both report types
program_percentages = program_percentages.sort_values('Total Issue %', ascending=False)

print("\nmissing and waived report percentages by program:")
print(program_percentages)

# create stacked grouped bar chart
print("\ncreating stacked grouped bar chart...")

fig = go.Figure()

# interim reports - missing (bottom of stack)
fig.add_trace(go.Bar(
    name='Interim Missing',
    x=program_percentages['Top Level Primary Program'],
    y=program_percentages['Interim Missing %'],
    marker_color='#ff7f0e',  # orange
    legendgroup='interim',
    offsetgroup=0,
    customdata=program_percentages[['Interim Missing %', 'Interim Waived %', 'Interim Eligible']],
    hovertemplate='<b>Interim Reports</b><br>Missing: %{customdata[0]:.1f}%<br>Waived: %{customdata[1]:.1f}%<br>Total: %{customdata[2]:.0f} eligible<extra></extra>'
))

# interim reports - waived (top of stack)
fig.add_trace(go.Bar(
    name='Interim Waived',
    x=program_percentages['Top Level Primary Program'],
    y=program_percentages['Interim Waived %'],
    marker_color='#ffbb78',  # light orange
    legendgroup='interim',
    offsetgroup=0,
    base=program_percentages['Interim Missing %'],
    customdata=program_percentages[['Interim Missing %', 'Interim Waived %', 'Interim Eligible']],
    hovertemplate='<b>Interim Reports</b><br>Missing: %{customdata[0]:.1f}%<br>Waived: %{customdata[1]:.1f}%<br>Total: %{customdata[2]:.0f} eligible<extra></extra>'
))

# final reports - missing (bottom of stack)
fig.add_trace(go.Bar(
    name='Final Missing',
    x=program_percentages['Top Level Primary Program'],
    y=program_percentages['Final Missing %'],
    marker_color='#1f77b4',  # blue
    legendgroup='final',
    offsetgroup=1,
    customdata=program_percentages[['Final Missing %', 'Final Waived %', 'Final Eligible']],
    hovertemplate='<b>Final Reports</b><br>Missing: %{customdata[0]:.1f}%<br>Waived: %{customdata[1]:.1f}%<br>Total: %{customdata[2]:.0f} eligible<extra></extra>'
))

# final reports - waived (top of stack)
fig.add_trace(go.Bar(
    name='Final Waived',
    x=program_percentages['Top Level Primary Program'],
    y=program_percentages['Final Waived %'],
    marker_color='#aec7e8',  # light blue
    legendgroup='final',
    offsetgroup=1,
    base=program_percentages['Final Missing %'],
    customdata=program_percentages[['Final Missing %', 'Final Waived %', 'Final Eligible']],
    hovertemplate='<b>Final Reports</b><br>Missing: %{customdata[0]:.1f}%<br>Waived: %{customdata[1]:.1f}%<br>Total: %{customdata[2]:.0f} eligible<extra></extra>'
))

# update layout
fig.update_layout(
    title={
        'text': 'percentage of missing and waived reports by program',
        'x': 0.5,
        'xanchor': 'center',
        'font': {'size': 18}
    },
    xaxis_title='program',
    yaxis_title='percentage (%)',
    barmode='group',
    yaxis=dict(range=[0, 105]),
    height=600,
    margin=dict(b=150),
    xaxis_tickangle=-45,
    legend=dict(
        orientation='v',
        yanchor='top',
        y=1,
        xanchor='left',
        x=1.02
    )
)

# save as html
output_file = 'outputs/missing_and_waived_reports_by_program.html'
fig.write_html(output_file)
print(f"saved chart to: {output_file}")

# also save the data table
program_percentages.to_csv('outputs/missing_and_waived_percentages_by_program.csv', index=False)
print(f"saved data table to: outputs/missing_and_waived_percentages_by_program.csv")

# print summary statistics
print("\n" + "="*60)
print("summary statistics:")
print("="*60)
for _, row in program_percentages.iterrows():
    program = row['Top Level Primary Program']
    print(f"\n{program}:")
    print(f"  interim reports (n={int(row['Interim Eligible'])}): {row['Interim Missing %']:.1f}% missing, {row['Interim Waived %']:.1f}% waived")
    print(f"  final reports (n={int(row['Final Eligible'])}): {row['Final Missing %']:.1f}% missing, {row['Final Waived %']:.1f}% waived")

print("\nvisualization complete!")