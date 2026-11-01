"""Fixed supported Windows licensing inspection and manual rearm."""
import base64,json,shlex,time
SCRIPT="$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'\n$svc=Get-CimInstance -ClassName SoftwareLicensingService\n$count=$svc.RemainingWindowsReArmCount\nif($null -eq $count){throw 'Windows did not report a remaining rearm count'}\n$products=@(Get-CimInstance SoftwareLicensingProduct -Filter \"ApplicationID='55c92734-d682-4d71-983e-d6ec3f16059f'\"|Where-Object {$_.Name -like 'Windows*' -and $null -ne $_.PartialProductKey}|Select-Object Name,Description,LicenseStatus,GracePeriodRemaining)\n$rearmed=$false\nif(REARM_REQUEST){\n if([int]$count -le 0){throw 'No supported Windows rearms remain'}\n if(@($products|Where-Object {$_.LicenseStatus -eq 1 -and $_.Description -notmatch 'TIMEBASED_EVAL'}).Count -gt 0){throw 'Windows is already permanently activated; rearm is unnecessary'}\n $r=Invoke-CimMethod -InputObject $svc -MethodName ReArmWindows\n if([uint32]$r.ReturnValue -ne 0){throw ('Windows rejected rearm with status '+$r.ReturnValue)}\n $rearmed=$true\n}\n[pscustomobject]@{remaining_rearms_before=[int]$count;remaining_rearms=[int](Get-CimInstance SoftwareLicensingService).RemainingWindowsReArmCount;products=$products;rearm_accepted=$rearmed;reboot_required=$rearmed;permanent_activation=(@($products|Where-Object {$_.LicenseStatus -eq 1 -and $_.Description -notmatch 'TIMEBASED_EVAL'}).Count -gt 0);checked_at=(Get-Date).ToUniversalTime().ToString('o')}|ConvertTo-Json -Depth 4\n"
def run(vmid,rearm,remote):
 config=json.loads(remote(f'pvesh get /nodes/forge-01/qemu/{vmid}/config --output-format json'))
 if not str(config.get('ostype','')).startswith('win'):raise ValueError('Windows licensing action requires a Windows guest')
 osinfo=json.loads(remote(f'qm guest cmd {vmid} get-osinfo'))
 if osinfo.get('id')!='mswindows' and 'windows' not in str(osinfo.get('name','')).lower():raise ValueError('Guest agent did not verify Windows')
 script=SCRIPT.replace('REARM_REQUEST','$true' if rearm else '$false')
 encoded=base64.b64encode(script.encode('utf-16le')).decode()
 result=json.loads(remote(shlex.join(['qm','guest','exec',str(vmid),'--timeout','25','--','powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',encoded])))
 deadline=time.monotonic()+30
 while not result.get('exited') and result.get('pid') and time.monotonic()<deadline:
  time.sleep(1)
  result=json.loads(remote(shlex.join(['qm','guest','exec-status',str(vmid),str(result['pid'])])))
 if not result.get('exited'):raise RuntimeError('Licensing command completion is unverified; inspect before any retry')
 if result.get('exitcode') or result.get('out-truncated'):raise RuntimeError('Windows licensing command failed: '+str(result.get('err-data',''))[-450:])
 value=json.loads(result.get('out-data','{}'))
 if rearm and not value.get('rearm_accepted'):raise RuntimeError('Windows did not acknowledge rearm')
 return value
