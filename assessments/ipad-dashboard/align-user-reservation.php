<?php
set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
function need($v,$m){if(!$v)throw new Exception($m);}
$c=\OPNsense\Core\Config::getInstance();$c->lock();$saved=false;
try{
$x=$c->object();$before=$x->asXML();$d=$x->dhcpd->opt1;$maps=0;$pool=null;
foreach($d->staticmap as $m){if((string)$m->hostname==='ipad-dashboard'&&(string)$m->ipaddr==='192.168.2.6')$maps++;}need($maps===1,'User reservation changed');
foreach($d->pool as $p){if((string)$p->range->from==='192.168.2.2'&&(string)$p->range->to==='192.168.2.9')$pool=$p;}need($pool!==null,'Expected secondary pool changed');
$cp='/conf/daemon-checkpoints/ipad-user-reservation-'.gmdate('Ymd\THis\Z');need(mkdir($cp,0700,true),'Checkpoint failed');need(copy('/conf/config.xml',$cp.'/config.xml'),'Backup failed');chmod($cp.'/config.xml',0600);
$parent=dom_import_simplexml($d);$new=simplexml_import_dom($parent->appendChild(dom_import_simplexml($pool)->cloneNode(true)));$new->range->from='192.168.2.7';$new->range->to='192.168.2.9';$pool->range->to='192.168.2.5';
$count=0;foreach($x->OPNsense->Firewall->Filter->rules->rule as $r){if(str_starts_with((string)$r->description,'iPad dashboard |')){need((string)$r->source_net==='192.168.2.52/32','Unexpected source');$r->source_net='192.168.2.6/32';$count++;}}need($count===4,'Unexpected policy count');
$n=simplexml_load_string($x->asXML());unset($n->dhcpd->opt1->pool[count($n->dhcpd->opt1->pool)-1]);foreach($n->dhcpd->opt1->pool as $p){if((string)$p->range->from==='192.168.2.2')$p->range->to='192.168.2.9';}foreach($n->OPNsense->Firewall->Filter->rules->rule as $r){if(str_starts_with((string)$r->description,'iPad dashboard |'))$r->source_net='192.168.2.52/32';}need(dom_import_simplexml($n)->C14N()===dom_import_simplexml(simplexml_load_string($before))->C14N(),'Unrelated change');
$model=new \OPNsense\Firewall\Filter();foreach($model->performValidation(true) as $e)throw new Exception('Rule validation failed');$c->save(['description'=>'Honor user-selected iPad reservation .6; exclude it from secondary DHCP pool and align dashboard rules']);$saved=true;$c->unlock();
exec('configctl filter reload 2>&1',$out,$rc);need($rc===0,'PF reload failed');exec('/sbin/pfctl -nf /tmp/rules.debug 2>&1',$out,$rc);need($rc===0,'PF syntax failed');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1',$out,$rc);need($rc===0,'DHCP apply failed');exec('/usr/local/sbin/dhcpd -t -cf /var/dhcpd/etc/dhcpd.conf 2>&1',$out,$rc);need($rc===0,'DHCP syntax failed');exec('/usr/bin/pgrep -x dhcpd',$p,$rc);need($rc===0,'DHCP service missing');
foreach(['192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'] as $net)exec('/sbin/pfctl -k 192.168.2.6 -k '.escapeshellarg($net).' 2>&1',$ignored);
echo json_encode(['applied'=>true,'reserved_ip'=>'192.168.2.6','user_reservation_unchanged'=>true,'secondary_ranges'=>[['192.168.2.2','192.168.2.5'],['192.168.2.7','192.168.2.9']],'rules_updated'=>4,'unrelated_config_preserved'=>true,'dhcp_and_pf_valid'=>true,'authentication_unchanged'=>true,'checkpoint'=>$cp]);
}catch(Throwable $e){$c->unlock();if($saved&&isset($cp)){copy($cp.'/config.xml','/conf/config.xml');exec('configctl filter reload 2>&1');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1');}fwrite(STDERR,$e->getMessage());exit(1);}
