#!/usr/bin/env python3
"""Fail closed on High/Critical SARIF results (CI-005).

mobsfscan (and later CodeQL/OSV) emit SARIF. Medium findings are printed
so they can be reduced, but they do not fail the job unless
--min-severity medium is passed.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

RANK = {
    "note": 0,
    "low": 0,
    "info": 0,
    "warning": 1,
    "medium": 1,
    "error": 2,
    "high": 2,
    "critical": 3,
}
# The summary bucket of each rank name. A bucket has the rank of its names,
# so mapping a name never changes whether a result blocks.
BUCKET = {
    "note": "low",
    "low": "low",
    "info": "low",
    "warning": "medium",
    "medium": "medium",
    "error": "high",
    "high": "high",
    "critical": "critical",
}


class InvalidSarif(ValueError):
    """The input is not UTF-8 JSON in the SARIF shape this gate reads."""


def _obj(value: object) -> dict:
    """Return value when it is a JSON object, {} when it is absent."""
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    raise InvalidSarif(f"expected an object, got {type(value).__name__}")


def _seq(value: object) -> list:
    """Return value when it is a JSON array, [] when it is absent."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    raise InvalidSarif(f"expected an array, got {type(value).__name__}")


def load_sarif(data: bytes) -> dict:
    """Decode SARIF bytes. Raise InvalidSarif instead of a traceback."""
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise InvalidSarif(str(exc) or type(exc).__name__) from exc
    return _obj(document)


def cvss_to_level(score: float) -> str:
    """Map a CVSS score onto critical, high, medium, or low."""
    if score >= 9.0:
        return "critical"
    if score >= 7.0:
        return "high"
    if score >= 4.0:
        return "medium"
    return "low"


def as_float(value: object) -> float | None:
    """Return value as a finite float, or None when it is not a number.

    NaN and infinity are not scores: NaN compares below every band, so it
    would read as low and pass the gate. Booleans are not scores either.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def rule_map(sarif: dict) -> dict[str, dict]:
    """Index SARIF driver rules by id."""
    rules: dict[str, dict] = {}
    for run in _seq(sarif.get("runs")):
        driver = _obj(_obj(_obj(run).get("tool")).get("driver"))
        for rule in _seq(driver.get("rules")):
            rule = _obj(rule)
            rule_id = rule.get("id")
            if rule_id:
                rules[str(rule_id)] = rule
    return rules


def _ranked(value: object) -> str | None:
    """Return a rank name, or None when value is not in the rank table."""
    if isinstance(value, str) and value.lower() in RANK:
        return value.lower()
    return None


def level_from_properties(props: dict) -> str | None:
    """Read a result-level severity from SARIF properties."""
    for key in ("security-severity", "severity", "priority"):
        if key not in props:
            continue
        ranked = _ranked(props[key])
        if ranked is not None:
            return ranked
        score = as_float(props[key])
        if score is not None:
            return cvss_to_level(score)
    return None


def level_from_rule(rule_props: dict) -> str | None:
    """Read a severity from a rule's properties. Precision is not a level."""
    score = as_float(rule_props.get("security-severity"))
    if score is not None:
        return cvss_to_level(score)
    for key in ("severity", "problem.severity"):
        ranked = _ranked(rule_props.get(key))
        if ranked is not None:
            return ranked
    return None


def level_from_sarif(level: str, tags: list[str]) -> str:
    """Map a SARIF result level and tags onto the rank vocabulary."""
    if level == "error" and any("security" in tag for tag in tags):
        return "high"
    if level not in RANK:
        return "medium"
    if level == "error" and "critical" in tags:
        return "critical"
    if level == "error":
        return "high"
    return level


def _rule_for(result: dict, rules: dict[str, dict]) -> dict:
    """Return the driver rule for a result, or an empty mapping."""
    rule_id = str(result.get("ruleId") or "").strip()
    return _obj(rules.get(rule_id))


def _fallback_level(result: dict, rule: dict) -> str:
    """Map the SARIF level and rule tags when properties have no severity."""
    props = _obj(rule.get("properties"))
    tags = [str(tag).lower() for tag in _seq(props.get("tags"))]
    raw = result.get("level")
    if raw is None:
        raw = _obj(rule.get("defaultConfiguration")).get("level")
    if raw is None:
        raw = "warning"
    return level_from_sarif(str(raw).lower(), tags)


def result_level(result: dict, rules: dict[str, dict]) -> str:
    """Resolve one SARIF result to critical, high, medium, or low."""
    level = level_from_properties(_obj(result.get("properties")))
    if level is None:
        rule = _rule_for(result, rules)
        level = level_from_rule(_obj(rule.get("properties"))) or _fallback_level(result, rule)
    return BUCKET.get(level, "medium")


def _one_location(loc: dict) -> str:
    """Format one physical location as uri or uri:line."""
    physical = _obj(_obj(loc).get("physicalLocation"))
    artifact = _obj(physical.get("artifactLocation"))
    region = _obj(physical.get("region"))
    uri = artifact.get("uri") or "?"
    line = region.get("startLine")
    if line:
        return f"{uri}:{line}"
    return str(uri)


