# Cogito JS CSV Conversion

A standalone Python data-processing utility for transforming a source CSV export into the format required by the target system.

The project performs:

- Schema validation
- Column selection and mapping
- Data normalization
- Business-rule validation
- Valid/rejected record separation
- Reference-data validation
- Data Quality (DQ) metrics
- Machine-readable DQ reporting

The project was also developed as a practical Python and Data Engineering exercise, with emphasis on testability, data quality, observability, and maintainable code.

---

## 1. Processing Workflow

The application follows this processing flow:

    Source CSV
        |
        v
    Schema Validation
        |
        v
    Column Selection / Mapping
        |
        v
    Field Transformation
        |
        v
    Business-Rule Validation
        |
        +------------------+
        |                  |
        v                  v
    Valid Records     Rejected Records
        |                  |
        v                  v
    final.csv          reject.csv
        |                  |
        +--------+---------+
                 |
                 v
         Data Quality Metrics
                 |
          +------+------+
          |             |
          v             v
       Console       dq.json

A source row is therefore always classified as either:

- **Valid** — written to the final output
- **Rejected** — written to the reject output with its validation errors

---

## 2. Input

The script reads a semicolon-delimited CSV using Python's standard `csv` module.

Expected source columns are defined explicitly:

    FIRST_NAME
    LAST_NAME
    SEX
    ADDRESS
    ZIP_CODE
    CITY
    COUNTRY
    NATIONALITY
    BIRTHDATE
    NO_AVS
    LANGUAGE

Before any rows are processed, the input header is validated.

If required columns are missing, processing stops with schema validation errors.

This prevents downstream transformation logic from operating on an unexpected input structure.

---

## 3. Output Schema

Source columns are mapped to the required target schema.

Examples:

| Source | Target |
|---|---|
| `LAST_NAME` | `NOM` |
| `FIRST_NAME` | `PRENOM` |
| `BIRTHDATE` | `DATE DE NAISSANCE` |
| `SEX` | `SEXE` |
| `NO_AVS` | `N° AVS` |
| `NATIONALITY` | `NATIONALITE` |
| `LANGUAGE` | `LANGUE MATERNELLE` |
| `ADDRESS` | `RUE` |
| `ZIP_CODE` | `NPA` |
| `CITY` | `LOCALITE` |
| `COUNTRY` | `PAYS` |

The final column order is explicitly defined by `FINAL_COLUMNS`, making the generated output deterministic.

Output files use:

- Semicolon (`;`) delimiter
- UTF-8 with BOM (`utf-8-sig`)

---

## 4. Transformations

Transformation rules are implemented as focused Python functions rather than directly inside the CSV-processing loop.

### Sex

Source values are normalized as follows:

    M -> h
    F -> f

Input is stripped and normalized to uppercase before evaluation.

Missing or unsupported values generate validation errors.

### Birthdate

Supported input formats include:

    DD/MM/YYYY
    DD/MM/YY
    DD.MM.YYYY
    DD.MM.YY
    DD-MM-YYYY
    DD-MM-YY

Valid dates are normalized to:

    DD.MM.YYYY

Invalid or missing birthdates are rejected.

### Nationality

Rules:

    CH       -> CH
    empty    -> CH
    other    -> AUTRE

### Country

Rules:

    empty -> CH
    value -> normalized uppercase value

### Language

Language codes are normalized to uppercase and checked against the project's language reference data.

Recognized code:

    DE -> DE

Missing or unrecognized code:

    "" -> FR
    XX -> FR

An unrecognized language does **not** reject the row. It is treated as a defaulting transformation and recorded as a DQ observation.

### Address

Addresses are split into:

    RUE
    NUMERO

The parser handles the source patterns encountered by the project, including:

    Rue du Lac 3
    Rue du Lac 42B
    Rue du Lac 36 B
    Rue du Lac 2,
    Rue du Lac
    Rue du Lac 3aran

For dirty number values such as `3aran`, only the numeric portion required by the target is retained.

---

## 5. Validation

### AVS

AVS numbers are validated against the expected presentation format. The last digit is then verified as a check digit, calculated as in EAN-13 barcodes.

Example:

    756.1234.5678.97

This catches typing errors such as a wrong digit. It does not confirm that the number was issued or belongs to the person.

Possible errors include:

    EMPTY_AVS
    INVALID_AVS
    INVALID_AVS_CHECK_DIGIT

### Sex

Possible errors:

    EMPTY_SEX
    INVALID_SEX

