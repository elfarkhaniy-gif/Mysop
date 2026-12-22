# Registers a per-user scheduled task that starts the FreeLLM router at logon.
# Run once:  powershell -ExecutionPolicy Bypass -File .\scripts\register-task.ps1
$ErrorActionPreference = 'Stop'
$vbs = Join-Path $PSScriptRoot '..\start-hidden.vbs'
$action = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('"' + (Resolve-Path $vbs).Path + '"')
$trigger = New-ScheduledTaskTrigger -AtLogOn
Register-ScheduledTask -TaskName 'FreeLLM Router' -Action $action -Trigger $trigger -Description 'Start the FreeLLM router (Mysop) at user logon' -Force | Out-Null
Get-ScheduledTask -TaskName 'FreeLLM Router' | Select-Object TaskName, State | Format-List
