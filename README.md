# Grant Reporting Analysis

This repo is a collection of scripts to help us make sense of grant reporting data. It handles everything from joining raw "requests" and "requirements" exports to auditing for missing reports and analyzing patterns in waived or deleted requirements.

Essentially, we're trying to figure out:
- Which grants are missing the reports they should have?
- Why are some reporting requirements being waived or deleted?
- What do our reporting trends look like across different programs?

### Prerequisites

You'll need Python 3.8+ and `pip` installed.

### Setup

1. **Clone the repo** (or just download the scripts).
2. **Set up a virtual environment** (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### How to Run It

The scripts expect to find raw CSV exports in the root directory. Look for files with "requests" and "requirements" in their names (e.g., `requests_XYZ.csv` and `requirements_ABC.csv`).

#### 1. Data Prep
First, run the main analysis script to merge the datasets and clean things up:
```bash
python grant_reporting_analysis.py
```
This creates a combined file in `outputs/combined_grants_and_requirements.csv` that the other scripts depend on.

#### 2. Audit Missing Reports
To identify grants that *should* have reports but don't:
```bash
python audit_possible_missing_reports.py
```
This applies logic based on grant type, duration, and expenditure responsibility.

#### 3. Analyze Waivers & Deletions
To dig into why requirements are being waived or deleted (including some K-Means clustering magic):
```bash
python analyze_waivers_deletions.py
```

#### 4. Visualizations
To generate some charts and an HTML summary:
```bash
python visualize_missing_reports.py
```

#### 5. Ad-hoc Exploration
If you just want to run some quick queries or see sample stats:
```bash
python explore_reporting.py
```

### Project Structure

- `grant_reporting_analysis.py`: The "main" script. Joins data and does initial cleaning.
- `audit_possible_missing_reports.py`: Checks for missing interim/final reports.
- `analyze_waivers_deletions.py`: Data science-y look at waived requirements.
- `visualize_missing_reports.py`: Makes things pretty (PNGs and HTML).
- `explore_reporting.py`: A playground for common data questions.
- `outputs/`: Where all the processed CSVs and charts end up.
- `requirements.txt`: The Python libraries we're using (Pandas, Scikit-Learn, etc.).
