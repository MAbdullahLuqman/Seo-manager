import csv
import hashlib
import io
import math
from dataclasses import dataclass
from typing import Any

MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_ROWS = 5000
TEXT_FORMULA_PREFIXES = ("=", "+", "-", "@")


class KeywordImportError(ValueError):
    pass


@dataclass(frozen=True)
class KeywordRow:
    query: str
    url: str
    impressions: int
    clicks: int
    position: float


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def analyze_keyword_csv(content: str) -> dict[str, Any]:
    encoded_size = len(content.encode("utf-8"))
    if encoded_size > MAX_IMPORT_BYTES:
        raise KeywordImportError("File is too large. Upload a CSV under 2 MB.")
    if not content.strip():
        raise KeywordImportError("CSV file is empty.")

    reader = csv.DictReader(io.StringIO(content))
    if reader.fieldnames is None:
        raise KeywordImportError("CSV header row is missing.")

    fields = {field.strip().lower(): field for field in reader.fieldnames if field}
    columns = {
        "query": _pick(fields, "query", "keyword", "search term"),
        "url": _pick(fields, "url", "page", "landing page"),
        "impressions": _pick(fields, "impressions"),
        "clicks": _pick(fields, "clicks"),
        "position": _pick(fields, "position", "avg position", "average position"),
    }
    missing = [name for name, source in columns.items() if source is None]
    if missing:
        raise KeywordImportError(f"Missing required columns: {', '.join(missing)}.")

    valid_rows: list[KeywordRow] = []
    rejected_rows = 0
    for index, raw_row in enumerate(reader, start=2):
        if index > MAX_IMPORT_ROWS + 1:
            raise KeywordImportError(f"CSV has more than {MAX_IMPORT_ROWS} data rows.")
        try:
            valid_rows.append(_parse_row(raw_row, columns))
        except ValueError:
            rejected_rows += 1

    opportunities = _build_opportunities(valid_rows)
    return {
        "valid_rows": len(valid_rows),
        "rejected_rows": rejected_rows,
        "opportunities": opportunities,
    }


def _pick(fields: dict[str, str], *names: str) -> str | None:
    for name in names:
        if name in fields:
            return fields[name]
    return None


def _parse_row(raw_row: dict[str, str], columns: dict[str, str | None]) -> KeywordRow:
    query = _safe_text(raw_row.get(columns["query"] or "", ""), "query")
    url = _safe_text(raw_row.get(columns["url"] or "", ""), "url")
    impressions = _safe_int(raw_row.get(columns["impressions"] or "", ""), "impressions")
    clicks = _safe_int(raw_row.get(columns["clicks"] or "", ""), "clicks")
    position = _safe_float(raw_row.get(columns["position"] or "", ""), "position")
    if not query or not url:
        raise ValueError("query and url are required")
    if clicks > impressions:
        raise ValueError("clicks cannot exceed impressions")
    if position <= 0:
        raise ValueError("position must be positive")
    return KeywordRow(
        query=query, url=url, impressions=impressions, clicks=clicks, position=position
    )


def _safe_text(value: str | None, label: str) -> str:
    text = (value or "").strip()
    if label in {"query", "url"} and text.startswith(TEXT_FORMULA_PREFIXES):
        raise ValueError(f"{label} contains a formula-like value")
    return text[:2048]


def _safe_int(value: str | None, label: str) -> int:
    number = _safe_float(value, label)
    if number < 0 or not number.is_integer():
        raise ValueError(f"{label} must be a non-negative integer")
    return int(number)


def _safe_float(value: str | None, label: str) -> float:
    try:
        number = float((value or "").strip().replace(",", ""))
    except ValueError as exc:
        raise ValueError(f"{label} must be numeric") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be a finite non-negative number")
    return number


def _build_opportunities(rows: list[KeywordRow]) -> list[dict[str, Any]]:
    opportunities: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for row in rows:
        ctr = row.clicks / row.impressions if row.impressions else 0
        base_evidence = {
            "query": row.query,
            "url": row.url,
            "clicks": row.clicks,
            "impressions": row.impressions,
            "ctr": round(ctr, 4),
            "position": round(row.position, 2),
        }
        if 8 <= row.position <= 20 and row.impressions >= 100:
            _append_opportunity(
                opportunities,
                seen,
                row,
                "striking_distance",
                "Striking distance keyword",
                f"Position {row.position:.1f} with {row.impressions} impressions.",
                base_evidence,
                min(100, int(row.impressions / 50) + 30),
            )
        if row.impressions >= 1000 and ctr < 0.02:
            _append_opportunity(
                opportunities,
                seen,
                row,
                "weak_ctr",
                "High impression weak CTR keyword",
                f"CTR is {ctr:.2%} on {row.impressions} impressions.",
                base_evidence,
                min(100, int(row.impressions / 100) + 35),
            )
    return opportunities[:100]


def _append_opportunity(
    opportunities: list[dict[str, Any]],
    seen: set[tuple[str, str, str]],
    row: KeywordRow,
    opportunity_type: str,
    title: str,
    explanation: str,
    evidence: dict[str, Any],
    priority_score: int,
) -> None:
    key = (row.url, row.query, opportunity_type)
    if key in seen:
        return
    seen.add(key)
    opportunities.append(
        {
            "title": title,
            "url": row.url,
            "query": row.query,
            "opportunity_type": opportunity_type,
            "priority_score": priority_score,
            "potential_impact": row.impressions,
            "confidence": "medium",
            "effort": "medium",
            "explanation": explanation,
            "evidence": evidence,
        }
    )
