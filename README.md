# Cogito CSV conversion for Swiss youth sport import

This project prepares a CSV export from Cogito for the Swiss Confederation import process used by Jeunesse+Sport, specifically the "Importation de personnes dans la formation des jeunes" workflow.

The purpose is to take a list of children or participants extracted from Cogito, normalize and validate the fields, and generate a clean CSV that can be uploaded to the corresponding Swiss administration system.

## Context

The tool is designed for a youth sport organization that manages memberships or participant records in Cogito and must send them to the Swiss federal system managed by Jeunesse+Sport.

The import file must follow a strict structure and validation logic:

- only the required columns are kept
- names and addresses are normalized
- dates are standardized
- sex is converted to the expected format
- language codes are checked against the accepted ISO two-letter list
- invalid AVS numbers are rejected
- rows with data quality issues are separated into a reject file

This allows the final CSV to be much closer to the official import format and reduces manual correction work before upload.

## What the script does

The script:

- reads a source CSV file with `;` as separator
- checks that the required columns are present
- validates AVS numbers
- normalizes fields such as sex, country, language, address, and birthdate
- validates the mother tongue using the ISO 639 two-letter list
- writes valid records to a final CSV
- writes rejected records to a reject CSV, with error codes in a `ERRORS` column

## Repository files

- Python transformation script: `cogito_js_conversion.py`
- ISO language list generator: `get_language_ISO.py`
- JSON language lookup: `languages.json`
- Test file: `test_cogito.py`
- Virtual environment: `.venv`

## Typical project workflow

1. Export the relevant child/member data from Cogito.
2. Save it as a semicolon-separated CSV.
3. Update the file paths at the top of `cogito_js_conversion.py`.
4. Run the conversion script.
5. Review the generated reject file.
6. Upload the cleaned final file to the Jeunesse+Sport import system.

## Project file locations

The script currently points to local files such as:

- source CSV input: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/JS 2026.csv`
- final output CSV: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août final.csv`
- reject CSV: `/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/2026 août reject.csv`

Update these paths to match your environment before running the script.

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

## 4) Deactivate the environment

```bash
deactivate
```

## Notes

- No external packages are required; the script uses only the Python standard library.
- The source CSV is expected to use semicolon separators (`;`).
- The JSON file `languages.json` contains the valid 2-letter ISO language codes used for validation.
- Records that fail validation are kept in the reject file rather than being silently dropped.

## Example use case

A sports club exports all member children from Cogito, cleans the data with this project, and then uploads the resulting file to the Jeunesse+Sport platform for the Swiss youth training import.

This reduces manual spreadsheet work and ensures that the file format is consistent with the administrative import requirements.
