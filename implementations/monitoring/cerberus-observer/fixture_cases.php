<?php
require __DIR__.'/observed_command.php';
$cases=[];
function reset_budget($seconds=15) { global $observer_deadline_ns,$observer_limit_failures; $observer_deadline_ns=hrtime(true)+(int)($seconds*1000000000);$observer_limit_failures=[]; }
reset_budget();$r=observed_command('/usr/bin/printf native-ok');$cases['healthy_output']=$r['ok']&&$r['value']==='native-ok'&&count($observer_limit_failures)===0;
reset_budget();$r=observed_command('/bin/sh -c '.escapeshellarg('exit 7'));$cases['normal_failure_preserved']=!$r['ok']&&$r['reason']==='command_failed'&&count($observer_limit_failures)===0;
reset_budget();$r=observed_command('/usr/local/bin/php -r '.escapeshellarg('echo str_repeat("a",196608);'));$cases['exact_output_boundary']=$r['ok']&&strlen($r['value'])===196608;
reset_budget();$r=observed_command('/usr/local/bin/php -r '.escapeshellarg('echo str_repeat("a",196609);'));$cases['output_exceeded']=!$r['ok']&&$r['value']===''&&$r['reason']==='command_output_exceeded'&&count($observer_limit_failures)===1;
reset_budget(.15);$start=hrtime(true);$r=observed_command('/bin/sleep 2');$elapsed=(hrtime(true)-$start)/1000000000;$cases['deadline_exceeded']=!$r['ok']&&$r['value']===''&&$r['reason']==='command_deadline_exceeded'&&$elapsed<1.8;
reset_budget(.15);$pidfile=__DIR__.'/owned-child.pid';$start=hrtime(true);$r=observed_command('/bin/sh -c '.escapeshellarg('/bin/sleep 4 & child=$!; printf "%s" "$child" > '.escapeshellarg($pidfile).'; wait'));$elapsedTree=(hrtime(true)-$start)/1000000000;
$alive=false;$pid=is_file($pidfile)?trim(file_get_contents($pidfile)):'';
if(ctype_digit($pid)&&((int)$pid)>1){usleep(100000);$status=[];$statusRc=0;exec('/bin/ps -p '.escapeshellarg($pid).' -o stat= 2>/dev/null',$status,$statusRc);$alive=$statusRc===0&&count($status)>0&&!str_starts_with(trim($status[0]),'Z');}
$cases['child_group_terminated']=!$r['ok']&&$r['reason']==='command_deadline_exceeded'&&!$alive&&$elapsedTree<1.8;
// The owned child is itself a finite four-second fixture, even if native group cleanup fails.
if($alive)usleep(4200000);
reset_budget(.15);$start=hrtime(true);$r=observed_command('/bin/sh -c '.escapeshellarg('trap "" TERM; /bin/sleep 4 & wait'));$elapsedKill=(hrtime(true)-$start)/1000000000;$cases['kill_after_grace']=!$r['ok']&&$r['reason']==='command_deadline_exceeded'&&$elapsedKill<2.0;
reset_budget();$partial=complete_observation(['available'=>false]);$cases['preexisting_unavailable_preserved']=$partial['available']===false;
$observer_limit_failures=['command_output_exceeded'];$partial=complete_observation(['available'=>true]);$cases['partial_observation_unavailable']=$partial['available']===false&&$partial['observation_limits']['available']===false;
reset_budget(-1);$sentinel=__DIR__.'/must-not-exist';$r=observed_command('/usr/bin/touch '.escapeshellarg($sentinel));$cases['expired_global_budget_never_starts']=!$r['ok']&&$r['reason']==='observation_deadline_exceeded'&&!file_exists($sentinel);
echo json_encode(['cases'=>$cases,'accepted'=>!in_array(false,$cases,true),'elapsed_samples'=>['deadline_seconds'=>round($elapsed,3),'child_tree_seconds'=>round($elapsedTree,3),'kill_grace_seconds'=>round($elapsedKill,3)],'owned_child_still_running'=>$alive]),"\n";
