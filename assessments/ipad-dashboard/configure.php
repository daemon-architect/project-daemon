<?php
set_include_path(get_include_path().PATH_SEPARATOR.'/usr/local/etc/inc');require_once('config.inc');
function need($v,$m){if(!$v)throw new Exception($m);}
function uuid4(){ $s=bin2hex(random_bytes(16));return substr($s,0,8).'-'.substr($s,8,4).'-4'.substr($s,13,3).'-a'.substr($s,17,3).'-'.substr($s,20); }
$c=\OPNsense\Core\Config::getInstance();$c->lock();$saved=false;
try {
 $x=$c->object();$before=$x->asXML();$d=$x->dhcpd->opt1;
 need((string)$x->interfaces->opt1->ipaddr==='192.168.2.1','Wi-Fi interface changed');
 need((string)$d->range->from==='192.168.2.10'&&(string)$d->range->to==='192.168.2.100','Dynamic range changed');
 exec('/usr/sbin/arp -an',$arp);$a=implode("\n",preg_grep('/192\.168\.2\.51/',$arp));need(preg_match('/ at ([0-9a-f:]{17}) on igb2/i',$a,$m)===1,'No observed iPad Wi-Fi neighbor');$mac=strtolower($m[1]);
 foreach($d->staticmap as $s)need((string)$s->ipaddr!=='192.168.2.51'&&strtolower((string)$s->mac)!==$mac,'Reservation already exists');
 $template=null;foreach($x->OPNsense->Firewall->Filter->rules->rule as $r){need(!str_starts_with((string)$r->description,'iPad dashboard |'),'Policy already exists');if((string)$r->interface==='opt1'&&(string)$r->sequence==='650')$template=$r;}
 need($template!==null,'Rule template missing');
 $cp='/conf/daemon-checkpoints/ipad-dashboard-'.gmdate('YmdTHisZ');need(mkdir($cp,0700,true),'Checkpoint failed');need(copy('/conf/config.xml',$cp.'/config.xml'),'Checkpoint copy failed');chmod($cp.'/config.xml',0600);
 $oldEnd=(string)$d->range->to;$d->range->to='192.168.2.50';$pool=$d->addChild('pool');$pool->addChild('descr','Wi-Fi dynamic addresses above reserved dashboard iPad');$range=$pool->addChild('range');$range->addChild('from','192.168.2.52');$range->addChild('to',$oldEnd);
 foreach(['dnsserver','ntpserver','winsserver','mac_allow','mac_deny','denyunknown','ignoreuids','failover_peerip'] as $field){foreach($d->$field as $value){$node=dom_import_simplexml($pool);$node->appendChild($node->ownerDocument->importNode(dom_import_simplexml($value)->cloneNode(true),true));}}
 $map=$d->addChild('staticmap');$map->addChild('mac',$mac);$map->addChild('ipaddr','192.168.2.51');$map->addChild('hostname','ipad-dashboard');$map->addChild('descr','Dedicated iPad mini 4 Phoenix dashboard');$map->addChild('dnsserver','192.168.2.1');
 $defs=[['301','pass','TCP/UDP','192.168.2.1/32','53','DNS to gateway'],['302','pass','UDP','192.168.2.1/32','123','Time to gateway'],['303','pass','TCP','192.168.80.23/32','9400','Phoenix HTTPS'],['304','block','any','RFC1918_NETS','','Block other routed private access']];$ids=[];
 foreach($defs as [$seq,$action,$proto,$dest,$port,$label]){$parent=dom_import_simplexml($x->OPNsense->Firewall->Filter->rules);$r=simplexml_import_dom($parent->appendChild(dom_import_simplexml($template)->cloneNode(true)));$id=uuid4();$ids[]=$id;$r['uuid']=$id;foreach(['enabled'=>'1','sequence'=>$seq,'interface'=>'opt1','action'=>$action,'quick'=>'1','direction'=>'in','ipprotocol'=>'inet','protocol'=>$proto,'source_net'=>'192.168.2.51/32','source_not'=>'0','source_port'=>'','destination_net'=>$dest,'destination_not'=>'0','destination_port'=>$port,'gateway'=>'','log'=>'1','description'=>'iPad dashboard | '.$label] as $k=>$v)$r->$k=$v;}
 // Normalize precisely the intended modifications to prove other configuration is unchanged.
 $n=simplexml_load_string($x->asXML());$n->dhcpd->opt1->range->to=$oldEnd;unset($n->dhcpd->opt1->pool[count($n->dhcpd->opt1->pool)-1]);unset($n->dhcpd->opt1->staticmap[count($n->dhcpd->opt1->staticmap)-1]);
 $remove=[];foreach($n->OPNsense->Firewall->Filter->rules->rule as $r){if(in_array((string)$r['uuid'],$ids,true))$remove[]=dom_import_simplexml($r);}foreach($remove as $node)$node->parentNode->removeChild($node);
 need(hash('sha256',dom_import_simplexml($n)->C14N())===hash('sha256',dom_import_simplexml(simplexml_load_string($before))->C14N()),'Unexpected configuration mutation');
 $model=new \OPNsense\Firewall\Filter();foreach($model->performValidation(true) as $e)throw new Exception('Native firewall validation failed');
 $c->save(['description'=>'Reserve dashboard iPad address and constrain routed IPv4 access to Phoenix, gateway DNS and NTP']);$saved=true;$c->unlock();
 exec('configctl filter reload 2>&1',$out,$rc);need($rc===0,'Firewall reload failed');exec('/sbin/pfctl -nf /tmp/rules.debug 2>&1',$out,$rc);need($rc===0,'Compiled rule syntax failed');
 exec('/usr/local/sbin/pluginctl -c dhcp 2>&1',$out,$rc);need($rc===0,'DHCP configure failed');exec('/usr/local/sbin/dhcpd -t -cf /var/dhcpd/etc/dhcpd.conf 2>&1',$out,$rc);need($rc===0,'DHCP syntax failed');exec('/usr/bin/pgrep -x dhcpd',$pid,$rc);need($rc===0,'DHCP not running');
 $conf=file_get_contents('/var/dhcpd/etc/dhcpd.conf');need(str_contains($conf,'fixed-address 192.168.2.51;'),'Reservation missing from generated DHCP');need(!str_contains($conf,'range 192.168.2.10 192.168.2.100;'),'Old overlapping pool retained');
 foreach(['192.168.0.0/16','10.0.0.0/8','172.16.0.0/12'] as $net)exec('/sbin/pfctl -k 192.168.2.51 -k '.escapeshellarg($net).' 2>&1',$discard);
 echo json_encode(['applied'=>true,'ipad_ip'=>'192.168.2.51','reservation_matches_observed_wifi_identity'=>true,'dynamic_pool_excludes_reserved_ip'=>true,'rules_added'=>4,'firewall_syntax_valid'=>true,'dhcp_syntax_valid'=>true,'dhcp_running'=>true,'unrelated_config_preserved'=>true,'checkpoint'=>$cp,'scope'=>'Routed IPv4; same-Wi-Fi layer-2 traffic is outside this firewall policy']);
} catch(Throwable $e){$c->unlock();if($saved&&isset($cp)){copy($cp.'/config.xml','/conf/config.xml');exec('configctl filter reload 2>&1');exec('/usr/local/sbin/pluginctl -c dhcp 2>&1');}fwrite(STDERR,'iPad change stopped: '.$e->getMessage());exit(1);}
