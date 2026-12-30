<#
  End-to-end test of install.ps1 against a fake game folder (synthetic files only, no game data).
  Runs on Windows PowerShell 5.1 and PowerShell 7 (Windows or Linux).

    ./tools/selftest.ps1 [-Shell powershell|pwsh]    # -Shell: which PowerShell runs the installer
#>
param([string]$Shell = '')

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$onWindows = ($env:OS -eq 'Windows_NT')
if (-not $Shell) { $Shell = if ($PSVersionTable.PSEdition -eq 'Core') { 'pwsh' } else { 'powershell' } }

$t = Join-Path ([IO.Path]::GetTempPath()) ('hyperactive-selftest-' + [Guid]::NewGuid().ToString('N'))
$py = if ($onWindows) { 'python' } else { 'python3' }
& $py -I (Join-Path $root 'tools/make_fixture.py') $t
if ($LASTEXITCODE) { throw 'make_fixture.py failed' }

$game = [IO.Path]::Combine($t, 'game', 'Steam Library', 'steamapps', 'common', 'Alien Isolation')
$installer = [IO.Path]::Combine($t, 'kit', 'install.ps1')
$script:pass = 0

function Pak([string]$l) {
    if ($l -like 'AI_*') { [IO.Path]::Combine($game, 'DATA', 'AI', "$l.BML") }
    else { [IO.Path]::Combine($game, 'DATA', 'ENV', 'PRODUCTION', $l, 'WORLD', 'COMMANDS.PAK') }
}
$files = 'LEVEL_A', 'LEVEL_B', 'LEVEL_C', 'LEVEL_E', 'AI_TREE', 'AI_CONF', 'AI_BAYS'
function Hash([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash }
function Ok([string]$m) { Write-Host "  ok   $m"; $script:pass++ }
function Fail([string]$m) { Write-Host "  FAIL $m" -ForegroundColor Red; throw $m }

function Reset-Game([string]$from = 'van') {   # the originals, or 'old': an older version of the mod
    if (Test-Path -LiteralPath (Join-Path $t 'game')) { Remove-Item -LiteralPath (Join-Path $t 'game') -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $game | Out-Null
    New-Item -ItemType File -Path (Join-Path $game 'AI.exe') | Out-Null
    foreach ($l in $files + 'LEVEL_D') {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent (Pak $l)) | Out-Null
        $sub = if ($l -eq 'LEVEL_D') { 'van' } else { $from }
        Copy-Item -LiteralPath ([IO.Path]::Combine($t, $sub, $l)) -Destination (Pak $l)
    }
    # LEVEL_D was changed by "another mod": the installer must leave it alone
    $fs = [IO.File]::Open((Pak 'LEVEL_D'), 'Open', 'ReadWrite'); $fs.Position = 100
    $b = [Text.Encoding]::ASCII.GetBytes('another mod'); $fs.Write($b, 0, $b.Length); $fs.Close()
    $script:otherD = Hash (Pak 'LEVEL_D')
    [IO.File]::WriteAllText((Pak 'AI_NOBAYS'), 'no Bays Overhaul here')
}

function Expect([string]$state, [string]$msg) {   # LEVEL_E is retired: its "patched" file is the original
    foreach ($l in $files) {
        $want = if ($state -eq 'patched') { [IO.Path]::Combine($t, 'pat', $l) } else { [IO.Path]::Combine($t, 'van', $l) }
        if ((Hash (Pak $l)) -ne (Hash $want)) { Fail "${msg}: $l is not the $state file" }
    }
    if ((Hash (Pak 'LEVEL_D')) -ne $script:otherD) { Fail "${msg}: a file changed by another mod was touched" }
    if ([IO.File]::ReadAllText((Pak 'AI_NOBAYS')) -ne 'no Bays Overhaul here') { Fail "${msg}: a file only meant for Bay's Overhaul was touched" }
    Ok $msg
}

function Run([string[]]$a) {
    # Windows PowerShell 5.1 turns a child's stderr into an error record, which 'Stop' would make fatal here
    $ErrorActionPreference = 'Continue'
    $common = @('-NoProfile', '-NonInteractive')
    if ($onWindows) { $common += @('-ExecutionPolicy', 'Bypass') }
    & $Shell @common -File $installer @a *> $null
    return $LASTEXITCODE
}

try {
    $ver = & $Shell -NoProfile -Command '$PSVersionTable.PSVersion.ToString()'
    Write-Host "install.ps1 under $Shell $ver"
    Reset-Game
    New-Item -ItemType HardLink -Path ([IO.Path]::Combine($t, 'game', 'hardlink_A')) -Target (Pak 'LEVEL_A') | Out-Null

    New-Item -ItemType HardLink -Path ([IO.Path]::Combine($t, 'game', 'hardlink_T')) -Target (Pak 'AI_TREE') | Out-Null

    if (Run @('-GameDir', $game, '-DryRun')) { Fail 'dry-run exited non-zero' }
    Expect 'vanilla' 'dry-run changes nothing'
    if (Run @('-GameDir', $game)) { Fail 'install exited non-zero' }
    Expect 'patched' 'install patches the original files and leaves foreign ones alone'
    if ((Hash ([IO.Path]::Combine($t, 'game', 'hardlink_A'))) -ne (Hash ([IO.Path]::Combine($t, 'pat', 'LEVEL_A')))) { Fail 'install replaced the file instead of editing it in place' }
    if ((Hash ([IO.Path]::Combine($t, 'game', 'hardlink_T'))) -ne (Hash ([IO.Path]::Combine($t, 'pat', 'AI_TREE')))) { Fail 'install replaced the tree instead of writing it in place' }
    Ok 'files are edited in place (hardlinks keep working)'
    if (Run @('-GameDir', $game)) { Fail 'reinstall exited non-zero' }
    Expect 'patched' 'running it again is harmless'
    if (Run @('-GameDir', $game, '-Status')) { Fail 'status exited non-zero' }
    Expect 'patched' 'status changes nothing'
    if (Run @('-GameDir', $game, '-Uninstall')) { Fail 'uninstall exited non-zero' }
    Expect 'vanilla' 'uninstall restores the originals byte for byte'
    if (Run @('-GameDir', $game, '-Uninstall')) { Fail 'second uninstall exited non-zero' }
    Expect 'vanilla' 'uninstalling twice is harmless'
    if (-not (Run @('-GameDir', (Join-Path $t 'game')))) { Fail 'accepted a folder without AI.exe' }
    Ok 'a folder without AI.exe is refused'
    Reset-Game
    if (Run @('-GameDir', (Join-Path $game 'AI.exe'))) { Fail 'install via the path to AI.exe exited non-zero' }
    Expect 'patched' 'the path to AI.exe itself is accepted too'
    Reset-Game 'old'
    New-Item -ItemType HardLink -Path ([IO.Path]::Combine($t, 'game', 'hardlink_A')) -Target (Pak 'LEVEL_A') | Out-Null
    if (Run @('-GameDir', $game, '-DryRun')) { Fail 'dry-run over an older version exited non-zero' }
    foreach ($l in $files) {
        if ((Hash (Pak $l)) -ne (Hash ([IO.Path]::Combine($t, 'old', $l)))) { Fail 'dry-run changed an older version' }
    }
    if (Run @('-GameDir', $game)) { Fail 'update exited non-zero' }
    Expect 'patched' 'an older version of the mod is updated (and a retired level restored)'
    if ((Hash ([IO.Path]::Combine($t, 'game', 'hardlink_A'))) -ne (Hash ([IO.Path]::Combine($t, 'pat', 'LEVEL_A')))) { Fail 'the update replaced the file instead of editing it in place' }
    Reset-Game 'old'
    if (Run @('-GameDir', $game, '-Uninstall')) { Fail 'uninstall of an older version exited non-zero' }
    Expect 'vanilla' 'uninstall also removes an older version'
    Write-Host "all $script:pass checks passed"
} finally {
    Remove-Item -LiteralPath $t -Recurse -Force -ErrorAction SilentlyContinue
}
