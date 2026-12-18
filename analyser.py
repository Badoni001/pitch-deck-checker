from pypdf import PdfReader
import re
from dataclasses import dataclass
from dataclasses import asdict
from typing import Optional

@dataclass
class Mention:
    metric_type: str
    page: int
    raw_text: str
    normalized_value: float
    context_snippet: str


def extract_pages(pdf_path: str) -> list[dict]:
    reader = PdfReader(pdf_path)
    #created empt list
    pages = []
    #loop
    for page_num, page in enumerate(reader.pages, start =1):

        #Step 1 (page extraction + text cleaning)
        raw = page.extract_text() or ""
        cleaned = " ".join(raw.split())
        pages.append({"page": page_num, "text": cleaned})
    return pages

    
#Step 2: Number Normalization
def normalize_number(num_str: str, suffix: Optional[str]) -> Optional[float]:

    try:
        value = float(num_str.replace(",", "").strip())
    except ValueError:
        return None

    multipliers = {
        "k": 1_000.0,
        "m": 1_000_000.0,
        "b": 1_000_000_000.0,
        "lakh": 100_000.0,
        "lakhs": 100_000.0,
        "cr": 10_000_000.0,
        "crore": 10_000_000.0,
    }

    if suffix:
        value *= multipliers.get(suffix.lower(), 1.0)

    return value

def extract_mentions(pages: list[dict]) -> dict[str, list[Mention]]:

    grouped: dict[str, list[Mention]] = {
        "revenue": [],
        "users": [],
        "funding_ask": [],
    }

    number_part = r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)"
    suffix_part = r"(k|m|b|lakh|lakhs|cr|crore)?"

    patterns = {
        "revenue": re.compile(
            rf"\b(revenue|arr|mrr|run rate)\b\D{{0,45}}{number_part}\s*{suffix_part}",
            re.I,
        ),
        "users": re.compile(
            rf"\b(users|customers|signups)\b\D{{0,30}}{number_part}\s*{suffix_part}",
            re.I,
        ),
        "funding_ask": re.compile(
            rf"\b(raising|funding ask|seed round)\b\D{{0,35}}{number_part}\s*{suffix_part}",
            re.I,
        ),
    }

    for page_item in pages:
        page_num = page_item["page"]
        text = page_item["text"]

        for metric_type, pattern in patterns.items():
            for match in pattern.finditer(text):
                raw_num = match.group(2)
                suffix = match.group(3)
                normalized = normalize_number(raw_num, suffix)
                if normalized is None:
                    continue

                raw_match = match.group(0)
                has_currency = "$" in text[max(0, match.start() - 5):min(len(text), match.end() + 5)]

                if metric_type in {"revenue", "funding_ask"} and not has_currency and suffix is None:
                    continue
                if metric_type == "users" and normalized < 50 and suffix is None:
                    continue

                start = max(0, match.start() - 25)
                end = min(len(text), match.end() + 25)
                # Skip obvious slide/page number noise like "Page 1 of 2"
                snippet_lower = text[start:end].lower()
                if "page " in snippet_lower and " of " in snippet_lower and normalized <= 10:
                    continue

                grouped[metric_type].append(
                    Mention(
                        metric_type = metric_type,
                        page = page_num,
                        raw_text = match.group(0).strip(),
                        normalized_value = normalized,
                        context_snippet = text[max(0, match.start() - 25):min(len(text), match.end() + 25)].strip(),
                    )
                )
    return grouped

def detect_inconsistencies(
        grouped: dict[str, list[Mention]], tolerance: float = 0.05
) -> list[dict]:
    flags = []

    for metric_type, mentions in grouped.items():
        if len(mentions)< 2:
            continue

        values = [m.normalized_value for m in mentions]
        min_val = min(values)
        max_val = max(values)

        if min_val > 0 and ((max_val - min_val) / min_val)>tolerance:
            relative_diff = (max_val - min_val) / min_val
            flags.append(
                {
                    "metric": metric_type,
                    "min_value": min_val,
                    "max_value": max_val,
                    "relative_diff_pct": round(relative_diff * 100, 2),
                    "mentions": [asdict(m) for m in mentions],
                }
            )

    return flags


def analyze_pdf(pdf_path: str, tolerance: float = 0.05) -> dict:
    pages = extract_pages(pdf_path)
    grouped = extract_mentions(pages)
    flags = detect_inconsistencies(grouped, tolerance=tolerance)
    return {
        "mentions": grouped,
        "flags": flags,
    }

if __name__ == "__main__":
    pdf_path = "Pitch Deck to Process.pdf"
    report = analyze_pdf(pdf_path, tolerance=0.05)

    for metric, items in report["mentions"].items():
        print(f"{metric}: {[(m.page, m.normalized_value) for m in items]}")

    print("\nInconsistency flags:")
    for flag in report["flags"]:
        print(
            f"- {flag['metric']}: min={flag['min_value']}, "
            f"max={flag['max_value']}, diff={flag['relative_diff_pct']}%"
        ) 

        