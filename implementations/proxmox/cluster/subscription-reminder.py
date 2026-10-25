#!/usr/bin/python3
"""Suppress only the known login reminder; preserve real subscription status."""
import pathlib,hashlib,json,time,subprocess,os,fcntl
P=pathlib.Path('/usr/share/javascript/proxmox-widget-toolkit/proxmoxlib.js')
ROOT=pathlib.Path('/var/lib/daemon/proxmox-ui');ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
lock=(ROOT/'lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX)
OLD="""                        Ext.Msg.show({
                            title: gettext('No valid subscription'),
                            icon: Ext.Msg.WARNING,
                            message: Proxmox.Utils.getNoSubKeyHtml(res.data.url),
                            buttons: Ext.Msg.OK,
                            callback: function (btn) {
                                if (btn !== 'ok') {
                                    return;
                                }
                                orig_cmd();
                            },
                        });"""
NEW="""                        // DAEMON: dismiss login reminder only; subscription API stays unchanged.
                        orig_cmd();"""
s=P.read_text();digest=hashlib.sha256(s.encode()).hexdigest()
if NEW in s:state='already_applied'
elif s.count(OLD)!=1:
 state='unsupported_source_unchanged';subprocess.run(['logger','-p','daemon.warning','-t','daemon-proxmox-ui','Subscription reminder customization skipped: upstream source changed'],capture_output=True)
else:
 backup=ROOT/(digest+'.js');backup.write_text(s);backup.chmod(0o600)
 out=s.replace(OLD,NEW);assert out.count(NEW)==1 and out.count("url: '/nodes/localhost/subscription'")==s.count("url: '/nodes/localhost/subscription'")
 tmp=P.with_suffix('.daemon-new');tmp.write_text(out);tmp.chmod(P.stat().st_mode & 0o777);os.replace(tmp,P);state='applied'
receipt={'observed_at':time.time(),'state':state,'source_sha256':digest,'current_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'subscription_api_unchanged':True}
(ROOT/'current.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
