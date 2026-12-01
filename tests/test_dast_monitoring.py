import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def load_module(name):
    path = ROOT / "monitoring" / "dast" / f"{name}.py"

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


collector = load_module("collect_results")
exporter = load_module("exporter")


def write_report(directory, filename, lines):
    path = directory / filename

    path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    return path


def test_missing_report_is_unknown(tmp_path):
    assert collector.test_status(tmp_path, "F1") == "unknown"


def test_complete_authenticated_f1(tmp_path):
    name, markers = collector.CHECKS["F1"]

    write_report(
        tmp_path,
        name,
        ["PASS - Authenticated session", *markers],
    )

    assert collector.test_status(tmp_path, "F1") == "passed"


def test_partial_f1_is_unknown(tmp_path):
    name, markers = collector.CHECKS["F1"]

    write_report(
        tmp_path,
        name,
        ["PASS - Authenticated session", markers[0]],
    )

    assert collector.test_status(tmp_path, "F1") == "unknown"


def test_missing_authentication_is_unknown(tmp_path):
    name, markers = collector.CHECKS["F1"]

    write_report(tmp_path, name, markers)

    assert collector.test_status(tmp_path, "F1") == "unknown"


def test_explicit_failure_overrides_pass(tmp_path):
    name, markers = collector.CHECKS["F1"]

    write_report(
        tmp_path,
        name,
        [
            "PASS - Authenticated session",
            *markers,
            "FAIL F1",
        ],
    )

    assert collector.test_status(tmp_path, "F1") == "failed"


def test_f3_assertion_failure(tmp_path):
    write_report(
        tmp_path,
        "dast-f3-f8.txt",
        ["AssertionError: F3 access validation failed"],
    )

    assert collector.test_status(tmp_path, "F3") == "failed"
    assert collector.test_status(tmp_path, "F8") == "unknown"


def test_traceback_is_not_a_pass(tmp_path):
    name, markers = collector.CHECKS["F2"]

    write_report(
        tmp_path,
        name,
        [
            "PASS - Authenticated session",
            *[f'print("{marker}")' for marker in markers],
        ],
    )

    assert collector.test_status(tmp_path, "F2") == "unknown"


def test_f4_requires_success_summary(tmp_path):
    write_report(
        tmp_path,
        "dast-authenticated-f4-f7.txt",
        ["APRES F4 registration HTTP 400, metrics HTTP 302"],
    )

    assert collector.test_status(tmp_path, "F4") == "unknown"


def test_f4_validated(tmp_path):
    write_report(
        tmp_path,
        "dast-authenticated-f4-f7.txt",
        [
            "APRES F4 registration HTTP 400, metrics HTTP 302",
            "OK: 8 failles neutralisees",
        ],
    )

    assert collector.test_status(tmp_path, "F4") == "passed"


def test_f7_validated(tmp_path):
    write_report(
        tmp_path,
        "dast-authenticated-f4-f7.txt",
        [
            "APRES F7 upload HTTP 400, files=0",
            "OK: 8 failles neutralisees",
        ],
    )

    assert collector.test_status(tmp_path, "F7") == "passed"


def test_f7_wrong_result_is_unknown(tmp_path):
    write_report(
        tmp_path,
        "dast-authenticated-f4-f7.txt",
        [
            "APRES F7 upload HTTP 400, files=10",
            "OK: 8 failles neutralisees",
        ],
    )

    assert collector.test_status(tmp_path, "F7") == "unknown"


def test_zap_duplicate_rules_not_counted_twice(tmp_path):
    path = tmp_path / "zap-report.json"

    path.write_text(json.dumps({
        "site": [{
            "alerts": [
                {"pluginid": "10001", "riskcode": "1"},
                {"pluginid": "10001", "riskcode": "1"},
                {"pluginid": "10002", "riskcode": "3"},
            ]
        }]
    }), encoding="utf-8")

    result = collector.parse_zap(path)

    assert result["low"] == 1
    assert result["high"] == 1


def test_invalid_zap_report(tmp_path):
    path = tmp_path / "zap-report.json"
    path.write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError):
        collector.parse_zap(path)


def test_exporter_missing_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(
        exporter,
        "SUMMARY",
        tmp_path / "missing.json",
    )

    result = exporter.current_metrics()

    assert "jobboard_dast_import_success 0" in result
    assert "jobboard_dast_tests_passed" not in result


def test_exporter_invalid_summary(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"
    path.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(exporter, "SUMMARY", path)

    assert (
        exporter.current_metrics()
        == "jobboard_dast_import_success 0\n"
    )


def test_exporter_valid_summary(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"

    data = {
        "tests": {
            f"F{i}": "passed"
            for i in range(1, 9)
        },
        "zap_reports": {},
        "pipeline_conclusion": "success",
        "complete": False,
        "scan_timestamp": 100,
        "sync_timestamp": 200,
        "run_number": 1,
        "run_id": 1,
    }

    data["tests"]["F3"] = "failed"
    data["tests"]["F8"] = "unknown"

    path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    monkeypatch.setattr(exporter, "SUMMARY", path)

    result = exporter.current_metrics()

    assert "jobboard_dast_tests_passed 6" in result
    assert "jobboard_dast_tests_failed 1" in result
    assert "jobboard_dast_tests_unknown 1" in result
    assert "jobboard_dast_import_success 1" in result
    assert "jobboard_dast_report_complete 0" in result


def test_exporter_invalid_status(tmp_path, monkeypatch):
    path = tmp_path / "summary.json"

    path.write_text(
        json.dumps({
            "tests": {
                f"F{i}": "invalid"
                for i in range(1, 9)
            }
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(exporter, "SUMMARY", path)

    assert "jobboard_dast_import_success 0" in (
        exporter.current_metrics()
    )
