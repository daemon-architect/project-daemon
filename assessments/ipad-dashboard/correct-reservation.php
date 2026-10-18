<?php
set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
function need($v,$m){if(!$v)throw new Exception($m);}
$c=\OPNsense\Core\Config::getInstance();$c->lock();$saved=false;
try{
$x=$c->object();$before=$x->asXML();$d=$x->dhcpd->opt1;$map=null;$pool=null;
foreach($d->staticmap as $m){if((string)$m->ipaddr==='192.168.2.51'&&(string)$m->hostname==='ipad-dashboard')$map=$m;need((string)$m->ipaddr!=='192.168.2.52','New address already reserved');}
foreach($d->pool as $p){if((string)$p->range->from==='192.168.2.52'&&(string)$p->range->to==='192.168.2.100')$pool=$p;}
need($map!==null&&$pool!==null&&(string)$d->range->to==='192.168.2.50','Unexpected prior reservation or pool');
exec('/usr/sbin/arp -an',$a);$mac='';foreach($a as $line){if(str_contains($line,'(192.168.2.52)')&&preg_match('/ at ([0-9a-f:]{17}) on igb2/i',$line,$m))$mac=strtolower($m[1]);}need(!!$mac,'No current iPad neighbor');
preg_match_all('/lease 192\.168\.2\.52 \{(.*?)\n\}/s',file_get_contents('/var/dhcpd/var/db/dhcpd.leases'),$matches);$lease=end($matches[1]);need($lease&&str_contains($lease,'binding state active;')&&str_contains(strtolower($lease),$mac),'Lease does not match confirmed iPad');
foreach($d->staticmap as $m){need(strtolower((string)$m->mac)!==$mac,'Identity already reserved');}
$cp='/conf/daemon-checkpoints/ipad-correction-'.gmdate('Ymd\THis\Z');need(mkdir($cp,0700,true),'Checkpoint failed');need(copy('/conf/config.xml',$cp.'/config.xml'),'Backup failed');chmod($cp.'/config.xml',0600);
$oldMac=(string)$map->mac;$map->mac=$mac;$map->ipaddr='192.168.2.52';$d->range->to='192.168.2.51';$pool->range->from='192.168.2.53';$count=0;
foreach($x->OPNsense->Firewall->Filter->rules->rule as $r){if(str_starts_with((string)$r->description,'iPad dashboard |')){need((string)$r->source_net==='192.168.2.51/32','Unexpected rule source');$r->source_net='192.168.2.52/32';$count++;}}need($count===4,'Unexpected rule count');
$n=simplexml_load_string($x->asXML());$n->dhcpd->opt1->range->to='192.168.2.50';foreach($n->dhcpd->opt1->pool as $p){if((string)$p->range->from==='192.168.2.53')$p->range->from='192.168.2.52';}foreach($n->dhcpd->opt1->staticmap as $m){if((string)$m->hostname==='ipad-dashboard'){$m->mac=$oldMac;$m->ipaddr='192.168.2.51';}}foreach($n->OPNsense->Firewall->Filter->rules->rule as $r){if(str_starts_with((string)$r->description,'iPad dashboard |'))$r->source_net='192.168.2.51/32';}
need(dom_import_simplexml($n)->C14N()===dom_import_simplexml(simplexml_load_string($before))->C14N(),'Unrelated change detected');
$model=new \OPNsense\Firewall\Filter();foreach($model->performValidation(true) as $error)throw new Exception('Native validation failed');$c->save(['description'=>'Bind dashboard reservation and scoped rules to user-confirmed iPad at Wi-Fi .52']);$saved=true;$c->unlock();
exec('configctl filter reload 2>&1',$out,$rc);need($rc===0,'Filter reload failed');exec('/sbin/pfctl -nf /tmp/rules.debug 2>&1',$out,$rc);need($rc===0,'PF syntax failed');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1',$out,$rc);need($rc===0,'DHCP apply failed');exec('/usr/local/sbin/dhcpd -t -cf /var/dhcpd/etc/dhcpd.conf 2>&1',$out,$rc);need($rc===0,'DHCP syntax failed');exec('/usr/bin/pgrep -x dhcpd',$p,$rc);need($rc===0,'DHCP service missing');
foreach(['192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'] as $net)exec('/sbin/pfctl -k 192.168.2.52 -k '.escapeshellarg($net).' 2>&1',$ignored);
echo json_encode(['applied'=>true,'reserved_ip'=>'192.168.2.52','confirmed_neighbor_and_lease'=>true,'rules_updated'=>4,'unrelated_config_preserved'=>true,'dhcp_and_pf_valid'=>true,'authentication_unchanged'=>true,'checkpoint'=>$cp]);
}catch(Throwable $e){$c->unlock();if($saved&&isset($cp)){copy($cp.'/config.xml','/conf/config.xml');exec('configctl filter reload 2>&1');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1');}fwrite(STDERR,$e->getMessage());exit(1);}
