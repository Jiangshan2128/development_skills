# PowerShell Safe Invocation Reference

Read only the section needed for the current task.

## 1. Parser Layers

A generated command can pass through several parsers:

```text
Codex / tool call
  -> PowerShell
  -> native program argument parser
  -> ssh / wsl / python / git / docker
  -> remote shell or target program
```

Each layer can reinterpret quotes, backslashes, dollar signs, backticks, pipes, redirection, parentheses, JSON, regular expressions, and Unicode text.

Avoid deeply quoted commands such as:

```text
cmd.exe /c pwsh.exe -Command "$json = '{\"name\":\"test\"}'; ..."
```

Prefer a `.ps1` file:

```powershell
$data = [ordered]@{
    name = 'test'
}

$data |
    ConvertTo-Json -Depth 10 |
    Set-Content -LiteralPath $outputPath -Encoding utf8
```

Run it with:

```text
pwsh.exe -NoLogo -NoProfile -NonInteractive -File script.ps1
```

## 2. PowerShell Versions

PowerShell 7 and Windows PowerShell 5.1 can be installed side by side:

```text
pwsh.exe        PowerShell 7
powershell.exe  Windows PowerShell 5.1
```

Verify the current process:

```powershell
$PSVersionTable
$PSNativeCommandArgumentPassing
```

PowerShell 7.3 and later use improved native argument passing. On Windows, the normal default is commonly `Windows`. Do not change it to `Legacy` without a demonstrated compatibility requirement.

A command that reports PowerShell 7 once does not prove every later agent invocation uses `pwsh.exe`. Wrappers may invoke different shells.

## 3. Native Argument Arrays

Correct:

```powershell
$exe = 'C:\Program Files\App\tool.exe'

$args = @(
    '--input'
    'C:\Data Folder\input.json'
    '--name'
    'value with spaces'
    '--empty'
    ''
)

& $exe @args
$exitCode = $LASTEXITCODE
```

The following are distinct:

- omitted argument
- empty string `''`
- `$null`

Do not silently remove empty arguments.

Inspect arguments during debugging:

```powershell
$args | ForEach-Object {
    '[{0}] Length={1}' -f $_, $_.Length
}
```

Capture `$LASTEXITCODE` before another native program can overwrite it:

```powershell
& $exe @args
$exitCode = $LASTEXITCODE

if ($exitCode -ne 0) {
    throw "$exe failed with exit code $exitCode"
}
```

Some tools define special nonzero success codes. Do not apply a generic `-ne 0` rule until the tool's exit-code contract is known.

## 4. Cmdlet Splatting And Error Handling

Use a hashtable for cmdlet parameters:

```powershell
$params = @{
    LiteralPath = $source
    Destination = $destination
    Force       = $true
    ErrorAction = 'Stop'
}

Copy-Item @params
```

Use terminating errors when failure must stop execution:

```powershell
$ErrorActionPreference = 'Stop'

try {
    Copy-Item -LiteralPath $source -Destination $destination -ErrorAction Stop
}
catch {
    throw "Copy failed: $($_.Exception.Message)"
}
```

`$LASTEXITCODE` is for native commands and script exit codes, not normal cmdlet success.

## 5. String And Escape Rules

Literal path:

```powershell
$path = 'C:\Program Files\App\data.json'
```

Expansion required:

```powershell
$message = "Output path: $path"
```

Do not use Bash-style escaping:

```powershell
# Wrong
"\"quoted\""
```

Use:

```powershell
'"quoted"'
```

or, only when necessary:

```powershell
"`"quoted`""
```

Use braces when text immediately follows a variable name:

```powershell
"${name}_suffix"
```

Use a subexpression for properties:

```powershell
"Exit code: $($process.ExitCode)"
```

## 6. Avoid Backtick Continuation

Avoid:

```powershell
& $exe `
    '--input' `
    $inputPath `
    '--output' `
    $outputPath
```

A trailing space after a backtick can silently break continuation.

Prefer:

```powershell
$args = @(
    '--input'
    $inputPath
    '--output'
    $outputPath
)

