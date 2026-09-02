import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def get_iso639_language_codes():
    """Fetch two-letter language subtags and their names from the IANA registry."""
    url = "https://www.iana.org/assignments/language-subtag-registry/language-subtag-registry"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})

    try:
        with urlopen(request, timeout=30) as response:
            registry_text = response.read().decode("utf-8", errors="replace")
    except (HTTPError, URLError, ValueError) as exc:
        raise RuntimeError(f"Unable to fetch ISO 639 language codes: {exc}") from exc

    languages = {}
    current_entry = {}

    for line in registry_text.splitlines():
        if line.strip() == "%%":
            if current_entry.get("Type") == "language" and current_entry.get("Subtag"):
                code = current_entry["Subtag"].strip().upper()
                description = current_entry.get("Description", "").strip()
                if len(code) == 2 and code and description:
                    languages[code] = description
            current_entry = {}
            continue

        if ":" in line:
            key, _, value = line.partition(":")
            current_entry[key.strip()] = value.strip()

    return [
        {"code": code, "name": languages[code]}
        for code in sorted(languages)
    ]


if __name__ == "__main__":
    languages = get_iso639_language_codes()
    output_path = Path(__file__).resolve().parent / "languages.json"

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(languages, f, ensure_ascii=False, indent=2)

    print(f"Wrote {len(languages)} two-letter language entries to {output_path}")
