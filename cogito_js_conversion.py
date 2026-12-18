import csv
import re
from datetime import datetime
import sys
import json
from pathlib import Path
from collections import Counter


# Input variables

year = 2026
month = "août"

input_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/JS 2026.csv"
output_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/" + str(year) + " " + month + " final.csv"
reject_file = "/mnt/c/Users/patri/OneDrive/Documents/Capoeira/JS/2026 août/" + str(year) + " " + month + " reject.csv"


# General variables

COLUMNS_KEEP = [
    "FIRST_NAME", 
    "LAST_NAME", 
    "SEX",
    "ADDRESS",
    "ZIP_CODE",
    "CITY",
    "COUNTRY",
    "NATIONALITY", 
    "BIRTHDATE",
    "NO_AVS", 
    "LANGUAGE"
]  

MAP_COLUMNS = {
    "LAST_NAME": "NOM",
    "FIRST_NAME": "PRENOM",
    "BIRTHDATE": "DATE DE NAISSANCE",
    "SEX": "SEXE",
    "NO_AVS": "N° AVS",
    "NATIONALITY": "NATIONALITE",
    "LANGUAGE": "LANGUE MATERNELLE",
    "ADDRESS": "RUE",
    "ZIP_CODE": "NPA",
    "CITY": "LOCALITE",
    "COUNTRY": "PAYS"
}

FINAL_COLUMNS = [
    "N° PERSONNEL",
    "NOM",
    "PRENOM",
    "DATE DE NAISSANCE",
    "SEXE",
    "N° AVS",
    "PEID",
    "NATIONALITE",
    "LANGUE MATERNELLE",
    "RUE",
    "NUMERO",
    "NPA",
    "LOCALITE",
    "PAYS",
]

#  Pattern to extract street name and number from the address
pattern_street = re.compile(r"^(.*?)\s+(\d+\s*[A-Za-z]*)[,]?$")
pattern_street_nb = re.compile(r"^\d+\s*[A-Za-z]?$")
pattern_extract_number = re.compile(r"^\d+")

# Pattern to validate AVS number
pattern_avs = re.compile(r"^756\.\d{4}\.\d{4}\.\d{2}$")

# Supported date formats for birthdate parsing.
DATE_FORMATS = [
    "%d/%m/%y",
    "%d/%m/%Y",
    "%d.%m.%Y",
    "%d.%m.%y",
    "%d-%m-%Y",
    "%d-%m-%y"
]


def load_languages(languages_path):
    """Load the valid two-letter language codes from the generated JSON file."""
    with open(languages_path, "r", encoding="utf-8") as f:
        languages_dict = json.load(f)
        languages = {item["code"].upper() for item in languages_dict}

    return languages

def validate_schema(actual_columns, required_columns):
    """Check that all expected CSV columns are present in the source file."""
    errors = []
    if actual_columns is None:
        errors.append("MISSING_ALL_COLUMNS")
        return errors
    missing_columns = [col for col in required_columns if col not in actual_columns]
    for col in sorted(missing_columns):
        errors.append(f"MISSING_{col}")
    return errors

def has_valid_avs_check_digit(avs_number):
    """Check the last digit of an AVS number, calculated as in EAN-13 barcodes."""
    digits = [int(char) for char in avs_number if char.isdigit()]
    # The first 12 digits are weighted 1, 3, 1, 3, ...
    total = sum(digit * (3 if i % 2 else 1) for i, digit in enumerate(digits[:12]))
    return (10 - total % 10) % 10 == digits[12]

def validate_avs(avs_number):
    """Check the format of an AVS number, then its check digit."""
    avs_number = avs_number.strip()
    errors = []

    if avs_number == "":
        errors.append("EMPTY_AVS")
    elif not pattern_avs.match(avs_number):
        errors.append("INVALID_AVS")
    elif not has_valid_avs_check_digit(avs_number):
        errors.append("INVALID_AVS_CHECK_DIGIT")

    return errors

def transform_birthdate(birthdate, date_formats):
    birthdate = birthdate.strip()
    birthdate_data = {"birthdate": birthdate, "errors": []}
    
    if birthdate != "":
        for date_format in date_formats:
            try:
                birthdate_data["birthdate"] = datetime.strptime(birthdate, date_format).strftime('%d.%m.%Y')  
                break
            except ValueError:
                continue
        else:
            birthdate_data["birthdate"] = birthdate
            birthdate_data["errors"].append("INVALID_BIRTHDATE")
    else:
        birthdate_data["errors"].append("EMPTY_BIRTHDATE")

    return birthdate_data

def transform_sex(sex):
    sex = sex.strip().upper()
    errors = []
    if sex == "M":
        sex = "h"
    elif sex == "F":
        sex = "f"
    elif sex == "":
        errors.append("EMPTY_SEX")
        sex = ""
    else:
        errors.append("INVALID_SEX")

    return {"sex":sex, "errors": errors}



def transform_address(street):
    street = street.strip()
    number = ""
    
    match_street = pattern_street.match(street)
    if match_street:
        street = match_street.group(1).strip()
        number = match_street.group(2).strip()

    if not pattern_street_nb.match(number):
        match_number = pattern_extract_number.match(number)
        number = match_number.group(0).strip() if match_number else ""

    return {"street": street, "number": number}

def transform_nationalite(nationalite):
    nationalite = nationalite.upper().strip()
    if nationalite != "CH" and nationalite != "":
        return "AUTRE"
    else:
        return "CH"

def transform_country(country):
    country = country.upper().strip()
    if country == "":
        return "CH"
    else:
        return country