& $exe @args
```

Natural line breaks are also safe after pipes, commas, operators, and opening delimiters.

## 7. Here-Strings And JSON

Literal multiline text:

```powershell
$text = @'
{
  "name": "$literal"
}
'@
```

Expanded multiline text:

```powershell
$text = @"
Name: $name
"@
```

The closing terminator must appear alone at the start of a line.

For JSON, prefer serialization:

```powershell
$data = [ordered]@{
    name = $name
    path = $path
    flags = @('a', 'b')
}

$data |
    ConvertTo-Json -Depth 10 |
    Set-Content -LiteralPath $jsonPath -Encoding utf8
```

Do not manually escape JSON unless unavoidable.

## 8. Start-Process

Use `Start-Process` only when you need:

- elevation
- new or hidden window behavior
- detached/background launch
- shell association behavior
- an explicit process object under its semantics

Simple example:

```powershell
$process = Start-Process `
    -FilePath $exe `
    -ArgumentList '--mode test' `
    -Wait `
    -PassThru

if ($process.ExitCode -ne 0) {
    throw "Process failed with exit code $($process.ExitCode)"
}
```

Be aware that `-ArgumentList` is joined into one command-line string.

For exact argument boundaries, use `ProcessStartInfo.ArgumentList`:

```powershell
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $exe
$psi.UseShellExecute = $false

$psi.ArgumentList.Add('--input')
$psi.ArgumentList.Add('C:\Path With Spaces\input.json')
$psi.ArgumentList.Add('--empty')
$psi.ArgumentList.Add('')

$process = [System.Diagnostics.Process]::Start($psi)
$process.WaitForExit()

