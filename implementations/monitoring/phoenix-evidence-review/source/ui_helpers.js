export function freshness(value,maxAge=600){
 const keys=['observed_at','generated_at','timestamp','updated_at'];
 const field=value&&keys.find(k=>Object.prototype.hasOwnProperty.call(value,k));
 const raw=field?value[field]:null;
 let observed=null;
 if((typeof raw==='number'||typeof raw==='string'&&raw.trim())&&typeof raw!=='boolean'){
  const numeric=Number(raw);
  observed=Number.isFinite(numeric)?(numeric>0?(numeric>1e12?numeric/1000:numeric):null):typeof raw==='string'?Date.parse(raw)/1000:null;
 }
 const valid=Number.isFinite(observed)&&observed>0&&Number.isFinite(new Date(observed*1000).getTime());
 if(value?.available===false)return {label:'Unavailable',kind:'bad',time:valid?observed:null};
 if(!valid||value?.available!==undefined&&typeof value.available!=='boolean'||value?.stale!==undefined&&value.stale!==null&&typeof value.stale!=='boolean'||!Number.isFinite(maxAge)||maxAge<=0)return {label:'Unverified',kind:'warn',time:null};
 const delta=Date.now()/1000-observed;
 if(delta < -5)return {label:'Clock mismatch',kind:'warn',time:observed,age:0,clockSkew:-delta};
 if(value?.timestamp_basis==='file_mtime')return {label:'Unverified',kind:'warn',time:observed,age:Math.max(0,delta)};
 const stale=value?.stale===true||delta>maxAge;
 return {label:stale?'Stale':'Current',kind:stale?'warn':'good',time:observed,age:Math.max(0,delta)};
}

export function safeURL(value){
 if(typeof value!=='string')return null;
 const text=value.trim();
 if(!text||text.startsWith('//')||text.includes('\\'))return null;
 try{const url=new URL(text,location.origin);return ['https:','http:'].includes(url.protocol)&&!url.username&&!url.password?url.href:null}catch{return null}
}

export function pageDataStatus({signedIn=false,loading=false,pending=false,keys=[],failed=[],loaded=[],version=''}){
 if(!signedIn)return {label:'Protected workspace',kind:'unknown'};
 const scope=[...new Set(keys)],suffix=version?' · Version '+version:'';
 const failures=scope.filter(k=>failed.includes(k)).length;
 if(failures)return {label:failures+' page source request'+(failures===1?'':'s')+' failed'+suffix,kind:'bad'};
 if(pending)return {label:'New page data ready · View kept open'+suffix,kind:'warn'};
 if(loading)return {label:'Loading page data'+suffix,kind:'unknown'};
 const missing=scope.filter(k=>!loaded.includes(k)).length;
 if(missing)return {label:'Awaiting '+missing+' page source'+(missing===1?'':'s')+suffix,kind:'warn'};
 if(!scope.length)return {label:'No page data sources selected'+suffix,kind:'unknown'};
 return {label:'Page data loaded'+suffix,kind:'good'};
}
