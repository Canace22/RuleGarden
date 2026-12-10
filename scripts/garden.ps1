#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('init', 'sync')][string]$Command,
    [Parameter(Mandatory = $true, Position = 1)][string]$Target,
    [string[]]$ExcludeSkill = @()
)
$ErrorActionPreference = 'Stop'
$gardenRoot = Split-Path -Parent $PSScriptRoot

function Write-Report([string]$Action, [string]$Path) {
    Write-Host "$Action`t$Path"
}
function Assert-PlainDirectory([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        $item = Get-Item -LiteralPath $Path -Force
        if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Expected a normal directory (no junction/symlink): $Path"
        }
    }
}
function Copy-IfMissing([string]$Source, [string]$Destination) {
    if (Test-Path -LiteralPath $Destination) {
        Write-Report 'Skipped (exists)' $Destination
        return
    }
    New-Item -ItemType Directory -Path (Split-Path -Parent $Destination) -Force | Out-Null
    Copy-Item -LiteralPath $Source -Destination $Destination -Recurse
    Write-Report 'Added' $Destination
}
function Get-TreeSignature([string]$Path) {
    $base = [IO.Path]::GetFullPath($Path).TrimEnd('\', '/')
    @(Get-ChildItem -LiteralPath $Path -Force -Recurse | Sort-Object FullName | ForEach-Object {
        if ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Refusing to traverse a junction/symlink: $($_.FullName)"
        }
        $relative = $_.FullName.Substring($base.Length)
        if ($_.PSIsContainer) { "D:$relative" }
        else { "F:$relative`:$((Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash)" }
    }) -join "`n"
}
function Add-ClaudeAdapters([IO.DirectoryInfo[]]$Skills) {
    $claudeDir = Join-Path $targetRoot '.claude'
    $claudeSkills = Join-Path $claudeDir 'skills'
    Assert-PlainDirectory $claudeDir
    if (Test-Path -LiteralPath $claudeSkills) {
        $item = Get-Item -LiteralPath $claudeSkills -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            Write-Report 'Skipped (existing link)' $claudeSkills
            return
        }
    }
    Assert-PlainDirectory $claudeSkills
    foreach ($skill in $Skills) {
        $adapterDir = Join-Path $claudeSkills $skill.Name
        if (Test-Path -LiteralPath $adapterDir) {
            Write-Report 'Skipped (exists)' $adapterDir
            continue
        }
        $source = Join-Path $skill.FullName 'SKILL.md'
        $content = [IO.File]::ReadAllText($source)
        $frontmatter = [regex]::Match($content, '(?s)\A---\r?\n.*?\r?\n---')
        if (-not $frontmatter.Success) { throw "Missing skill frontmatter: $source" }
        New-Item -ItemType Directory -Path $adapterDir -Force | Out-Null
        $pointer = $frontmatter.Value + "`n`nRead [SKILL.md](../../../.agents/skills/$($skill.Name)/SKILL.md) before proceeding.`n"
        [IO.File]::WriteAllText((Join-Path $adapterDir 'SKILL.md'), $pointer, [Text.UTF8Encoding]::new($false))
        Write-Report 'Added (adapter)' $adapterDir
    }
}
try {
    if (-not (Test-Path -LiteralPath $Target -PathType Container)) { throw "Directory not found: $Target" }
    $targetRoot = (Get-Item -LiteralPath $Target).FullName
    $skillsDir = Join-Path $targetRoot '.agents/skills'
    Assert-PlainDirectory (Join-Path $targetRoot '.agents')
    Assert-PlainDirectory $skillsDir
    $allSkills = @(Get-ChildItem -LiteralPath (Join-Path $gardenRoot 'skills') -Directory)
    foreach ($name in $ExcludeSkill) {
        if ($name -notin $allSkills.Name) { throw "Unknown shared skill: $name" }
    }
    $skills = @($allSkills | Where-Object { $_.Name -notin $ExcludeSkill })
    if ($Command -eq 'init') {
        $agentsExisted = Test-Path -LiteralPath (Join-Path $targetRoot 'AGENTS.md')
        Copy-IfMissing (Join-Path $gardenRoot 'template/AGENTS.md') (Join-Path $targetRoot 'AGENTS.md')
        Copy-IfMissing (Join-Path $gardenRoot 'template/CLAUDE.md') (Join-Path $targetRoot 'CLAUDE.md')
        Copy-IfMissing (Join-Path $gardenRoot 'template/.agents/skills/README.md') (Join-Path $skillsDir 'README.md')
        foreach ($skill in $skills) {
            Copy-IfMissing $skill.FullName (Join-Path $skillsDir $skill.Name)
        }
        Add-ClaudeAdapters $skills
        if ($agentsExisted) {
            Write-Host 'AGENTS.md was preserved. Merge the Skills section from template/AGENTS.md and check the skill index for excluded skills.'
        } else {
            Write-Host 'Next: fill in the project overview, commands and entry points in AGENTS.md; check the skill index for excluded skills.'
        }
    } else {
        if (-not (Test-Path -LiteralPath $skillsDir -PathType Container)) { throw 'No .agents/skills directory. Run init first.' }
        foreach ($skill in $skills) {
            $destination = Join-Path $skillsDir $skill.Name
            if (-not (Test-Path -LiteralPath $destination)) {
                Write-Report 'Skipped (not installed)' $destination
                continue
            }
            Assert-PlainDirectory $destination
            $sourceSignature = Get-TreeSignature $skill.FullName
            $destinationSignature = Get-TreeSignature $destination
            if ($sourceSignature -eq $destinationSignature) {
                Write-Report 'Up to date' $destination
                continue
            }
            # Verify the absolute target immediately before recursive removal.
            $expectedParent = [IO.Path]::GetFullPath($skillsDir).TrimEnd('\', '/')
            $resolvedDestination = (Get-Item -LiteralPath $destination).FullName
            if ((Split-Path -Parent $resolvedDestination) -ne $expectedParent -or $skill.Name -ne (Split-Path -Leaf $resolvedDestination)) {
                throw "Unsafe sync target: $resolvedDestination"
            }
            Remove-Item -LiteralPath $resolvedDestination -Recurse -Force
            Copy-Item -LiteralPath $skill.FullName -Destination $resolvedDestination -Recurse
            Write-Report 'Updated' $destination
        }
        Write-Host 'Only installed shared skills were synced. Review git diff before committing.'
    }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
