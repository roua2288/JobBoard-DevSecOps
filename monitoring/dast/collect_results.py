import json
import re
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path("monitoring/dast/runtime")

CHECKS = {
    "F1": (
        "dast-authenticated.txt",
        [
            "PASS - F1 apostrophe handled correctly",
            "PASS - F1 private job confidentiality",
            "PASS - F1 normal search and confidentiality",
        ],
    ),
    "F2": (
        "dast-authenticated.txt",
        [
            "PASS - F2 HTML escaping",
            "PASS - F2 Content Security Policy",
            "PASS - F2 safe HTML rendering",
        ],
    ),
    "F3": ("dast-f3-f8.txt", ["PASS F3 :"]),
    "F4": (
        "dast-authenticated-f4-f7.txt",
        ["F4 ", "HTTP 400", "HTTP 302"],
    ),
    "F5": (
        "dast-authenticated-f5-f6.txt",
        [
            "PASS - F5 POST /profile without CSRF token rejected (400)",
            "PASS - F5 profile unchanged after forged request",
            "PASS - F5 POST /profile with valid token accepted (302)",
        ],
    ),
    "F6": (
        "dast-authenticated-f5-f6.txt",
        [
            "PASS - F6 five wrong passwords answered with 401",
            "PASS - F6 sixth attempt with the CORRECT password blocked (429)",
            "PASS - F6 no session created while blocked",
        ],
    ),
    "F7": (
        "dast-authenticated-f4-f7.txt",
        ["F7 ", "HTTP 400", "enregistr"],
    ),
    "F8": ("dast-f3-f8.txt", ["PASS F8 :"]),
}


def read_report(directory, name):
    files = list(directory.rglob(name))
    if len(files) != 1:
        return None
    return files[0].read_text(encoding="utf-8-sig")


def test_status(directory, vulnerability):
    name, expected = CHECKS[vulnerability]
    content = read_report(directory, name)

    if content is None:
        return "unknown"

    lines = content.splitlines()

    for line in lines:
        explicit_failure = re.search(
            rf"^(?:FAIL|FAILED|ERROR|ECHEC)\b.*\b{vulnerability}\b",
            line.strip(),
            re.IGNORECASE,
        )

        assertion_failure = re.search(
            rf"^AssertionError:.*\b{vulnerability}\b",
            line.strip(),
            re.IGNORECASE,
        )

        if explicit_failure or assertion_failure:
            return "failed"

    if vulnerability in ("F4", "F7"):
        relevant = [
            line for line in lines
            if re.match(rf"^APR.S {vulnerability} ", line)
        ]

        if len(relevant) != 1:
            return "unknown"

        if not re.search(r"^OK:\s*8 failles", content, re.MULTILINE):
            return "unknown"

        line = relevant[0]

        if vulnerability == "F4":
            codes = re.findall(r"HTTP (\d{3})", line)

            verified = codes == ["400", "302"]

        else:
            codes = re.findall(r"HTTP (\d{3})", line)

            verified = (
                codes == ["400"]
                and line.rstrip().endswith("=0")
            )

        return "passed" if verified else "unknown"

    if name == "dast-authenticated.txt":
        if "PASS - Authenticated session" not in lines:
            return "unknown"

    if name == "dast-authenticated-f5-f6.txt":
        if "PASS - Authenticated session" not in lines:
            return "unknown"

    if vulnerability in ("F3", "F8"):
        matches = [
            line for line in lines
            if line.startswith(expected[0])
        ]

        return "passed" if len(matches) == 1 else "unknown"

    if all(marker in lines for marker in expected):
        return "passed"

    return "unknown"


def parse_zap(path):
    report = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    sites = report.get("site")

    if not isinstance(sites, list) or not sites:
        raise ValueError("Invalid ZAP report")

    findings = {
        "informational": 0,
        "low": 0,
        "medium": 0,
        "high": 0,
    }

    risk_codes = {
        "0": "informational",
        "1": "low",
        "2": "medium",
        "3": "high",
    }

    seen = set()

    for site in sites:
        alerts = site.get("alerts")

        if not isinstance(alerts, list):
            raise ValueError("Missing ZAP alerts")

        for alert in alerts:
            risk = risk_codes.get(str(alert.get("riskcode")))

            if risk is None:
                raise ValueError("Unknown ZAP risk code")

            plugin = alert.get("pluginid") or alert.get("alertRef")

            if not plugin:
                raise ValueError("Missing ZAP rule identifier")

            key = (str(plugin), risk)

            if key not in seen:
                findings[risk] += 1
                seen.add(key)

    return findings


def collect(directory):
    metadata = json.loads(
        (directory / "run-metadata.json").read_text(
            encoding="utf-8-sig"
        )
    )

    tests = {
        vulnerability: test_status(directory, vulnerability)
        for vulnerability in CHECKS
    }

    zap_reports = {}

    expected_reports = [
        "zap-report.json",
        "zap-report-f4-f7.json",
        "zap-report-f5-f6.json",
    ]

    for name in expected_reports:
        matches = list(directory.rglob(name))

        if len(matches) == 1:
            zap_reports[name] = parse_zap(matches[0])

    complete = (
        len(zap_reports) == 3
        and all(status != "unknown" for status in tests.values())
    )

    return {
        "run_id": metadata["databaseId"],
        "run_number": metadata["number"],
        "commit": metadata["headSha"],
        "pipeline_conclusion": metadata["conclusion"],
        "scan_timestamp": int(
            datetime.fromisoformat(
                metadata["createdAt"].replace("Z", "+00:00")
            ).timestamp()
        ),
        "tests": tests,
        "passed": sum(v == "passed" for v in tests.values()),
        "failed": sum(v == "failed" for v in tests.values()),
        "unknown": sum(v == "unknown" for v in tests.values()),
        "zap_reports": zap_reports,
        "zap_reports_count": len(zap_reports),
        "complete": complete,
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: collect_results.py RUN_DIRECTORY")

    directory = Path(sys.argv[1])
    result = collect(directory)

    ROOT.mkdir(parents=True, exist_ok=True)

    target = ROOT / "summary.json"
    temporary = ROOT / "summary.tmp"

    temporary.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    temporary.replace(target)

    print(json.dumps(result, indent=2))

    if not result["complete"]:
        raise SystemExit("Incomplete DAST evidence")

    print("DAST_SUMMARY_READY")


if __name__ == "__main__":
    main()