### Birthdate

Possible errors:

    EMPTY_BIRTHDATE
    INVALID_BIRTHDATE

### Multiple Errors

A record may contain multiple validation errors.

For example:

    INVALID_AVS
    EMPTY_SEX
    INVALID_BIRTHDATE

The rejected CSV stores them in the `ERRORS` column:

    INVALID_AVS|EMPTY_SEX|INVALID_BIRTHDATE

The application therefore reports all detected problems for a rejected row instead of stopping at the first validation failure.

---

## 6. Reference Data

Language validation uses a local:

    languages.json

The language reference is generated separately from the runtime transformation.

The processing application loads the reference file once and creates a Python `set` containing the recognized language codes.

Conceptually:

    Language Registry
          |
          v
    Reference-data refresh
          |
          v
    languages.json
          |
          v
    CSV transformation

This avoids making the CSV transformation dependent on an external network service.

Runtime language validation therefore remains deterministic and fast.

---

## 7. Valid and Rejected Records

Each processed row returns:

- The transformed row
- Validation errors
- Data Quality observations

Rows containing validation errors are written to the reject file.

Rows without validation errors are written to the final file.

The reject file contains the same target fields plus:

    ERRORS

This preserves problematic source records for investigation and correction instead of silently dropping them.

---

## 8. Data Quality

The application collects Data Quality information during every run using `collections.Counter`.

Two types of DQ information are intentionally separated.

### Validation Errors

Validation errors indicate that a record does not satisfy an acceptance rule and therefore causes rejection.

Examples:

    INVALID_AVS
    EMPTY_AVS
    INVALID_SEX
    EMPTY_SEX
    INVALID_BIRTHDATE
    EMPTY_BIRTHDATE

### Data Observations

Observations describe noteworthy source-data characteristics or transformations but do not make the record invalid.

Current observations include:

    LANGUAGE_DEFAULTED_TO_FR
    COUNTRY_DEFAULTED_TO_CH
    ADDRESS_WITHOUT_NUMBER

For example:

    LANGUAGE = XX
        |
        v
    LANGUE MATERNELLE = FR
        |
        v
    LANGUAGE_DEFAULTED_TO_FR += 1

The row remains valid if no validation errors are present.

Observations are collected across processed input records, including records that may ultimately be rejected for another reason.

---

## 9. Run-Level Metrics

Every run records:

    rows_read
    rows_valid
    rows_rejected
    rejection_rate

It also aggregates:

- Validation errors by error code
- Data observations by observation type

Example:

    Processing complete
    -------------------
    Rows read:       583
    Rows valid:      571
    Rows rejected:   12
    Rejection rate:  2.06%

    Validation errors:
      EMPTY_SEX: 2
      INVALID_AVS: 7
      INVALID_BIRTHDATE: 4

    Data observations:
      ADDRESS_WITHOUT_NUMBER: 38
      COUNTRY_DEFAULTED_TO_CH: 421
      LANGUAGE_DEFAULTED_TO_FR: 96

Error counts can exceed the number of rejected records because a single record may contain multiple validation errors.

---

## 10. Row Reconciliation

The pipeline verifies the invariant:

    rows_read == rows_valid + rows_rejected

If this condition fails, the application raises an error.

This distinction is important:

- An invalid birthdate is a **source-data quality problem**.
- An unexplained missing row is a **pipeline correctness problem**.

The reconciliation check protects against silent record loss during processing.

---

## 11. DQ JSON Report

In addition to the console summary, the application writes a machine-readable JSON DQ report.

Example:

    2026 août final.dq.json

Example content:

    {
      "rows_read": 583,
      "rows_valid": 571,
      "rows_rejected": 12,
      "rejection_rate": 0.0206,
      "errors": {
        "EMPTY_SEX": 2,
        "INVALID_AVS": 7,
        "INVALID_BIRTHDATE": 4
      },
      "observations": {
        "ADDRESS_WITHOUT_NUMBER": 38,
        "COUNTRY_DEFAULTED_TO_CH": 421,
        "LANGUAGE_DEFAULTED_TO_FR": 96
      }
    }

The JSON representation makes the DQ results reusable by other tools or future monitoring processes without requiring console-output parsing.

---

## 12. Running the Application

### VS Code / Default Configuration

Default development file paths can be configured at the beginning of the script.

Running the Python file directly from VS Code uses those defaults when no command-line arguments are supplied.

This provides a convenient development workflow for the current personal use case.

