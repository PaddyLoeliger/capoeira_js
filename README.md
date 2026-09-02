# Cogito CSV conversion

This project contains the script `cogito_js_conversion.py`, which reads a source CSV, validates and normalizes the data, and produces cleaned output files.

## What the script does

The script:

- reads a CSV file with `;` as separator
- checks that the required columns are present
- validates AVS numbers
- transforms fields such as sex, country, language, address, and birthdate
- separates valid rows from rejected rows
- writes:
  - a final cleaned CSV file
  - a reject CSV file with invalid rows and error codes

## Project file locations

- Python script: `/home/patri/data-engineering/capoeira_js/cogito_js_conversion.py`
- Virtual environment: `/home/patri/data-engineering/capoeira_js/.venv`
- Source CSV input: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/JS 2026.csv`
- Final output CSV: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août final.csv`
- Reject CSV: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août reject.csv`

## 1) Create the virtual environment

From the project folder:

```bash
cd /home/patri/data-engineering/capoeira_js
python3 -m venv .venv
```

## 2) Activate the environment

On Linux/macOS:

```bash
source .venv/bin/activate
```

## 3) Run the script

```bash
python cogito_js_conversion.py
```

The script uses the paths defined at the top of the file:

```python
input_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/JS 2026.csv"
output_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août final.csv"
reject_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août reject.csv"
```

If your local files are in another folder, update these values before running the script.

## 4) Deactivate the environment

```bash
deactivate
```

## Notes

- No external packages are required for this script; it uses Python standard library modules only.
- The script expects CSV files with semicolon-separated values (`;`).
- Invalid or incomplete records are written to the reject file instead of the final output.
