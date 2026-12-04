param([string]$TargetIds)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$taskTargets = @{}
foreach($taskId in $TargetIds.Split(',')){ $taskTargets[[int]$taskId]=$true }
Get-Counter -Counter '\GPU Engine(*)\Utilization Percentage' -SampleInterval 1 -Continuous -ErrorAction SilentlyContinue | ForEach-Object {
 $taskSet=$_
 $taskAll=@($taskSet.CounterSamples)
 $taskValid=$true
 $taskObservedSet=@{}
 $taskValues=[System.Collections.Generic.List[object]]::new()
 foreach($taskSample in $taskAll){
  $taskValue=[double]$taskSample.CookedValue
  if($taskSample.Status -notin 0,1 -or [double]::IsNaN($taskValue) -or [double]::IsInfinity($taskValue) -or $taskValue -lt 0){$taskValid=$false}
  if($taskSample.InstanceName -match '^pid_(\d+)_'){
   $taskPid=[int]$Matches[1];$taskObservedSet[$taskPid]=$true
   if($taskTargets.ContainsKey($taskPid)){$taskValues.Add([ordered]@{instance=$taskSample.InstanceName;status=[long]$taskSample.Status;percent=$taskValue})}
  }
 }
 $taskObserved=@($taskObservedSet.Keys)
 $taskEpoch=([DateTimeOffset]$taskSet.Timestamp).ToUnixTimeMilliseconds()/1000.0
 [ordered]@{version='gpu-engine-activity-1.1.0';time=$taskEpoch;global_counter_count=$taskAll.Count;global_valid=($taskAll.Count -gt 0 -and $taskValid);requested_ids=@($taskTargets.Keys);observed_gpu_pids=$taskObserved;counter_count=$taskValues.Count;samples=@($taskValues.ToArray())} | ConvertTo-Json -Compress -Depth 5 | ForEach-Object { [Console]::WriteLine($_);[Console]::Out.Flush() }
}
