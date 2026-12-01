import json
import math
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SUMMARY = Path("/data/summary.json")

VULNERABILITIES = tuple(f"F{i}" for i in range(1, 9))
RISKS = ("informational", "low", "medium", "high")

REPORTS = {
    "zap-report.json": "f1_f2_f3_f8",
    "zap-report-f4-f7.json": "f4_f7",
    "zap-report-f5-f6.json": "f5_f6",
}


def current_metrics():
    lines = []

    def emit(name, value, labels=""):
        if not math.isfinite(float(value)):
            raise ValueError("Invalid metric value")
        lines.append(f"{name}{labels} {value}")

    try:
        data = json.loads(
            SUMMARY.read_text(encoding="utf-8-sig")
        )

        tests = data["tests"]

        if set(tests) != set(VULNERABILITIES):
            raise ValueError("Invalid test identifiers")

        if any(
            status not in ("passed", "failed", "unknown")
            for status in tests.values()
        ):
            raise ValueError("Invalid test status")

        emit(
            "jobboard_dast_tests_passed",
            sum(v == "passed" for v in tests.values()),
        )

        emit(
            "jobboard_dast_tests_failed",
            sum(v == "failed" for v in tests.values()),
        )

        emit(
            "jobboard_dast_tests_unknown",
            sum(v == "unknown" for v in tests.values()),
        )

        emit(
            "jobboard_dast_tests_total",
            len(VULNERABILITIES),
        )

        for vulnerability in VULNERABILITIES:
            status = tests[vulnerability]

            value = {
                "passed": 1,
                "failed": 0,
                "unknown": -1,
            }[status]

            emit(
                "jobboard_dast_test_status",
                value,
                f'{{vulnerability="{vulnerability}"}}',
            )

        reports = data["zap_reports"]

        for filename, report_id in REPORTS.items():
            if filename not in reports:
                continue

            report = reports[filename]

            for risk in RISKS:
                count = report[risk]

                if type(count) is not int or count < 0:
                    raise ValueError("Invalid finding count")

                emit(
                    "jobboard_dast_zap_findings",
                    count,
                    f'{{report="{report_id}",risk="{risk}"}}',
                )

        emit(
            "jobboard_dast_zap_reports",
            sum(name in reports for name in REPORTS),
        )

        emit(
            "jobboard_dast_pipeline_success",
            int(data["pipeline_conclusion"] == "success"),
        )

        emit(
            "jobboard_dast_report_complete",
            int(data["complete"] is True),
        )

        emit(
            "jobboard_dast_scan_timestamp",
            int(data["scan_timestamp"]),
        )

        emit(
            "jobboard_dast_run_number",
            int(data["run_number"]),
        )

        emit(
            "jobboard_dast_run_id",
            int(data["run_id"]),
        )

        emit(
            "jobboard_dast_sync_timestamp",
            int(data["sync_timestamp"]),
        )

        emit("jobboard_dast_import_success", 1)

    except (OSError, ValueError, KeyError, TypeError):
        return "jobboard_dast_import_success 0\n"

    return "\n".join(lines) + "\n"



def historical_metrics():
    try:
        data = json.loads(
            Path("/app/remediation.json").read_text(
                encoding="utf-8"
            )
        )

        tests = data["tests"]

        if set(tests) != set(VULNERABILITIES):
            raise ValueError("Invalid historical evidence")

        lines = []

        before_count = 0
        after_count = 0
        fixed_count = 0

        for fid in VULNERABILITIES:
            before = tests[fid]["before"]
            after = tests[fid]["after"]

            if type(before) is not int or before not in (0, 1):
                raise ValueError("Invalid before status")

            if type(after) is not int or after not in (0, 1):
                raise ValueError("Invalid after status")

            before_count += before
            after_count += after
            fixed_count += int(before == 1 and after == 0)

            lines.append(
                'jobboard_remediation_status'
                f'{{vulnerability="{fid}",phase="before"}} '
                f'{before}'
            )

            lines.append(
                'jobboard_remediation_status'
                f'{{vulnerability="{fid}",phase="after"}} '
                f'{after}'
            )

        lines.extend([
            f"jobboard_remediation_before {before_count}",
            f"jobboard_remediation_after {after_count}",
            f"jobboard_remediation_fixed {fixed_count}",
            "jobboard_remediation_evidence_available 1",
        ])

        if before_count:
            rate = fixed_count / before_count * 100

            lines.append(
                f"jobboard_remediation_rate {rate}"
            )

        return "\n".join(lines) + "\n"

    except (OSError, ValueError, KeyError, TypeError):
        return "jobboard_remediation_evidence_available 0\n"


def metrics():
    return current_metrics() + historical_metrics()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            body = metrics().encode("utf-8")
        elif self.path == "/health":
            body = b"ok\n"
        else:
            self.send_error(404)
            return

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/plain; version=0.0.4; charset=utf-8",
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(
        ("0.0.0.0", 9105),
        Handler,
    ).serve_forever()
