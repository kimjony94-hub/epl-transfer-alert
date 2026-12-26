# ASCII only: Windows PowerShell 5.1 misreads UTF-8 without BOM.
$ErrorActionPreference = 'Stop'
$python = python -c "import sys; print(sys.executable)"
& $python "$PSScriptRoot\alert.py" --setup
if ($LASTEXITCODE -ne 0) { throw 'Setup failed. Check the webhook URLs and run setup again.' }

$action = New-ScheduledTaskAction -Execute ($python -replace 'python\.exe$', 'pythonw.exe') -Argument "`"$PSScriptRoot\alert.py`"" -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName 'EPL-Transfer-Alert' -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host 'Done. Checking every 5 minutes.'
