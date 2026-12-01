# JobBoard - DAST Monitoring Integration

## Objective

Integration of section 4.6 dynamic security testing
with section 4.7 security observability.

## Architecture

GitHub Actions -> DAST artifacts -> Python synchronization
-> normalized JSON -> DAST Exporter -> Prometheus -> Grafana.

Historical remediation evidence is exported independently
from the current DAST results.

## Components

- collect_results.py: DAST and ZAP report parsing.
- sync_results.py: GitHub Actions synchronization.
- exporter.py: Prometheus metrics exposition.
- remediation.json: validated historical evidence.
- compose.dast.yaml: isolated non-root exporter.

## Grafana dashboards

- Security Operations: 12 panels.
- DAST Security: 25 panels.
- Vulnerability Remediation: 35 panels and rows.

## Prerequisites

- Docker Desktop and Docker Compose.
- Python virtual environment.
- GitHub CLI authenticated with repository access.

## Start monitoring

From the repository root:

    powershell -ExecutionPolicy Bypass -File scripts/start-monitoring.ps1

Authenticate GitHub CLI if necessary:

    gh auth login

Import the latest completed main pipeline:

    python monitoring/dast/sync_results.py

Enable continuous synchronization:

    python monitoring/dast/sync_results.py --watch --interval 300

Keep the synchronization process running.

## Access

- JobBoard: http://localhost:8000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

Dashboards:

- /d/jobboard-security
- /d/jobboard-dast-security
- /d/jobboard-remediation

## Validation results

GitHub Actions pipeline number 24.
Run ID: 46560219149.
Commit: 50f14e8.

- Eight targeted DAST scenarios passed.
- Zero failed and zero unknown scenarios.
- Three ZAP baseline JSON reports imported.
- Each report contains four informational and three low
  risk alert types.
- No medium or high risk findings in these reports.
- 17 DAST monitoring Python tests passed.
- 50 total project Python tests passed.
- Eight DAST alert scenarios validated with promtool.
- Twelve Prometheus alert rules configured in total.

## Live monitoring incident exercise

The DAST exporter was temporarily stopped.

Prometheus detected exporter unavailability and
raised JobBoardDASTExporterDown.

After restarting the exporter, the alert returned
to inactive and metric collection recovered.

Evidence:

- evidence/dast-monitoring/exporter-down-firing.json
- evidence/dast-monitoring/exporter-down-resolved.json

This exercise validates monitoring availability,
not the discovery of a new application vulnerability.

## Historical remediation

Source: evidence/F1-F8-before-after.txt.
Evidence commit: fd1cc19.
Historical test date: 2026-11-29T18:00:15Z.

Before: commit 4374948.
After: commit ce7378f with additional local changes.

The eight targeted vulnerabilities were exploited
before remediation and neutralized afterwards.

The historical remediation rate is 100 percent
for these eight scenarios only.

Historical evidence and current DAST results
are presented separately.

## Security controls

- Exporter runs as a non-root user.
- Read-only container filesystem and mounts.
- Linux capabilities dropped.
- No public exporter port.
- No GitHub credentials inside the exporter.
- Raw reports excluded from Git.
- Normalized data separated from raw artifacts.
- Synchronization heartbeat.
- Historical evidence SHA-256 recorded.

## Automated validation

Run all Python tests:

    python -m pytest -q

GitHub Actions:

- security.yml runs all Python security tests.
- monitoring.yml validates the three dashboard JSON
  files and Prometheus alert rules.

## Limitations

- Synchronization requires a running Python process.
- Only the latest completed main push pipeline is
  synchronized at each polling cycle.
- Intermediate runs may be missed.
- ZAP baseline is passive and is not an explicitly
  authenticated ZAP scan.
- Custom HTTP DAST checks use authenticated sessions.
- Unidentified assertion failures may produce UNKNOWN.
- Historical evidence is not a live scan.
- No external alert notification service is configured.
- A clean installation has not yet been fully tested.
- Remote CI validation must be confirmed after pushing.

Passing targeted tests does not guarantee that the
application is free of all vulnerabilities.
