import pytest
from cogito_js_conversion import (
    transform_birthdate,
    transform_sex,
    transform_address,
    transform_nationalite,
    transform_country,
    transform_langue_maternelle,
    validate_avs,
    validate_schema,
    process_row,
    load_languages,
    DATE_FORMATS,
)

languages = {"FR", "DE", "IT", "EN", "PT"}

def test_load_languages(tmp_path):
    languages_file = tmp_path / "languages.json"
    languages_file.write_text('[{"code": "fr", "name": "French"},{"code": "DE", "name": "German"},{"code": "IT", "name": "Italian"},{"code": "EN", "name": "English"},{"code": "PT", "name": "Portuguese"}]', encoding="utf-8")
    loaded_languages = load_languages(languages_file)
    assert loaded_languages == {"FR", "DE", "IT", "EN", "PT"}

@pytest.mark.parametrize(
    "actual_columns, required_columns, expected_errors",
    [
        (["FIRST_NAME", "LAST_NAME"], ["FIRST_NAME", "LAST_NAME", "SEX"], ["MISSING_SEX"]),
        (["FIRST_NAME", "LAST_NAME", "SEX"], ["FIRST_NAME", "LAST_NAME", "SEX"], []),
        (None, ["FIRST_NAME", "LAST_NAME", "SEX"], ["MISSING_ALL_COLUMNS"]),
        (["FIRST_NAME"], ["FIRST_NAME", "LAST_NAME", "SEX"], ["MISSING_LAST_NAME", "MISSING_SEX"],
),
    ],
)

def test_validate_schema(actual_columns, required_columns, expected_errors):
    errors = validate_schema(actual_columns, required_columns)
    assert errors == expected_errors

@pytest.mark.parametrize(
    "input_value, expected_errors",
    [
        ("756.1234.5678.97", []),
        (" 756.1234.5678.97 ", []),
        ("756.0000.0000.02", []),  # made-up number
        ("756.0000.0000.40", []),  # made-up number with check digit 0
        ("756.1234.5678.90", ["INVALID_AVS_CHECK_DIGIT"]),  # wrong last digit
        ("756.1234.5687.97", ["INVALID_AVS_CHECK_DIGIT"]),  # two digits swapped
        ("bad-avs", ["INVALID_AVS"]),
        ("756.1234.56789.7", ["INVALID_AVS"]),
        ("", ["EMPTY_AVS"]),
        ("   ", ["EMPTY_AVS"]),
    ],
)

def test_validate_avs(input_value, expected_errors):
    assert validate_avs(input_value) == expected_errors


# Step 2. Test transformation functions

@pytest.mark.parametrize(
    "input_value, expected_birthdate, expected_errors",
    [
        ("12/08/1994", "12.08.1994", []),
        ("12.08.1994", "12.08.1994", []),
        ("12.08.94", "12.08.1994", []),
        ("12/08/94", "12.08.1994", []),
        ("12-08-1994", "12.08.1994", []),
        ("12-08-94", "12.08.1994", []),
        ("   12/08/1994", "12.08.1994", []),
        ("", "", ["EMPTY_BIRTHDATE"]),
        ("   ", "", ["EMPTY_BIRTHDATE"]),
        ("31/02/1994", "31/02/1994", ["INVALID_BIRTHDATE"]),
        ("not-a-date", "not-a-date", ["INVALID_BIRTHDATE"]),
    ],
)

def test_transform_birthdate(input_value, expected_birthdate, expected_errors):
    result = transform_birthdate(input_value, DATE_FORMATS)
    assert result == {"birthdate": expected_birthdate, "errors": expected_errors}


@pytest.mark.parametrize(
    "input_value, expected_address, expected_number",
    [
       ("Rue du Lac 3", "Rue du Lac", "3"),
       ("Rue du Lac 42B", "Rue du Lac", "42B"),
       ("Rue du Lac 3aran", "Rue du Lac", "3"),
       ("Rue du Lac 36 B", "Rue du Lac", "36 B"),
       ("Rue du Lac 2,", "Rue du Lac", "2"),
       ("Rue du Lac", "Rue du Lac", ""),
       ("", "", ""),
    ],
)   

def test_transform_address(input_value, expected_address, expected_number):
    result = transform_address(input_value)
    assert result == {"street": expected_address, "number": expected_number}

@pytest.mark.parametrize(
    "input_value, expected_sex, expected_errors",
    [
        ("M", "h", []),
        ("F", "f", []),
        ("m", "h", []),
        ("f", "f", []),
        (" f", "f", []),
        ("", "", ["EMPTY_SEX"]),
        ("     ", "", ["EMPTY_SEX"]),
        ("unknown", "UNKNOWN", ["INVALID_SEX"]),
    ],
)

def test_transform_sex(input_value, expected_sex, expected_errors):
    result = transform_sex(input_value)
    assert result == {"sex": expected_sex, "errors": expected_errors}

