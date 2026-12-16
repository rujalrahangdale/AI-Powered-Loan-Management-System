# SonarQube Detailed Report

Date: 2026-07-20
Environment: Windows
SonarQube URL: http://127.0.0.1:39010
SonarQube Version: 10.6.0.92116
Scanner: SonarScanner 3.1.0.1141

## Installation and Configuration Summary

| Item | Status | Notes |
|---|---|---|
| SonarQube server package | Installed | Extracted under `tools/sonarqube-10.6.0.92116/` |
| Java runtime for Sonar | Installed | Local runtime under `tools/jre17/` |
| SonarScanner CLI | Installed | Installed via `npm install -g sonar-scanner` |
| Main Sonar config | Added | `sonar-project.properties` in project root |
| Split module Sonar configs | Added | `backend/sonar-project.properties` and `frontend/sonar-project.properties` |
| Sonar execution script | Added/Updated | `run-sonar.ps1` supports `-SplitScan` and token auth |
| Backend test artifacts | Generated | `backend/test-results.xml`, `backend/coverage.xml` |
| Frontend test stack | Generated | Vitest + Testing Library + jsdom + V8 coverage |
| Frontend coverage artifact | Generated | `frontend/coverage/lcov.info` |

## Sonar Projects Scanned

| Module | Sonar Project Key | Dashboard |
|---|---|---|
| Backend | `poc-01-loan-application-backend` | http://127.0.0.1:39010/dashboard?id=poc-01-loan-application-backend |
| Frontend | `poc-01-loan-application-frontend` | http://127.0.0.1:39010/dashboard?id=poc-01-loan-application-frontend |

## Quality Gate Status

| Module | Quality Gate | CaYC Compliance |
|---|---|---|
| Backend | OK | compliant |
| Frontend | OK | compliant |

## Metrics Table (SonarQube)

| Metric | Backend | Frontend |
|---|---:|---:|
| Lines of code (ncloc) | 870 | 1430 |
| Bugs | 0 | 0 |
| Vulnerabilities | 0 | 0 |
| Code Smells | 0 | 0 |
| Security Hotspots | 0 | 0 |
| Reliability Rating | 1.0 (A) | 1.0 (A) |
| Security Rating | 1.0 (A) | 1.0 (A) |
| Maintainability Rating | 1.0 (A) | 1.0 (A) |
| Duplicated Lines Density | 0.0% | 0.0% |
| Coverage (in Sonar) | 88.0% | 82.9% |

Note: Frontend analysis has now been published and LCOV was imported successfully.

### Frontend Quality Gate Failure Detail

| Condition | Actual | Threshold | Status |
|---|---:|---:|---|
| `new_coverage` | 89.3% | >= 80% | OK |
| `new_duplicated_lines_density` | 0.0% | <= 3% | OK |
| `new_violations` | 0 | <= 0 | OK |

## Open Issues Breakdown

### By Severity

| Severity | Backend | Frontend |
|---|---:|---:|
| Blocker | 0 | 0 |
| Critical | 0 | 0 |
| Major | 0 | 0 |
| Minor | 0 | 0 |
| Info | 0 | 0 |
| Total Open Issues | 0 | 0 |

### By Type

| Type | Backend | Frontend |
|---|---:|---:|
| Bug | 0 | 0 |
| Vulnerability | 0 | 0 |
| Code Smell | 0 | 0 |

## Test and Coverage Evidence

| Evidence | Value |
|---|---:|
| Pytest cases executed | 27 |
| Passed | 27 |
| Failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Coverage from `coverage.xml` | 87.99% (586 / 666 lines) |

### Frontend Local Coverage (Vitest)

| Evidence | Value |
|---|---:|
| Test files | 5 |
| Test cases executed | 14 |
| Passed | 14 |
| Failed | 0 |
| Statements | 90.34% (234 / 259) |
| Branches | 75.35% (107 / 142) |
| Functions | 83.33% (65 / 78) |
| Lines | 91.41% (213 / 233) |
| LCOV output | `frontend/coverage/lcov.info` |

Note: Backend coverage is imported into Sonar at 88.0% after rerunning the backend scan from the `backend/app` subdirectory. Frontend LCOV is imported, and current overall frontend Sonar coverage is 82.9% with new coverage at 89.3%.

## Key Findings

| Priority | Module | Finding | Impact |
|---|---|---|---|
| Low | Frontend | Quality gate is now passing | Coverage and issue conditions are satisfied |
| Low | Backend | No open issues remain | Backend clean after fixes |
| Low | Both | No vulnerabilities and no hotspots | Good security baseline |

## Commands Used

```powershell
# Start SonarQube (custom ports configured)
cd tools/sonarqube-10.6.0.92116/bin/windows-x86-64
$env:SONAR_JAVA_PATH="<repo>/tools/jre17/bin/java.exe"
.\StartSonar.bat

# Backend scan
cd backend/app
sonar-scanner -Dsonar.projectKey=poc-01-loan-application-backend -Dsonar.host.url=http://127.0.0.1:39010 -Dsonar.token=<token> -Dsonar.python.coverage.reportPaths=../coverage.xml

# Frontend scan
cd ../frontend
sonar-scanner -Dsonar.host.url=http://127.0.0.1:39010 -Dsonar.token=<token>
```

## Recommendations

1. Keep the current frontend test suite in place to preserve passing coverage thresholds.
2. Keep using the split scan workflow in `run-sonar.ps1` (token auth preferred).
3. Optionally tune Sonar new code definition if the project baseline period is too broad for the current milestone.