if ($process.ExitCode -ne 0) {
    throw "Process failed with exit code $($process.ExitCode)"
}
```

## 9. Capturing stdout And stderr

Use `ProcessStartInfo` when stdout and stderr must be captured separately:

```powershell
$psi = [System.Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $exe
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true

foreach ($arg in $args) {
    $psi.ArgumentList.Add($arg)
}

$process = [System.Diagnostics.Process]::Start($psi)
$stdout = $process.StandardOutput.ReadToEnd()
$stderr = $process.StandardError.ReadToEnd()
$process.WaitForExit()

if ($process.ExitCode -ne 0) {
    throw "Command failed with exit code $($process.ExitCode): $stderr"
}
```

Do not pipe binary output through text cmdlets.

## 10. File And Path Safety

Use `-LiteralPath` for real paths:

```powershell
Get-Item -LiteralPath $path
Copy-Item -LiteralPath $source -Destination $destination
Remove-Item -LiteralPath $path
```

Use `-Path` only when wildcard expansion is intentional.

Build paths with `Join-Path` or `[System.IO.Path]::Combine()`:

```powershell
$path = Join-Path -Path $root -ChildPath 'subdir\file.txt'
```

Use `Resolve-Path -LiteralPath` for existing paths. Use `[System.IO.Path]::GetFullPath()` when a target may not exist yet.

### Recursive Mutation Validation

```powershell
$root = (Resolve-Path -LiteralPath 'C:\ExpectedRoot').Path
$target = (Resolve-Path -LiteralPath $candidate).Path

$rootPrefix = $root.TrimEnd(
    [System.IO.Path]::DirectorySeparatorChar,
    [System.IO.Path]::AltDirectorySeparatorChar
) + [System.IO.Path]::DirectorySeparatorChar

if (-not $target.StartsWith(
    $rootPrefix,
    [System.StringComparison]::OrdinalIgnoreCase
)) {
    throw "Refusing to modify path outside expected root: $target"
}

Remove-Item -LiteralPath $target -Recurse -Force
```

A simple check such as `$target.StartsWith($root)` is insufficient because `C:\WorkBackup` is not a child of `C:\Work`.

Also reject:

- empty paths
- filesystem roots
- the intended root itself, unless explicitly allowed
- unresolved or unexpected targets

Keep deletion and moving in one shell rather than enumerating paths in PowerShell and passing them to another shell.

## 11. SSH, WSL, And Bash

Wrong:

```powershell
ssh root@example.com "backup=/opt/app/app.backup.$(date +%Y%m%d%H%M%S)"
```

Here `$()` is expanded by local PowerShell before remote Bash sees it.

Simple remote Bash:

```powershell
ssh root@example.com 'backup=/opt/app/app.backup.$(date +%Y%m%d%H%M%S); echo "$backup"'
```

Complex remote Bash:

```powershell
$script = @'
set -e
backup=/opt/app/app.backup.$(date +%Y%m%d%H%M%S)
systemctl stop app.service
cp -a /opt/app/app "$backup"
install -o root -g root -m 755 /tmp/app.new /opt/app/app
systemctl start app.service
'@

$script | ssh root@example.com 'bash -s'
```

Do not write Bash heredoc directly in PowerShell:

```powershell
python - <<'PY'
print("hello")
PY
```

Use:

```powershell
@'
print("hello")
'@ | python -
```

Complex WSL command:

```powershell
$script = @'
set -e
cd /mnt/c/project
cargo build --release
'@

$script | wsl -d Ubuntu -- bash -s
```

## 12. cmd.exe, Batch, And Stop-Parsing

Use `cmd.exe /c` only when cmd-specific behavior is necessary, such as:

- a cmd built-in
- required `.cmd` or `.bat` semantics
- cmd-specific expansion or redirection

PowerShell 7 already supports:

```powershell
command1 && command2
command1 || command2
```

`.cmd`, `.bat`, and `cmd.exe` add another parser and can trigger legacy argument behavior.

Avoid `--%` by default. It is Windows-specific and disables normal PowerShell parsing for the rest of the command. Use it only for a fixed literal native command that cannot be expressed reliably with an argument array.

## 13. Environment Variables

Read:

```powershell
$env:NAME
```

Set for the current process and its children:

```powershell
$env:NAME = 'value'
```

Do not use `%NAME%` inside PowerShell.

Changes made by a child process do not propagate back to its parent PowerShell process.

## 14. Encoding, BOM, And Chinese Text

For cross-platform source code, Markdown, YAML, and JSON, prefer:

```text
UTF-8 no BOM
```

Windows PowerShell 5.1 `-Encoding utf8` commonly writes a UTF-8 BOM. PowerShell 7 supports `-Encoding utf8NoBOM`.

Check BOM:

```powershell
$bytes = [System.IO.File]::ReadAllBytes('README.md')
($bytes[0..2] | ForEach-Object { $_.ToString('X2') }) -join ' '
```

Write UTF-8 no BOM:

```powershell
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
[System.IO.File]::WriteAllText('README.md', $text, $utf8NoBom)
```

Terminal mojibake does not prove the file is corrupt. Verify actual bytes or read with explicit encoding:

```powershell
[System.IO.File]::ReadAllText(
    'README.md',
    [System.Text.UTF8Encoding]::new($false)
)
```

When truncating UTF-8 text, do not cut by byte index unless the cut point is a valid character boundary. This matters for logs, AI summaries, CLI output limits, and Rust `String` truncation.

For binary data, use byte APIs:

```powershell
[System.IO.File]::WriteAllBytes($path, $bytes)
```

Do not use text cmdlets for binary content.

## 15. Windows Running Exe Locks

Windows cannot overwrite a running executable. Common failure:

```text
failed to remove file target\debug\app.exe
Access is denied. (os error 5)
```

Find and stop the old process:

```powershell
Get-Process | Where-Object { $_.ProcessName -like '*app*' }
Stop-Process -Id <pid>
```

Before automated builds, ensure the target executable is not held by a previous `cargo run`, test process, or background service.

## 16. Diagnostic Checklist

When argument corruption occurs:

```powershell
$PSVersionTable
$PSNativeCommandArgumentPassing
Get-Command pwsh
Get-Command powershell
Get-Command $exe -ErrorAction SilentlyContinue
```

Then simplify:

1. Remove `cmd.exe`.
2. Remove `-Command`.
3. Remove `Invoke-Expression`.
4. Remove manually nested quotes.
5. Put code in a minimal `.ps1` file.
6. Invoke the native executable directly with `& $exe @args`.
7. Print each argument and its length.
8. Capture `$LASTEXITCODE` immediately.

## 17. Related But Not Core

Linux binary ABI, glibc mismatch, and musl static builds are deployment compatibility issues. They may appear during PowerShell-driven deployment, but they are not PowerShell/Codex execution-layer problems. Keep them out of this skill unless the immediate task is the shell invocation around deployment.
