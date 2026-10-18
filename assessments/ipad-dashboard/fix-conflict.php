<?php
set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
function need($v,$m){if(!$v)throw new Exception($m);}
$c=\OPNsense\Core\Config::getInstance();$c->lock();$saved=false;
try{
$x=$c->object();$before=$x->asXML();$d=$x->dhcpd->opt1;$new='192.168.2.151';$map=null;
foreach($d->staticmap as $m){need((string)$m->ipaddr!==$new,'Address reserved');if((string)$m->hostname==='ipad-dashboard'&&(string)$m->ipaddr==='192.168.2.6')$map=$m;}need($map!==null,'Expected reservation missing');
$ranges=[$d->range];foreach($d->pool as $p)$ranges[]=$p->range;foreach($ranges as $r)need(!(ip2long((string)$r->from)<=ip2long($new)&&ip2long((string)$r->to)>=ip2long($new)),'Address in dynamic range');
exec('/sbin/ping -c 2 -W 1000 '.$new.' 2>/dev/null',$o,$rc);need($rc!==0,'Address responds');$arp=shell_exec('/usr/sbin/arp -an');foreach(explode("\n",$arp) as $l)if(str_contains($l,'('.$new.')'))need(str_contains($l,'incomplete'),'Address has neighbor');
$cp='/conf/daemon-checkpoints/ipad-conflict-'.gmdate('Ymd\THis\Z');need(mkdir($cp,0700,true),'Checkpoint');need(copy('/conf/config.xml',$cp.'/config.xml'),'Backup');chmod($cp.'/config.xml',0600);
$map->ipaddr=$new;$count=0;foreach($x->OPNsense->Firewall->Filter->rules->rule as $r)if(str_starts_with((string)$r->description,'iPad dashboard |')){need((string)$r->source_net==='192.168.2.6/32','Source changed');$r->source_net=$new.'/32';$count++;}need($count===4,'Rule count');
$n=simplexml_load_string($x->asXML());foreach($n->dhcpd->opt1->staticmap as $m)if((string)$m->hostname==='ipad-dashboard')$m->ipaddr='192.168.2.6';foreach($n->OPNsense->Firewall->Filter->rules->rule as $r)if(str_starts_with((string)$r->description,'iPad dashboard |'))$r->source_net='192.168.2.6/32';need(dom_import_simplexml($n)->C14N()===dom_import_simplexml(simplexml_load_string($before))->C14N(),'Unrelated change');
$model=new \OPNsense\Firewall\Filter();foreach($model->performValidation(true) as $e)throw new Exception('Validation');$c->save(['description'=>'Resolve confirmed duplicate Wi-Fi IP: iPad reservation and scoped dashboard access to unused .151']);$saved=true;$c->unlock();
foreach(['configctl filter reload','/sbin/pfctl -nf /tmp/rules.debug','/usr/local/sbin/pluginctl -c dhcp','/usr/local/sbin/dhcpd -t -cf /var/dhcpd/etc/dhcpd.conf','/usr/bin/pgrep -x dhcpd'] as $cmd){exec($cmd.' 2>&1',$o,$rc);need($rc===0,'Apply or validation failed');}
echo json_encode(['applied'=>true,'reserved_ip'=>$new,'rules_updated'=>$count,'native_validation'=>true,'unrelated_configuration_preserved'=>true,'authentication_unchanged'=>true,'reason'=>'Confirmed DHCPDECLINE loop at occupied .6','browser_acceptance'=>'pending']);
}catch(Throwable $e){$c->unlock();if($saved){copy($cp.'/config.xml','/conf/config.xml');exec('configctl filter reload 2>&1');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1');}fwrite(STDERR,'Guarded repair stopped');exit(1);}
