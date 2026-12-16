param(
    [string]$SonarHostUrl = $env:SONAR_HOST_URL,
    [string]$SonarToken = $env:SONAR_TOKEN,
    [string]$ProjectBaseDir = ".",
    [switch]$SplitScan,
    [switch]$SkipBackendTests
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($SonarHostUrl)) {
    throw "SONAR_HOST_URL is required. Pass -SonarHostUrl or set SONAR_HOST_URL."
}

if ([string]::IsNullOrWhiteSpace($SonarToken)) {
    throw "SONAR_TOKEN is required. Pass -SonarToken or set SONAR_TOKEN."
}

$scannerCmd = Get-Command sonar-scanner -ErrorAction SilentlyContinue
if (-not $scannerCmd) {
    throw "sonar-scanner command not found in PATH. Install SonarScanner CLI and retry."
}

Push-Location $ProjectBaseDir
try {
    if ($SplitScan) {
        if (-not $SkipBackendTests) {
            Push-Location "backend"
            try {
                # Keep reports fresh and generate app-scoped coverage to avoid ambiguous Sonar mappings.
                python -m pytest tests --cov=app --cov-report=xml:coverage-app.xml --cov-report=xml:coverage.xml --junitxml=test-results.xml
            }
            finally {
                Pop-Location
            }
        }

        # Backend scan: run from backend/app to avoid locked .pytest_cache directory
        Push-Location "backend\app"
        try {
            $coveragePath = $null
            $coverageCandidate = Resolve-Path "..\coverage-app.xml" -ErrorAction SilentlyContinue
            if ($coverageCandidate) {
                $coveragePath = $coverageCandidate.Path
            }
            if (-not $coveragePath) {
                $coverageCandidate = Resolve-Path "..\coverage.xml" -ErrorAction SilentlyContinue
                if ($coverageCandidate) {
                    $coveragePath = $coverageCandidate.Path
                }
            }
            $testResultPath = $null
            $testResultCandidate = Resolve-Path "..\test-results.xml" -ErrorAction SilentlyContinue
            if ($testResultCandidate) {
                $testResultPath = $testResultCandidate.Path
            }
            $backendArgs = @(
                "-Dsonar.projectKey=poc-01-loan-application-backend",
                "-Dsonar.projectName=POC 01 Loan Application Management Backend",
                "-Dsonar.projectVersion=1.0.1",
                "-Dsonar.sources=.",
                "-Dsonar.sourceEncoding=UTF-8",
                "-Dsonar.python.version=3.11",
                "-Dsonar.exclusions=**/venv/**,**/node_modules/**,**/__pycache__/**,**/.pytest_cache/**,**/*.db,**/dist/**,**/build/**",
                "-Dsonar.host.url=$SonarHostUrl",
                "-Dsonar.token=$SonarToken"
            )
            if ($coveragePath) {
                $backendArgs += "-Dsonar.python.coverage.reportPaths=$coveragePath"
            }
            else {
                Write-Warning "No backend coverage report found (expected backend/coverage-app.xml or backend/coverage.xml). Coverage may appear as 0%."
            }
            if ($testResultPath) {
                $backendArgs += "-Dsonar.python.xunit.reportPath=$testResultPath"
            }
            & sonar-scanner @backendArgs
        }
        finally {
            Pop-Location
        }

        Push-Location "frontend"
        try {
            & sonar-scanner "-Dsonar.host.url=$SonarHostUrl" "-Dsonar.token=$SonarToken" "-Dsonar.javascript.node.maxspace=2048"
        }
        finally {
            Pop-Location
        }
    }
    else {
        & sonar-scanner "-Dsonar.host.url=$SonarHostUrl" "-Dsonar.token=$SonarToken"
    }
}
finally {
    Pop-Location
}
