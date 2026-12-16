<style>
:root {
  --ink: #0f172a;
  --muted: #475569;
  --bg: #f8fafc;
  --card: #ffffff;
  --good: #0f766e;
  --warn: #b45309;
  --bad: #b91c1c;
  --line: #e2e8f0;
}
body { font-family: "Segoe UI", Tahoma, Arial, sans-serif; color: var(--ink); background: var(--bg); }
h1, h2, h3 { color: #0f172a; }
.small { color: var(--muted); font-size: 12px; }
.grid { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 10px; margin: 12px 0; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; }
.kpi { font-size: 24px; font-weight: 700; margin-top: 2px; }
.chip { display: inline-block; padding: 3px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.good { background: #ccfbf1; color: #115e59; }
.warn { background: #fef3c7; color: #92400e; }
.bad { background: #fee2e2; color: #991b1b; }
table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th, td { border: 1px solid var(--line); padding: 7px 8px; text-align: left; }
th { background: #f1f5f9; }
.banner { background: linear-gradient(135deg, #0f172a, #1d4ed8); color: #fff; padding: 14px; border-radius: 12px; }
</style>

<div class="banner">
  <h1 style="margin:0; color:#fff;">SonarQube Detailed Report</h1>
  <div class="small" style="color:#bfdbfe;">Date: 2026-07-20 | SonarQube URL: http://127.0.0.1:39010 | Version: 10.6.0.92116</div>
</div>

## Executive Snapshot

<div class="grid">
  <div class="card"><div class="small">Backend Gate</div><div class="kpi">OK</div><span class="chip good">COMPLIANT</span></div>
  <div class="card"><div class="small">Frontend Gate</div><div class="kpi">ERROR</div><span class="chip bad">ACTION NEEDED</span></div>
  <div class="card"><div class="small">Frontend Coverage</div><div class="kpi">15.6%</div><span class="chip warn">LOW</span></div>
  <div class="card"><div class="small">Open Issues</div><div class="kpi">0</div><span class="chip good">CLEAN</span></div>
</div>

<svg width="700" height="170" xmlns="http://www.w3.org/2000/svg">
  <rect x="0" y="0" width="700" height="170" fill="#ffffff" stroke="#e2e8f0" rx="10"/>
  <text x="18" y="28" font-size="14" fill="#334155">Frontend Quality Gate Critical Condition</text>
  <text x="18" y="50" font-size="12" fill="#64748b">new_coverage actual 2.1% vs threshold >= 80%</text>
  <rect x="18" y="62" width="664" height="24" fill="#fee2e2" rx="8"/>
  <rect x="18" y="62" width="17" height="24" fill="#ef4444" rx="8"/>
  <text x="350" y="78" font-size="12" fill="#7f1d1d" text-anchor="middle">2.1% of required 80%</text>

  <text x="18" y="114" font-size="13" fill="#334155">Issue Health</text>
  <rect x="18" y="124" width="210" height="26" fill="#ccfbf1" rx="8"/>
  <text x="123" y="141" font-size="12" fill="#115e59" text-anchor="middle">Bugs: 0</text>
  <rect x="244" y="124" width="210" height="26" fill="#ccfbf1" rx="8"/>
  <text x="349" y="141" font-size="12" fill="#115e59" text-anchor="middle">Vulnerabilities: 0</text>
  <rect x="470" y="124" width="210" height="26" fill="#ccfbf1" rx="8"/>
  <text x="575" y="141" font-size="12" fill="#115e59" text-anchor="middle">Code Smells: 0</text>
</svg>

## Quality Gate Status

| Module | Quality Gate | Compliance |
|---|---|---|
| Backend | OK | compliant |
| Frontend | ERROR | compliant |

## Metrics Table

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
| Coverage (in Sonar) | 88.0% | 15.6% |

## Frontend Gate Condition Details

| Condition | Actual | Threshold | Status |
|---|---:|---:|---|
| new_coverage | 2.1% | >= 80% | ERROR |
| new_duplicated_lines_density | 0.0% | <= 3% | OK |
| new_violations | 0 | <= 0 | OK |

## Build and Analysis Evidence

| Evidence | Value |
|---|---|
| Backend pytest execution | 27 passed, 0 failed |
| Backend coverage import | 87.99% (586 / 666 lines) |
| Frontend local vitest coverage | Statements 91.42%, Lines 93.33% |
| Frontend Sonar coverage | 15.6% |
| LCOV path | frontend/coverage/lcov.info |

## Recommendations

1. Add targeted tests in Sonar new-code scope to raise new_coverage from 2.1% to >= 80%.
2. Keep split scan workflow for backend/frontend for stable analysis.
3. Keep token-based auth as primary method for scanner execution.
