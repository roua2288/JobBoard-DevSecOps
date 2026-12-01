import argparse
import json
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

from collect_results import collect

REPO = "roua2288/JobBoard-DevSecOps"

ROOT = Path(__file__).resolve().parent / "runtime"
PUBLISHED = ROOT.parent / "published"
SUMMARY = PUBLISHED / "summary.json"

ARTIFACTS = (
    "f1-f2-dast-report",
    "f4-f7-dast-report",
    "f5-f6-dast-report",
)


def gh(*args):
    return subprocess.run(
        ["gh", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
    )


def publish(data):
    PUBLISHED.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=PUBLISHED,
        delete=False,
        suffix=".tmp",
    ) as f:
        json.dump(data, f, indent=2)
        temporary = Path(f.name)

    try:
        temporary.replace(SUMMARY)
    finally:
        temporary.unlink(missing_ok=True)


def latest_run():
    result = gh(
        "run", "list",
        "--repo", REPO,
        "--workflow", "security.yml",
        "--branch", "main",
        "--event", "push",
        "--status", "completed",
        "--limit", "1",
        "--json",
        "databaseId,number,headSha,conclusion,createdAt,updatedAt",
    )

    if result.returncode != 0:
        raise RuntimeError("GitHub API unavailable")

    runs = json.loads(result.stdout)

    if not runs:
        raise RuntimeError("No completed pipeline found")

    return runs[0]


def fallback(run):
    return {
        "run_id": run["databaseId"],
        "run_number": run["number"],
        "commit": run["headSha"],
        "pipeline_conclusion": run["conclusion"],
        "scan_timestamp": int(
            datetime.fromisoformat(
                run["createdAt"].replace("Z", "+00:00")
            ).timestamp()
        ),
        "tests": {
            f"F{i}": "unknown"
            for i in range(1, 9)
        },
        "passed": 0,
        "failed": 0,
        "unknown": 8,
        "zap_reports": {},
        "zap_reports_count": 0,
        "complete": False,
    }


def synchronize():
    ROOT.mkdir(parents=True, exist_ok=True)

    run = latest_run()
    run_id = str(run["databaseId"])

    if SUMMARY.exists():
        try:
            previous = json.loads(
                SUMMARY.read_text(encoding="utf-8-sig")
            )

            if (
                str(previous.get("run_id")) == run_id
                and previous.get("pipeline_updated_at")
                    == run["updatedAt"]
                and previous.get("complete") is True
            ):
                previous["sync_timestamp"] = int(time.time())
                publish(previous)
                print("NO_NEW_DAST_RUN", flush=True)
                return True

        except (OSError, ValueError):
            pass

    print(
        f"Importing pipeline #{run['number']}: "
        f"{run['conclusion']}",
        flush=True,
    )

    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        directory = Path(tmp)

        (directory / "run-metadata.json").write_text(
            json.dumps(run),
            encoding="utf-8",
        )

        missing = []

        for artifact in ARTIFACTS:
            result = gh(
                "run", "download", run_id,
                "--repo", REPO,
                "--name", artifact,
                "--dir", str(directory / artifact),
            )

            if result.returncode == 0:
                print(f"DOWNLOADED: {artifact}", flush=True)
            else:
                missing.append(artifact)
                print(f"UNAVAILABLE: {artifact}", flush=True)

        try:
            summary = collect(directory)
        except (OSError, ValueError, KeyError, TypeError):
            summary = fallback(run)
            print("REPORT_PARSE_ERROR", flush=True)

        if missing:
            summary["complete"] = False

        summary["missing_artifacts"] = missing
        summary["pipeline_updated_at"] = run["updatedAt"]
        summary["sync_timestamp"] = int(time.time())

        publish(summary)

    print(
        f"Pipeline: {summary['run_number']} | "
        f"Passed: {summary['passed']} | "
        f"Failed: {summary['failed']} | "
        f"Unknown: {summary['unknown']} | "
        f"ZAP reports: {summary['zap_reports_count']}",
        flush=True,
    )

    print("DAST_SYNC_OK", flush=True)
    return True


def safe_sync():
    try:
        return synchronize()

    except Exception as exc:
        publish({
            "sync_error": True,
            "sync_timestamp": int(time.time()),
        })

        print(
            f"DAST_SYNC_ERROR: {type(exc).__name__}",
            flush=True,
        )

        return False


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--watch",
        action="store_true",
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=300,
    )

    args = parser.parse_args()

    if args.interval < 60:
        parser.error("Minimum interval is 60 seconds")

    if not args.watch:
        raise SystemExit(0 if safe_sync() else 1)

    print("DAST_AUTO_SYNC_RUNNING", flush=True)

    try:
        while True:
            safe_sync()
            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("DAST_AUTO_SYNC_STOPPED", flush=True)


if __name__ == "__main__":
    main()
