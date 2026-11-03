"""Validate fresh observations without converting an old check into new proof."""
def validate(baseline,current,now,observed_at,switch_boot_window,parse_uptime):
 if not 0<=now-observed_at<=300:raise ValueError('Infrastructure observation is stale')
 required={'cerberus','relayx','arrakis','caladan'}
 if set(current)!=required:raise ValueError('Incomplete infrastructure cohort')
 c=current['cerberus'];b=baseline['cerberus']
 if not (c['boot']!=b['boot'] and c['dns_running'] and c['filter_enabled'] and c['wireguard_available'] and c['wireguard_interfaces']==b['wireguard_interfaces'] and not c['update_running'] and not c['firmware_worker_active']):raise ValueError('Firewall recovery is not verified')
 for name in ['arrakis','caladan']:
  n=current[name]
  if not (n['boot_id']!=baseline[name]['boot_id'] and n['pools_online'] and n['locked_count']==0 and n['automatic_unlock_ready'] and n['critical_job_count']==0 and not n['resilver_active']):raise ValueError('Storage recovery is not verified')
 boot=observed_at-parse_uptime(current['relayx'])
 if not switch_boot_window[0]-10<=boot<=switch_boot_window[1]+10:raise ValueError('Switch uptime does not match the recorded reboot')
 return {name:True for name in required}
