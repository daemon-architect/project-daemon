<?php
// Fixed read-only Wi-Fi identity source. No targets or commands from callers.
function daemon_wifi_snapshot($x) {
 $out=['available'=>false,'observed_at'=>time(),'arp'=>[],'leases'=>[],'reservations'=>[],'dns'=>[],'partial'=>false,'source'=>'Cerberus'];
 $settings=json_decode(@file_get_contents('/usr/local/etc/daemon-wifi-observer.json'),true);
 $id=$settings['interface_id']??'';
 if(!preg_match('/^[a-z0-9]{1,16}$/',$id) || !isset($x->interfaces->{$id}))return $out;
 $i=$x->interfaces->{$id};$base=(string)$i->ipaddr;$prefix=(int)$i->subnet;$dev=(string)$i->if;
 if(!filter_var($base,FILTER_VALIDATE_IP,FILTER_FLAG_IPV4) || $prefix<24 || $prefix>30 || !preg_match('/^[a-zA-Z0-9_.]{1,32}$/',$dev))return $out;
 $mask=(-1 << (32-$prefix));$network=ip2long($base)&$mask;
 $private=(($network&0xff000000)===0x0a000000)||(($network&0xfff00000)===0xac100000)||(($network&0xffff0000)===0xc0a80000);
 if(!$private)return $out;
 $inside=fn($ip)=>filter_var($ip,FILTER_VALIDATE_IP,FILTER_FLAG_IPV4) && ((ip2long($ip)&$mask)===$network) && ip2long($ip)!==$network && ip2long($ip)!==($network|(~$mask&0xffffffff));
 $clean=fn($s)=>preg_match('/^[a-zA-Z0-9_.-]{1,100}$/',(string)$s)?(string)$s:'';
 $macok=fn($s)=>preg_match('/^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$/',$s);
 $out['interface_id']=$id;$out['interface']=$dev;$out['cidr']=long2ip($network).'/'.$prefix;
 $arp=[];exec('/usr/sbin/arp -an 2>/dev/null',$arp,$rc);
 $out['arp_available']=$rc===0;
 foreach($arp as $line)if(preg_match('/\(([0-9.]+)\) at ([0-9a-f:]+).* on (\S+)/i',$line,$m) && $m[3]===$dev && $inside($m[1]) && $macok(strtolower($m[2])))$out['arp'][]=['ip'=>$m[1],'mac'=>strtolower($m[2]),'interface'=>$dev];
 foreach(($x->dhcpd->{$id}->staticmap??[]) as $r){$ip=(string)$r->ipaddr;$mac=strtolower((string)$r->mac);if($inside($ip)&&$macok($mac))$out['reservations'][]=['ip'=>$ip,'mac'=>$mac,'hostname'=>$clean($r->hostname)];}
 // Read only the bounded ISC lease tail; retired Kea files are not evidence.
 $path='/var/dhcpd/var/db/dhcpd.leases';$f=@fopen($path,'rb');$out['lease_available']=false;
 if($f){$size=fstat($f)['size'];$limit=1048576;$out['partial']=$size>$limit;fseek($f,max(0,$size-$limit));$raw=stream_get_contents($f,$limit);fclose($f);$out['lease_available']=true;$out['lease_file_modified']=filemtime($path);
  preg_match_all('/lease\s+([0-9.]+)\s*\{([^{}]*)\}/s',$raw,$blocks,PREG_SET_ORDER);
  foreach(array_slice($blocks,-1024) as $b){if(!$inside($b[1])||!preg_match('/hardware ethernet\s+([0-9a-f:]+);/i',$b[2],$m))continue;$mac=strtolower($m[1]);if(!$macok($mac))continue;
   $row=['ip'=>$b[1],'mac'=>$mac,'hostname'=>'','state'=>'unknown','start'=>null,'end'=>null];
   if(preg_match('/client-hostname\s+"([^"]+)";/',$b[2],$m))$row['hostname']=$clean($m[1]);
   if(preg_match('/binding state\s+([a-z]+);/',$b[2],$m))$row['state']=$m[1];
   foreach(['starts'=>'start','ends'=>'end'] as $key=>$field)if(preg_match('/\b'.$key.'\s+\d\s+([0-9\/]+)\s+([0-9:]+);/',$b[2],$m)){$time=strtotime($m[1].' '.$m[2].' UTC');if($time!==false)$row[$field]=$time;}
   $out['leases'][]=$row;
  }
 }
 foreach(($x->OPNsense->unboundplus->hosts->host??[]) as $h){$ip=(string)$h->server;if($inside($ip)&&((string)$h->enabled!=='0'))$out['dns'][]=['ip'=>$ip,'hostname'=>$clean($h->host),'domain'=>$clean($h->domain),'source'=>'configured Unbound override'];}
 foreach(['arp','reservations','dns'] as $k)if(count($out[$k])>256){$out[$k]=array_slice($out[$k],0,256);$out['partial']=true;}
 $out['available']=$out['arp_available']||$out['lease_available'];
 $out['limits']=['ARP is a cache observation, not an online test.','DHCP names are client claims; reservations and DNS overrides are configuration.','IPv4 on the configured Wi-Fi interface only; no AP radio inventory, IPv6, packet inspection or firmware assessment.'];
 return $out;
}
