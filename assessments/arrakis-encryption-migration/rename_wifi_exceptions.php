<?php
/* Sanitized historical template. Restore every legacy placeholder from protected local records before use; never rerun against the already-renamed deployment. */
if(preg_match('/<LEGACY_[A-Z0-9_]+>/',file_get_contents(__FILE__))){fwrite(STDERR,"Unfilled historical parameters; no configuration was touched.\n");exit(2);}
set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
$c=\OPNsense\Core\Config::getInstance();$c->lock();$saved=false;
$oldHelper='/usr/local/sbin/daemon-<LEGACY_SITE_LABEL>-refresh';$newHelper='/usr/local/sbin/daemon-website-exceptions-refresh';
$oldAction='/usr/local/opnsense/service/conf/actions.d/actions_daemon<LEGACY_SITE_LABEL>.conf';$newAction='/usr/local/opnsense/service/conf/actions.d/actions_daemonwebexceptions.conf';
$oldCache='/var/db/daemon-wifi-<LEGACY_SITE_LABEL>';$newCache='/var/db/daemon-wifi-website-exceptions';
function need($x,$m){if(!$x)throw new Exception($m);}
try{
 $x=$c->object();$before=$x->asXML();
 $map=[
 'Wi-Fi <LEGACY_SITE_LABEL> HTTPS exception | refresh bounded DNS cache'=>'Wi-Fi Website Exceptions | refresh bounded DNS cache',
 'WIFI_DIRECT_<LEGACY_SITE_LABEL>'=>'WIFI_WEBSITE_EXCEPTIONS',
 'Wi-Fi HTTPS ISP exception for <LEGACY_SITE_LABEL>.com and www.<LEGACY_SITE_LABEL>.com; exact DNS cache refreshed each minute, expires after one hour'=>'Wi-Fi Website Exceptions | approved HTTPS destinations via ISP; bounded DNS cache refreshed each minute; one-hour expiry',
 'Wi-Fi | <LEGACY_SITE_LABEL> HTTPS via ISP | explicit Proton exception'=>'Wi-Fi | Website Exceptions | HTTPS via ISP',
 'daemon<LEGACY_SITE_LABEL> refresh'=>'daemonwebexceptions refresh'];
 $counts=[];foreach($x->xpath('//*[not(*)]') as $e){$v=(string)$e;if(isset($map[$v])){$e[0]=$map[$v];$counts[$v]=($counts[$v]??0)+1;}}
 need(array_sum($counts)===6,'Unexpected number of configuration references');
 $check=simplexml_load_string($x->asXML());$reverse=array_flip($map);foreach($check->xpath('//*[not(*)]') as $e){$v=(string)$e;if(isset($reverse[$v]))$e[0]=$reverse[$v];}
 need(hash('sha256',$check->asXML())===hash('sha256',$before),'Unexpected policy change');
 need(!file_exists($newHelper)&&!file_exists($newAction)&&!file_exists($newCache),'Destination already exists');
 $cp='/conf/daemon-checkpoints/website-exceptions-'.gmdate('YmdTHisZ');need(mkdir($cp,0700),'Checkpoint failed');copy('/conf/config.xml',$cp.'/config.xml');chmod($cp.'/config.xml',0600);copy($oldHelper,$cp.'/helper');copy($oldAction,$cp.'/action');
 $helper=file_get_contents($oldHelper);$helper=str_replace(['WIFI_DIRECT_<LEGACY_SITE_LABEL>',$oldCache],['WIFI_WEBSITE_EXCEPTIONS',$newCache],$helper);
 file_put_contents($newHelper,$helper);chmod($newHelper,0755);
 $action=str_replace([$oldHelper,'Refresh Wi-Fi <LEGACY_SITE_LABEL> HTTPS exception DNS cache','Refresh bounded <LEGACY_SITE_LABEL> DNS cache'],[$newHelper,'Refresh Wi-Fi Website Exceptions DNS cache','Refresh bounded website exception DNS cache'],file_get_contents($oldAction));file_put_contents($newAction,$action);chmod($newAction,0644);
 if(is_dir($oldCache))need(rename($oldCache,$newCache),'Cache move failed');
 $oldTable='/var/db/aliastables/WIFI_DIRECT_<LEGACY_SITE_LABEL>.txt';$newTable='/var/db/aliastables/WIFI_WEBSITE_EXCEPTIONS.txt';need(is_file($oldTable),'Expected cached table missing');copy($oldTable,$newTable);need(hash_file('sha256',$oldTable)===hash_file('sha256',$newTable),'Destination set changed');
 $c->save(['description'=>'DAEMON: rename Wi-Fi Website Exceptions consistently; preserve domains, destination set, source scope, ports and gateway']);$saved=true;$c->unlock();
 unlink($oldAction);unlink($oldHelper);
 foreach(['service configd restart','configctl filter reload','configctl cron restart','configctl daemonwebexceptions refresh','/sbin/pfctl -nf /tmp/rules.debug'] as $cmd){exec($cmd.' 2>&1',$output,$rc);need($rc===0,'Exception rename validation failed');$output=[];}
 echo json_encode(['renamed'=>true,'label'=>'Wi-Fi Website Exceptions','alias'=>'WIFI_WEBSITE_EXCEPTIONS','configuration_references'=>6,'source_scope_ports_gateway_unchanged'=>true,'configured_domains_unchanged'=>true,'cached_destinations_preserved'=>true,'refresh_verified'=>true,'firewall_syntax_valid'=>true,'checkpoint'=>$cp]);
}catch(Throwable $e){$c->unlock();if(isset($cp)){
 if($saved)copy($cp.'/config.xml','/conf/config.xml');
 if(file_exists($cp.'/helper'))copy($cp.'/helper',$oldHelper);chmod($oldHelper,0755);if(file_exists($cp.'/action'))copy($cp.'/action',$oldAction);
 if(file_exists($newHelper))unlink($newHelper);if(file_exists($newAction))unlink($newAction);if(is_dir($newCache)&&!is_dir($oldCache))rename($newCache,$oldCache);
 exec('service configd restart >/dev/null 2>&1');exec('configctl filter reload >/dev/null 2>&1');exec('configctl cron restart >/dev/null 2>&1');
 }echo json_encode(['renamed'=>false,'restored'=>isset($cp),'reason'=>$e->getMessage()]);exit(1);}
