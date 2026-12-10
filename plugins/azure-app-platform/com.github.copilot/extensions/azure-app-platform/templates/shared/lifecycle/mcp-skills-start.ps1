param(
  [Parameter(Mandatory = $true, Position = 0)][string] $Runner,
  [Parameter(Mandatory = $true, Position = 1)][string] $RunDir,
  [Parameter(ValueFromRemainingArguments = $true)][string[]] $Skills
)

$ErrorActionPreference = "Stop"
if (-not $Skills -or $Skills.Count % 3 -ne 0) {
  throw "Provide a name, path, and port for each MCP skill."
}
for ($i = 0; $i -lt $Skills.Count; $i += 3) {
  & $Runner -Name $Skills[$i] -Path $Skills[$i + 1] -Port $Skills[$i + 2] -RunDir $RunDir
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