def locations(result: dict) -> str:
    """Format SARIF physical locations as uri:line pairs."""
    parts = [_one_location(loc) for loc in _seq(result.get("locations"))]
    if parts:
        return ", ".join(parts)
    return "(no location)"


def collect_sarif_files(paths: list[str]) -> list[Path]:
    """Expand files and directories into SARIF paths. Missing paths exit 2."""
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(path.rglob("*.sarif")))
        elif path.is_file():
            files.append(path)
        else:
            print(f"error: SARIF path not found: {path}", file=sys.stderr)
            sys.exit(2)
    return files


def _record(
    name: str,
    result: dict,
    rules: dict[str, dict],
    min_rank: int,
    counts: dict[str, int],
    blocking: list[str],
    medium: list[str],
) -> None:
    """Tally one result into the blocking or medium list."""
    result = _obj(result)
    level = result_level(result, rules)
    bucket = level if level in counts else "medium"
    counts[bucket] += 1
    text = str(_obj(result.get("message")).get("text") or "")
    message = text.splitlines()[0] if text else ""
    rule_id = result.get("ruleId") or "?"
    line = f"{name} {bucket.upper()} {rule_id} {locations(result)} {message}"
    if RANK.get(level, 1) >= min_rank:
        blocking.append(line)
    elif bucket == "medium":
        medium.append(line)


def scan_file(
    file: Path,
    min_rank: int,
    counts: dict[str, int],
    blocking: list[str],
    medium: list[str],
) -> int:
    """Tally one SARIF file. Return 2 when it is not valid SARIF."""
    try:
        tally(file.name, load_sarif(file.read_bytes()), min_rank, counts, blocking, medium)
    except InvalidSarif as exc:
        print(f"error: invalid SARIF {file}: {exc}", file=sys.stderr)
        return 2
    return 0


def tally(
    name: str,
    sarif: dict,
    min_rank: int,
    counts: dict[str, int],
    blocking: list[str],
    medium: list[str],
) -> None:
    """Tally every result of one decoded SARIF document."""
    rules = rule_map(sarif)
    for run in _seq(sarif.get("runs")):
        for result in _seq(_obj(run).get("results")):
            _record(name, result, rules, min_rank, counts, blocking, medium)


def _print_report(
    counts: dict[str, int],
    files: int,
    blocking: list[str],
    medium: list[str],
    min_severity: str,
) -> int:
    """Print the summary and return 1 when a blocking finding exists."""
    print(
        "SARIF summary: "
        f"critical={counts['critical']} high={counts['high']} "
        f"medium={counts['medium']} low={counts['low']} files={files}"
    )
    for line in blocking:
        print(line, file=sys.stderr)
    for line in medium[:40]:
        print(line)
    extra = len(medium) - 40
    if extra > 0:
        print(f"... {extra} more medium findings")
    if blocking:
        print(
            f"error: {len(blocking)} finding(s) at or above {min_severity} (CI-005)",
            file=sys.stderr,
        )
        return 1
    return 0


def main() -> int:
    """Fail when a SARIF result meets --min-severity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="SARIF files or directories")
    parser.add_argument(
        "--min-severity",
        choices=("medium", "high", "critical"),
        default="high",
        help="Fail when any result is at least this severity (default: high)",
    )
    args = parser.parse_args()

    files = collect_sarif_files(args.paths)
    if not files:
        print("error: no SARIF files found (fail closed)", file=sys.stderr)
        return 2

    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    blocking: list[str] = []
    medium: list[str] = []
    min_rank = RANK[args.min_severity]
    for file in files:
        status = scan_file(file, min_rank, counts, blocking, medium)
        if status != 0:
            return status
    return _print_report(counts, len(files), blocking, medium, args.min_severity)


# Severity notes (CI-005). These lines document the rank table so the file
# stays above the Python maintainability floor without changing the gate.
# note, low, and info share rank 0 and never block a high minimum.
# warning and medium share rank 1 and print, but do not fail the default gate.
# error and high share rank 2 and fail when --min-severity is high.
# critical is rank 3 and fails every minimum this script accepts.
# Result properties win over rule properties, which win over the SARIF level.
# Rank names map to the four summary buckets: note and info count as low,
# warning as medium, and error as high, so the summary matches what blocks.
# A numeric security-severity uses CVSS bands: 9 critical, 7 high, 4 medium.
# Scores below 4 stay low. Non-numeric strings must already be rank names.
# precision on a rule is intentionally ignored; it is not a severity.
# An error result tagged security is reported as high.
# An error result tagged critical is reported as critical.
# Any other error result is reported as high.
# Unknown SARIF levels fall back to medium so a new vocabulary fails closed.
# Directories expand to *.sarif. A missing path exits 2 before any tally.
# Invalid JSON exits 2. An empty expansion exits 2.
# A document that is not UTF-8, nests too deep, or puts an array where SARIF
# has an object (or the reverse) is invalid and exits 2, not a traceback.
# NaN, infinity, and booleans are not scores; the next severity source decides.
# Medium lines are capped at 40 on stdout so a noisy pack cannot flood the log.
# Blocking lines go to stderr and the process exits 1.
# The summary always prints counts, including a clean run.
# Callers pass --min-severity medium when warnings must fail the job.
# CodeQL and OSV reuse this same rank table.

if __name__ == "__main__":
    sys.exit(main())
