// Browser mirror of eligibility.py; cross-language behavior is checked by regression tests.
function assetIdentity(c){return {source_url:c.source_url??null,download_url:c.download_url??null};}
function sameAsset(a,b){return a?.source_url===b?.source_url&&a?.download_url===b?.download_url;}
function licenseOK(c,purpose='commercial'){
 const l=c.license||{},date=Date.parse(l.checked_at),age=Date.now()-date;
 if(l.recheck_error||!Number.isFinite(date)||age<0||age>30*86400000||!l.url?.startsWith('https://'))return false;
 if(typeof l.attribution_required!=='boolean'||l.attribution_required&&!l.attribution?.trim())return false;
 return l.status==='free-commercial'||l.status==='restricted'&&['editorial','educational'].includes(purpose)&&l.allowed_uses?.includes(purpose)&&l.conditions_confirmed===true&&Boolean(l.conditions?.trim());
}
function inspectedRange(c,trim){
 const v=c.verification||{},r=v.range;
 return Boolean(trim&&r&&['frames','playback'].includes(v.level)&&sameAsset(v.asset,assetIdentity(c))&&/^[0-9a-f]{64}$/.test(v.file_sha256||'')&&0<=r.in&&r.in<=trim.in&&trim.in<trim.out&&trim.out<=r.out&&r.out<=c.duration+.01);
}
function recommendationReady(c,trim,timing,purpose){return Boolean(c&&timing==='source'&&licenseOK(c,purpose)&&inspectedRange(c,trim));}
function fileReady(c,trim){return Boolean(c?.delivery&&c.verification.file_sha256===c.delivery.sha256&&sameAsset(c.delivery.asset,assetIdentity(c))&&trim&&trim.out<=c.delivery.probe.duration+.01);}
function creditText(decisions){
 const lines=['素材署名（按最终选择生成）',''],seen=new Set();
 for(const r of decisions){const c=r.candidate;if(!c)continue;const key=JSON.stringify([c.id,c.source_url,c.download_url]);if(seen.has(key))continue;seen.add(key);const l=c.license;
 lines.push(c.title,l.attribution||'署名信息待核验',c.source_url,'许可：'+(l.url||'待核验'),'改动：节选；其他裁切、调色或叠字请按实际成片补充。','署名位置：'+(l.credit_placement||'依单条许可，在视频简介或片尾'),'');}
 return lines.join('\n');
}