def transform_langue_maternelle(langue, languages):
    """Accept only known two-letter ISO codes; otherwise default to French."""
    langue = langue.strip().upper()
    if langue not in languages:
        return "FR"
    return langue

def process_row(row, languages):
    filtered_row = {MAP_COLUMNS[col]: row[col] for col in COLUMNS_KEEP}
    errors = []
    observations = []


    # Validate the AVS number before acceptance.
    errors.extend(validate_avs(filtered_row["N° AVS"]))

    # Normalize the sex, nationality, and language fields.
    sex_data = transform_sex(filtered_row["SEXE"])
    filtered_row["SEXE"] = sex_data["sex"]
    errors.extend(sex_data["errors"])

    filtered_row["NATIONALITE"] = transform_nationalite(filtered_row["NATIONALITE"])

    original_language = filtered_row["LANGUE MATERNELLE"].strip().upper()
    filtered_row["LANGUE MATERNELLE"] = transform_langue_maternelle(filtered_row["LANGUE MATERNELLE"], languages)
    if original_language not in languages:
        observations.append("LANGUAGE_DEFAULTED_TO_FR")

    # Normalize the country and address fields.
    original_country = filtered_row["PAYS"].strip()
    filtered_row["PAYS"] = transform_country(filtered_row["PAYS"])
    if original_country == "":
        observations.append("COUNTRY_DEFAULTED_TO_CH")

    address_data = transform_address(filtered_row["RUE"])
    filtered_row["RUE"] = address_data["street"]
    filtered_row["NUMERO"] = address_data["number"]
    if address_data["number"] == "":
        observations.append("ADDRESS_WITHOUT_NUMBER")

    # Normalize and validate the birthdate.
    birthdate_data = transform_birthdate(filtered_row["DATE DE NAISSANCE"], DATE_FORMATS)
    filtered_row["DATE DE NAISSANCE"] = birthdate_data["birthdate"]
    errors.extend(birthdate_data["errors"])

    # Reject the record if any validation error was raised.
    if errors:
        filtered_row["ERRORS"] = "|".join(errors)
    return {"row": filtered_row, "errors": errors,"observations": observations,}

def main(input_file,output_file,reject_file):
    
    languages_path = Path(__file__).resolve().parent / "languages.json"
    languages = load_languages(languages_path)

    metrics = Counter()
    error_counts = Counter()
    observation_counts = Counter()

    # Open the input CSV file, map the expected columns, and process each row.
    with open(input_file, newline='') as csvfile:
        reader = csv.DictReader(csvfile, delimiter=';')

        schema_errors = validate_schema(reader.fieldnames, COLUMNS_KEEP)
        if schema_errors:
            print("Schema validation errors in header:", schema_errors)
            sys.exit("Schema validation failed")

        valid_records = []
        rejected_records = []

        # Process each row from the input CSV file.
        for row in reader:
            metrics["rows_read"] += 1

            result = process_row(row, languages)
            if result["errors"]:
                rejected_records.append(result["row"])
                metrics["rows_rejected"] += 1
                for error in result["errors"]:
                    error_counts[error] += 1
            else:
                valid_records.append(result["row"])
                metrics["rows_valid"] += 1

            observation_counts.update(result["observations"])

    dq_report = build_dq_report(metrics, error_counts, observation_counts)

    with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=FINAL_COLUMNS, delimiter=';')
        writer.writeheader()
        writer.writerows(valid_records)

    with open(reject_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=FINAL_COLUMNS + ["ERRORS"], delimiter=';')
        writer.writeheader()
        writer.writerows(rejected_records)


    dq_report_file = Path(output_file).with_suffix(".dq.json")

    write_dq_report(dq_report, dq_report_file)
    print_dq_report(dq_report)

def build_dq_report(metrics, error_counts, observation_counts):
    rows_read = metrics["rows_read"]
    rows_valid = metrics["rows_valid"]
    rows_rejected = metrics["rows_rejected"]

    if rows_read != rows_valid + rows_rejected:
        raise RuntimeError(
            "Row reconciliation failed: "
            f"rows_read={rows_read}, "
            f"rows_valid={rows_valid}, "
            f"rows_rejected={rows_rejected}"
        )

    rejection_rate = (
        rows_rejected / rows_read
        if rows_read > 0
        else 0
    )

    return {
        "rows_read": rows_read,
        "rows_valid": rows_valid,
        "rows_rejected": rows_rejected,
        "rejection_rate": round(rejection_rate, 4),
        "errors": dict(sorted(error_counts.items())),
        "observations": dict(sorted(observation_counts.items())),
    }

def print_dq_report(report):
    print("\nProcessing complete")
    print("-------------------")
    print(f"Rows read:       {report['rows_read']}")
    print(f"Rows valid:      {report['rows_valid']}")
    print(f"Rows rejected:   {report['rows_rejected']}")
    print(f"Rejection rate:  {report['rejection_rate']:.2%}")

    if report["errors"]:
        print("\nValidation errors:")
        for error, count in report["errors"].items():
            print(f"  {error}: {count}")

    if report["observations"]:
        print("\nData observations:")
        for observation, count in report["observations"].items():
            print(f"  {observation}: {count}")

def write_dq_report(report, dq_report_file):
    with open(dq_report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    if len(sys.argv) == 4:
        input_file = sys.argv[1]
        output_file = sys.argv[2]
        reject_file = sys.argv[3]

    elif len(sys.argv) != 1:
        print(
            "Usage: python cogito_js_conversion.py "
            "<input_file> <output_file> <reject_file>"
        )
        sys.exit(1)

    main(input_file, output_file, reject_file)