### Command Line

The script can also receive explicit paths:

    python cogito_js_conversion.py <input_file> <output_file> <reject_file>

Example:

    python cogito_js_conversion.py input.csv final.csv reject.csv

The CLI passes the paths to:

    main(input_file, output_file, reject_file)

Keeping command-line handling outside `main()` makes the processing workflow easier to call and test independently.

---

## 13. Testing

The project uses `pytest`.

Tests cover individual transformation and validation functions as well as composed row processing.

Important test categories include:

### Normalization

Examples:

    M -> h
    F -> f
    de -> DE

### Missing Values

Examples:

    empty sex       -> EMPTY_SEX
    empty AVS       -> EMPTY_AVS
    empty birthdate -> EMPTY_BIRTHDATE

### Invalid Values

Examples:

    malformed AVS       -> INVALID_AVS
    wrong check digit   -> INVALID_AVS_CHECK_DIGIT
    impossible date     -> INVALID_BIRTHDATE
    unsupported sex     -> INVALID_SEX

### Address Parsing

Known address patterns are tested independently.

### Multiple Errors

Rows containing several problems verify that errors are accumulated correctly.

### Schema Validation

Tests verify:

- Valid schemas
- Single missing columns
- Multiple missing columns
- Missing headers

### Filesystem Tests

`pytest`'s `tmp_path` fixture is used where temporary files are required, avoiding dependencies on real user files.

---

## 14. Engineering Practices Demonstrated

### Validate assumptions early

The source schema is checked before row processing begins.

### Separate concerns

The application separates:

    File orchestration
        |
        v
    Row processing
        |
        v
    Individual transformations

This keeps transformation functions small and independently testable.

### Separate transformation from validation

Changing:

    M -> h

is a transformation.

Detecting:

    SEX = empty

is validation.

The distinction makes business rules clearer.

### Separate errors from observations

Not every imperfect source value should reject a record.

Defaulting a language to French is therefore measured without treating the row as invalid.

### Preserve rejected data

Invalid records are written to a dedicated reject file with their validation errors.

### Detect pipeline integrity failures

Row reconciliation protects against silent loss of records.

### Keep deterministic workflows deterministic

Language reference data is prepared separately instead of requiring a runtime API request.

### Prefer simple dependencies

The project uses Python standard-library functionality where sufficient:

    csv
    json
    datetime
    pathlib
    re
    collections.Counter

A heavier framework such as pandas is unnecessary for the current workload and requirements.

### Test business behavior

Tests focus on observable transformation and validation rules rather than internal implementation details.

### Avoid premature abstraction

The project intentionally does not introduce unnecessary classes, frameworks, generic transformation engines, or monitoring infrastructure.

---

## 15. Known Limitations

### Memory Usage

Valid and rejected records are currently accumulated in memory before being written.

This is appropriate for the project's current input sizes.

For significantly larger files, records could instead be streamed directly to their respective outputs.

### AVS Validation

AVS validation checks the format and the check digit only.

It cannot detect every typing error, or confirm that a number was issued or belongs to the person.

### Address Parsing

Address parsing targets the known patterns present in the project's source data.

It is not intended to be a general-purpose postal-address parser.

### Default File Paths

Development defaults contain environment-specific paths.

This is acceptable for the current personal utility.

For a shared or production application, configuration would normally be externalized.

### DQ History

Each execution generates a DQ report, but the project does not currently maintain historical DQ trends or dashboards.

That functionality is outside the current project scope.

---

## 16. Suggested Repository Structure

    cogito-js-conversion/
    |
    |-- cogito_js_conversion.py
    |-- languages.json
    |-- update_languages.py
    |-- README.md
    |-- .gitignore
    |
    `-- tests/
        `-- test_cogito_js_conversion.py

---

## 17. Project Outcome

The project started as a CSV conversion requirement and evolved into a small structured Data Engineering workflow:

    Input contract
        |
        v
    Schema validation
        |
        v
    Deterministic transformations
        |
        v
    Business-rule validation
        |
        v
    Reject handling
        |
        v
    Reference data
        |
        v
    Automated tests
        |
        v
    Data Quality metrics
        |
        v
    Pipeline reconciliation
        |
        v
    Machine-readable DQ reporting

The resulting implementation remains deliberately small while incorporating practices that transfer directly to larger Data Engineering systems.

## Status

**Project complete.**

Further abstraction or additional infrastructure is not currently justified by the requirements.