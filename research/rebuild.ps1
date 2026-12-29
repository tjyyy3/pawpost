param([string]$Data = "$PSScriptRoot/../.cache")
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
python -B "$PSScriptRoot/assemble.py" --data "$Data"
if ($LASTEXITCODE -ne 0) { throw "Raw tables did not match" }
python -B "$PSScriptRoot/study.py" "$Data/scores.csv" "$Data/results"
if ($LASTEXITCODE -ne 0) { throw "Quick model failed" }
python -B "$PSScriptRoot/study.py" "$Data/detail-table.csv" "$Data/detail-results" --mode detail
if ($LASTEXITCODE -ne 0) { throw "Detail model failed" }
Copy-Item -LiteralPath "$Data/results/quality.js" -Destination "$root/web/quality.js"
Copy-Item -LiteralPath "$Data/results/results.json" -Destination "$PSScriptRoot/results.json"
Copy-Item -LiteralPath "$Data/detail-results/quality.js" -Destination "$root/web/detail-quality.js"
Copy-Item -LiteralPath "$Data/detail-results/results.json" -Destination "$PSScriptRoot/detail-results.json"
python -B "$root/tests/model_check.py" --data "$Data"
if ($LASTEXITCODE -ne 0) { throw "Model parity check failed" }
