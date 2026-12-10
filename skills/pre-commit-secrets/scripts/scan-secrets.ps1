#Requires -Version 5.1
[CmdletBinding()]
param([ValidateSet('staged', 'working', 'all')][string]$Mode = 'staged')
$ErrorActionPreference = 'Stop'
$OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$issues = 0
$warnings = 0

function Invoke-GitText([string[]]$Arguments) {
    $result = & git -c core.quotepath=false @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Git failed: $($Arguments[0])" }
    $result -join "`n"
}
try {
    $root = Invoke-GitText -Arguments @('rev-parse', '--show-toplevel')
    Push-Location -LiteralPath $root
    try {
        $names = switch ($Mode) {
            'staged' { Invoke-GitText -Arguments @('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z') }
            'all' { Invoke-GitText -Arguments @('ls-files', '-z') }
            'working' {
                Invoke-GitText -Arguments @('diff', '--name-only', '--diff-filter=ACMR', '-z')
                Invoke-GitText -Arguments @('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z')
                Invoke-GitText -Arguments @('ls-files', '--others', '--exclude-standard', '-z')
            }
        }
        $files = @($names | ForEach-Object { $_ -split "`0" } | Where-Object {
            $_ -and $_ -notmatch '(^|/)(node_modules|dist|build|release|coverage|test-results)/|(^|/)(pnpm-lock\.yaml|package-lock\.json|yarn\.lock|scan-secrets\.(sh|ps1))$'
        } | Sort-Object -Unique)
        $patterns = @(
            'secret_[a-zA-Z0-9]{20,}', 'ntn_[a-zA-Z0-9]{20,}',
            'ghp_[a-zA-Z0-9]{36}', 'github_pat_[a-zA-Z0-9_]{20,}',
            'sk-[a-zA-Z0-9]{20,}', 'AKIA[0-9A-Z]{16}', 'xox[baprs]-[a-zA-Z0-9-]{10,}',
            '-----BEGIN (RSA |OPENSSH |EC )?PRIVATE KEY-----',
            'mongodb(\+srv)?://[^:\s]+:[^@\s]+@', 'postgres(ql)?://[^:\s]+:[^@\s]+@', 'mysql://[^:\s]+:[^@\s]+@'
        ) -join '|'
        $suspicious = '(?i)(api[_-]?key|secret|password|token|credential)\s*[:=]\s*["''`][^"''`]{8,}["''`]'
        foreach ($file in $files) {
            if ($file -match '(?i)\.(env|pem|key|p12|pfx|crt|credentials|secrets)$|(^|/)\.env') {
                Write-Host "FAIL sensitive file: $file"
                $issues++
                continue
            }
            if ($Mode -eq 'staged') {
                $content = Invoke-GitText -Arguments @('show', ":$file")
            } else {
                $fullPath = Join-Path $root $file
                if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) { continue }
                $content = [IO.File]::ReadAllText($fullPath)
            }
            if ($content.Contains([string][char]0)) { continue }
            $lineNumber = 0
            foreach ($line in ($content -split "`n")) {
                $lineNumber++
                # Report locations only. Never print a matched credential.
                if ($line -cmatch $patterns) {
                    Write-Host "FAIL suspected credential: ${file}:$lineNumber"
                    $issues++
                } elseif ($line -match $suspicious -and $line -notmatch 'placeholder|type=.password|design-tokens|js-tokens|id-token: write') {
                    Write-Host "WARN suspicious assignment: ${file}:$lineNumber"
                    $warnings++
                }
            }
        }
        Write-Host "Scanned $($files.Count) files ($Mode): $issues failures, $warnings warnings."
        if ($issues -gt 0) { exit 1 }
        exit 0
    } finally { Pop-Location }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 2
}