@pytest.mark.parametrize(
    "input_value, expected_output",
    [
        ("CH", "CH"),
        ("FR", "FR"),
        ("", "CH"),
        ("   ", "CH")
    ],
)

def test_transform_country(input_value, expected_output):
    assert transform_country(input_value) == expected_output


@pytest.mark.parametrize(
    "input_value, expected_output",
    [
        ("FR", "FR"),
        ("DE", "DE"),
        ("", "FR"),
        ("   ", "FR"),
        ("PT","PT"),
        ("XX", "FR"),
        ("de", "DE")
    ],
)
def test_transform_langue_maternelle(input_value, expected_output):
    assert transform_langue_maternelle(input_value, languages) == expected_output

@pytest.mark.parametrize(
    "input_value, expected_output",
    [
        ("CH", "CH"),
        ("FR", "AUTRE"),
        ("", "CH"),
        ("   ", "CH")
    ],
)

def test_transform_nationalite(input_value, expected_output):
    assert transform_nationalite(input_value) == expected_output


# Step 3. Test process_row function with various scenarios

def test_process_row_multiple_errors():
    row = {
        "FIRST_NAME": "Anna",
        "LAST_NAME": "Dupont",
        "SEX": "",
        "ADDRESS": "Rue du Lac",
        "ZIP_CODE": "1000",
        "CITY": "Lausanne",
        "COUNTRY": "CH",
        "NATIONALITY": "FR",
        "BIRTHDATE": "31/02/1994",
        "NO_AVS": "bad-avs",
        "LANGUAGE": "DE",
    }

    result = process_row(row,languages)

    assert result["errors"] == [
        "INVALID_AVS",
        "EMPTY_SEX",
        "INVALID_BIRTHDATE"
    ]

    assert result["row"]["ERRORS"] == (
        "INVALID_AVS|EMPTY_SEX|INVALID_BIRTHDATE"
    )

    assert result["row"]["NATIONALITE"] == "AUTRE"


def test_process_row_heavy_normalization():
    row = {
        "FIRST_NAME": "Anna",
        "LAST_NAME": "Dupont",
        "SEX": "M",
        "ADDRESS": "Rue du Lac 3aran",
        "ZIP_CODE": "1000",
        "CITY": "Lausanne",
        "COUNTRY": "",
        "NATIONALITY": "FR",
        "BIRTHDATE": "    10/02/1994",
        "NO_AVS": "756.1234.5678.97",
        "LANGUAGE": "",
    }

    result = process_row(row, languages)

    assert result["row"]["PRENOM"] == "Anna"
    assert result["row"]["NOM"] == "Dupont"
    assert result["row"]["SEXE"] == "h"
    assert result["row"]["RUE"] == "Rue du Lac"
    assert result["row"]["NUMERO"] == "3"
    assert result["row"]["NPA"] == "1000"
    assert result["row"]["LOCALITE"] == "Lausanne"
    assert result["row"]["PAYS"] == "CH"
    assert result["row"]["NATIONALITE"] == "AUTRE"
    assert result["row"]["DATE DE NAISSANCE"] == "10.02.1994"
    assert result["row"]["N° AVS"] == "756.1234.5678.97"
    assert result["row"]["LANGUE MATERNELLE"] == "FR"
    assert result["errors"] == []
    assert "ERRORS" not in result["row"]

def test_process_row_valid_record():
    row = {
        "FIRST_NAME": "Anna",
        "LAST_NAME": "Dupont",
        "SEX": "F",
        "ADDRESS": "Rue du Lac 3",
        "ZIP_CODE": "1000",
        "CITY": "Lausanne",
        "COUNTRY": "",
        "NATIONALITY": "",
        "BIRTHDATE": "12/08/1994",
        "NO_AVS": "756.1234.5678.97",
        "LANGUAGE": "",
    }

    result = process_row(row, languages)

    assert result["errors"] == []
    assert "ERRORS" not in result["row"]
    assert result["row"]["NOM"] == "Dupont"
    assert result["row"]["PRENOM"] == "Anna"
    assert result["row"]["DATE DE NAISSANCE"] == "12.08.1994"
    assert result["row"]["SEXE"] == "f"
    assert result["row"]["NATIONALITE"] == "CH"
    assert result["row"]["LANGUE MATERNELLE"] == "FR"
    assert result["row"]["RUE"] == "Rue du Lac"
    assert result["row"]["NUMERO"] == "3"
    assert result["row"]["PAYS"] == "CH"

def test_process_row_invalid_language():
    row = {
        "FIRST_NAME": "John",
        "LAST_NAME": "Doe",
        "SEX": "M",
        "ADDRESS": "Main Street 1",
        "ZIP_CODE": "1234",
        "CITY": "Zurich",
        "COUNTRY": "CH",
        "NATIONALITY": "CH",
        "BIRTHDATE": "01/01/1990",
        "NO_AVS": "756.1234.5678.97",
        "LANGUAGE": "XX",
    }

    result = process_row(row, languages)

    assert result["errors"] == []
    assert result["row"]["LANGUE MATERNELLE"] == "FR"