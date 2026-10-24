export const endpoints={wazuh:"security/infrastructure",cases:"security/cases",environment:"environment",shodan:"shodan",caladanNetwork:"caladan/network",bandwidth:"bandwidth",bandwidthActivity:"bandwidth/activity",inventory:"inventory",services:"services",security:"security/brief",coverage:"security/deep-status",cerberus:"cerberus",protonEgress:"proton-egress",operations:"operations",health:"health",arrakis:"arrakis",pki:"pki",recovery:"lab-recovery",traffic:"traffic",plex:"plex/usage",plexHealth:"plex",mediaPipeline:"media/pipeline",enterprise:"enterprise-record",improvements:"security/improvements"};
export class SessionExpired extends Error {}
export async function request(path,options={}) {
 const controller=options.signal?null:new AbortController();
 const timer=controller?setTimeout(()=>controller.abort(),15000):null;
 try {
  const response=await fetch('/api/v1/'+path,{credentials:'same-origin',...options,signal:options.signal||(controller&&controller.signal)});
  if(response.status===401){
   if(path==='login'){
    const detail=await response.json().catch(()=>null);
    if(detail?.error==='Too many attempts. Try again in five minutes.')throw new Error('Too many attempts. Wait five minutes before trying again.');
    throw new Error('Incorrect Phoenix password. Check the password and try again.');
   }
   throw new SessionExpired('Sign in to continue');
  }
  if(!response.ok){
   if(['operations','media/encrypted-cleanup','reminders'].includes(path)&&options.method==='POST'&&[400,403,409,503].includes(response.status)){
    const detail=await response.json().catch(()=>null);
    if(typeof detail?.error==='string'&&detail.error.length<=240)throw new Error(detail.error);
   }
   if(path==='login'&&response.status===403)throw new Error('Sign-in request rejected. Reload this Phoenix page and try again.');
   throw new Error('Source unavailable ('+response.status+')');
  }
  return await response.json();
 }catch(error){
  if(controller&&controller.signal.aborted)throw new Error('Phoenix request timed out. Check the connection and retry.');
  if(error instanceof TypeError)throw new Error('Unable to reach Phoenix. Check the connection and certificate trust.');
  throw error;
 }finally{if(timer!==null)clearTimeout(timer);}
}
export function freshness(value,maxAge=600){
 const raw=value?.observed_at||value?.generated_at||value?.timestamp||value?.updated_at;
 const numeric=Number(raw);
 const observed=Number.isFinite(numeric)&&numeric>0?(numeric>1e12?numeric/1000:numeric):Date.parse(raw)/1000;
 if(value?.available===false)return {label:"Unavailable",kind:"bad",time:Number.isFinite(observed)?observed:null};
 if(!observed)return {label:"Unverified",kind:"warn",time:null};
 const age=Math.max(0,Date.now()/1000-observed);
 return {label:value?.stale||age>maxAge?"Stale":"Current",kind:value?.stale||age>maxAge?"warn":"good",time:observed,age};
}
export function safeURL(value){if(typeof value!=="string"||!value.trim()||value.startsWith("//"))return null;try{const url=new URL(value,location.origin);return ["https:","http:"].includes(url.protocol)?url.href:null}catch{return null}}
