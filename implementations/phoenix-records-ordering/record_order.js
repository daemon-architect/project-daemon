function orderedWorkRecords(document){
 const number=part=>Number(part.match(/^#{2,3} E(\d+)\b/)?.[1]??-1);
 return String(document).split(/\n(?=###? )/).filter(part=>/^#{2,3} E\d+\b/.test(part)).sort((a,b)=>number(b)-number(a));
}
function latestWorkSummary(document){
 const records=orderedWorkRecords(document);
 return records.length?records.slice(0,2).join('\n\n'):String(document).split(/\n(?=## )/).slice(0,3).join('\n');
}
