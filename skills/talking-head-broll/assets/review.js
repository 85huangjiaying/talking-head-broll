'use strict';
const project = JSON.parse(document.getElementById('project-data').textContent);
const $ = id => document.getElementById(id);
const routes = {stock:'实拍示意',metaphor:'视觉隐喻',evidence:'需要真实证据',graphic:'建议图解',host:'保留口播'};
const levels = {discovered:'尚未核验',metadata:'已核对源页',frames:'已检查抽帧',playback:'已检查播放'};
const licenses = {'free-commercial':'源页标注可免费商用',restricted:'用途受限：查看具体条件',paid:'需要付费授权',unknown:'授权待核验'};
const storageKey = 'talking-head-broll:' + project.id + ':' + project.fingerprint;
let choices = {}, trims = {}, index = Math.max(0,project.beats.findIndex(b=>b.candidates?.length)), candidateIndex = 0;
const element = (tag, text, className) => {const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(className)e.className=className;return e;};
const currentBeat = () => project.beats[index];
const selectedId = b => Object.hasOwn(choices,b.id)?choices[b.id]:b.selected;
const isStock = b => ['stock','metaphor'].includes(b.route);
const quoteFor = b => b.cue_ids.map(id=>project.transcript.cues.find(c=>c.id===id)?.text||'').join(' ');
const clock = value => value===null||value===undefined?'未对时':`${String(Math.floor(value/60)).padStart(2,'0')}:${(value%60).toFixed(1).padStart(4,'0')}`;
const timeRange = b => b.start===null?'按语义排序':`${clock(b.start)} – ${clock(b.end)}`;
const candidateAt = () => (currentBeat().candidates||[])[candidateIndex];
const trimFor = (b,c) => trims[b.id]?.[c.id] || c.trim;
const safeHref = url => {try {const u=new URL(url);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null;}catch{return null;}};
const localMedia = url => typeof url==='string'&&/^media\/[A-Za-z0-9_-]+\.(mp4|jpg)$/.test(url)?url:null;
function link(label,url) {const a=element('a',label);const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('class','inline-icon');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.7');const path=document.createElementNS(svg.namespaceURI,'path');path.setAttribute('d','M14 4h6v6M20 4 10 14M10 4H4v16h16v-6');svg.append(path);a.append(svg);a.href=safeHref(url)||'#';a.target='_blank';a.rel='noopener noreferrer';return a;}
function notify(message){$('notice').textContent=message;$('notice').hidden=false;}
function save(){try{localStorage.setItem(storageKey,JSON.stringify({choices,trims}));$('save-status').textContent='选择已保存在此浏览器';}catch{$('save-status').textContent='请导出清单保存选择';}}
function validateSelection(data){
 if(data.project_id!==project.id||data.fingerprint!==project.fingerprint)throw Error('这份清单属于另一份逐字稿或版本，请导入当前项目的选片清单。');
 if(!data.choices||typeof data.choices!=='object'||Array.isArray(data.choices))throw Error('缺少选片记录。');
 for(const [bid,cid] of Object.entries(data.choices)){
  const b=project.beats.find(b=>b.id===bid);
  if(!b||cid!==null&&(!isStock(b)||!b.candidates.some(c=>c.id===cid)))throw Error('清单包含不存在的镜头。');
 }
 for(const [bid,items] of Object.entries(data.trims||{})){
  const b=project.beats.find(b=>b.id===bid);if(!b||!items||typeof items!=='object'||Array.isArray(items))throw Error('镜头范围无效。');
  for(const [cid,trim] of Object.entries(items)){
   const c=b.candidates.find(c=>c.id===cid);if(!c)throw Error('镜头范围引用了不存在的素材。');
   checkTrim(b,c,trim.in,trim.out);
  }
 }
}
try{const old=JSON.parse(localStorage.getItem(storageKey)||'null');if(old){validateSelection({project_id:project.id,fingerprint:project.fingerprint,...old});choices=old.choices;trims=old.trims||{};}}catch{$('save-status').textContent='使用项目默认选片';}
function checkTrim(b,c,start,end){
 const fail=(message,field)=>{const e=Error(message);e.field=field;throw e;};
 if(!Number.isFinite(start)||start<0)fail('入点必须为不小于 0 的秒数。','trim-in');
 if(!Number.isFinite(start)||!Number.isFinite(end)||start<0||end<=start||!Number.isFinite(c.duration)||end>c.duration+.01)fail('出点必须大于入点，并位于原片时长内。','trim-out');
 if(b.start!==null&&end-start>b.end-b.start+.01)fail('取用时长超过口播槽位，请缩短镜头。','trim-out');
}
function stateLabel(b){if(['evidence','graphic'].includes(b.route))return '待补充';if(!isStock(b)||Object.hasOwn(choices,b.id)&&choices[b.id]===null)return '口播';return selectedId(b)?'已选':'待选';}
function navigate(i){index=Math.max(0,Math.min(project.beats.length-1,i));const b=currentBeat();candidateIndex=Math.max(0,(b.candidates||[]).findIndex(c=>c.id===selectedId(b)));render();const rail=$('beat-list'),active=rail.querySelector('[aria-current="true"]');if(active&&rail.scrollWidth>rail.clientWidth){const r=rail.getBoundingClientRect(),a=active.getBoundingClientRect();if(a.left<r.left)rail.scrollLeft-=r.left-a.left;else if(a.right>r.right)rail.scrollLeft+=a.right-r.right;}}
function renderRundown(){
 const list=$('beat-list');list.replaceChildren();let shown=0;
 project.beats.forEach((b,i)=>{
  const state=stateLabel(b), filter=$('filter').value;
  if(filter==='pending'&&state!=='待选'||filter==='selected'&&!selectedId(b)||filter==='evidence'&&!['evidence','graphic'].includes(b.route))return;
  shown++;const button=element('button',undefined,'beat-button');button.setAttribute('aria-current',String(i===index));button.dataset.focus='beat-'+b.id;
  const top=element('span',undefined,'beat-top');top.append(element('span',`${String(i+1).padStart(2,'0')} / ${clock(b.start)}`,'beat-index'),element('span',state,'beat-state'+(state==='待补充'?' warning':'')));
  button.append(top,element('strong',b.intent),element('span',quoteFor(b),'beat-snippet'));button.onclick=()=>navigate(i);list.append(button);
 });
 if(!shown)list.append(element('p','这个筛选下没有段落。','empty-list'));
 const total=project.beats.filter(isStock).length, picked=project.beats.filter(b=>selectedId(b)).length;
 $('progress').textContent=`${picked} / ${total} 已选`;
}
function renderTimeline(){
 const timeline=$('timeline');timeline.replaceChildren();let coverage=0;
 project.beats.forEach((b,i)=>{
  const c=b.candidates.find(c=>c.id===selectedId(b));if(c)coverage+=(trimFor(b,c)?.out||0)-(trimFor(b,c)?.in||0);
  const button=element('button',undefined,c?'stock':isStock(b)?'host':b.route);button.style.flex=String(b.start===null?1:b.end-b.start);button.setAttribute('aria-current',String(i===index));button.dataset.focus='timeline-'+b.id;button.title=quoteFor(b);button.append(element('span',b.intent),element('small',clock(b.start)));button.onclick=()=>navigate(i);timeline.append(button);
 });
 $('coverage').textContent=project.transcript.timing==='source'?`已定取用范围 ${coverage.toFixed(1)} 秒`:'未对时：导出保留空时间码';
}
function showEmpty(b){
 const box=element('div',undefined,'empty-view');const factual=['evidence','graphic'].includes(b.route);
 box.append(element('span',factual?'?':'A','empty-mark'),element('h3',factual?'这里需要真实信息':isStock(b)?'还没有合适的候选':'让讲述者留在画面里'),element('p',b.visual));$('viewer').append(box);
 $('video-message').textContent=isStock(b)?'可继续在 Codex 中细化检索；先保留口播，不用不相关镜头凑数。':'此段不自动填入库存视频。';
}
function renderCandidate(b,c){
 $('viewer').replaceChildren();$('candidate-detail').replaceChildren();$('candidate-notes').replaceChildren();$('video-message').textContent='';
 $('trim-editor').hidden=!c||!c.duration;$('trim-feedback').textContent='';for(const id of ['trim-in','trim-out'])$(id).removeAttribute('aria-invalid');
 if(!c){showEmpty(b);return;}
 const remote=safeHref(c.preview_url||c.download_url), local=localMedia(c.local_preview), src=local||remote;
 if(src){
  const video=document.createElement('video');video.controls=true;video.muted=true;video.playsInline=true;video.preload='none';const poster=localMedia(c.local_thumbnail)||safeHref(c.thumbnail_url);if(poster)video.poster=poster;video.src=src;video.setAttribute('aria-label',c.title);
  const trim=trimFor(b,c);
  video.addEventListener('loadedmetadata',()=>{if(trim&&trim.in<video.duration)video.currentTime=trim.in;$('video-message').textContent='素材静音预览 · 取用范围仅为剪辑建议，可在右侧调整';});
  video.addEventListener('timeupdate',()=>{const active=trimFor(b,c);if(active&&video.currentTime>=active.out){video.pause();video.currentTime=active.in;}});
  let usingLocal=Boolean(local);
  video.addEventListener('error',()=>{if(usingLocal&&remote){usingLocal=false;video.src=remote;video.load();return;}$('video-message').replaceChildren(document.createTextNode('预览暂不可用。'),link('打开原片页面重试',c.source_url));});
  $('viewer').append(video);$('video-message').textContent=local?'已下载到本地 · 点击播放检查动作与构图':'点击播放检查动作、构图和连续性；视频不会自动下载。';
 }else{const box=element('div',undefined,'empty-view');box.append(element('h3','前往原片页面预览'),element('p','已找到具体视频，直链尚未核验。'));$('viewer').append(box);}
 const details=element('div');details.append(element('strong',c.title),element('p',`${c.provider||'素材来源'}${c.author?' · '+c.author:''} · ${c.duration?c.duration.toFixed(1)+' 秒':'时长待核验'}${c.width?' · '+c.width+' × '+c.height:''}`));
 const sourceLinks=element('div');sourceLinks.append(link('打开原片',c.source_url));$('candidate-detail').append(details,sourceLinks);
 const notes=$('candidate-notes');notes.append(element('h3','这条素材的适配理由'),element('p',c.reason));
 if(c.caveat)notes.append(element('h3','使用时留意'),element('p',c.caveat));
 const status=element('div',undefined,'status-row');status.append(element('span',(['frames','playback'].includes(c.verification.level)&&!inspectedRange(c,trimFor(b,c)))?'取用范围待复核':(levels[c.verification.level]||'待核验'),'tag'),element('span',licenses[c.license.status],c.license.status==='free-commercial'?'tag':'tag warning'));notes.append(status);
 if(c.license.conditions)notes.append(element('p',c.license.conditions,'quiet'));
 if(!licenseOK(c,project.purpose))notes.append(element('p','授权核验记录不完整、超过 30 天或不适用于当前用途，需要重新核验。','quiet'));
 if(c.license.url){const p=element('p');p.append(link('查看这一条的授权',c.license.url));notes.append(p);}
 if(c.verification.note)notes.append(element('p',c.verification.note,'quiet'));
 const other=project.beats.filter(x=>x.id!==b.id&&selectedId(x)===c.id);if(other.length)notes.append(element('p','这条素材已用于其他段落，注意重复画面。','quiet'));
 const trim=trimFor(b,c);$('trim-in').value=trim?.in??0;$('trim-out').value=trim?.out??Math.min(c.duration||0,b.suggested_duration);
 $('trim-hint').textContent=`原片 ${c.duration?.toFixed(1)||'?'} 秒；${b.start===null?'当前逐字稿没有时间码':`口播槽位 ${(b.end-b.start).toFixed(1)} 秒`}。${trim?'':'尚未定取用范围。'}`;
}
function render(){
 const focused=document.activeElement?.dataset.focus;const scroll=Object.fromEntries(['beat-list','timeline','candidates'].map(id=>[id,$(id).scrollLeft]));
 const b=currentBeat(),c=candidateAt();renderRundown();renderTimeline();
 $('beat-time').textContent=timeRange(b);$('route-label').textContent=routes[b.route];$('position').textContent=`${index+1} / ${project.beats.length}`;$('previous').disabled=index===0;$('next').disabled=index===project.beats.length-1;
 $('quote').textContent=quoteFor(b);$('intent').textContent=b.intent;$('visual').textContent=b.visual;$('reason').textContent=b.reason;
 renderCandidate(b,c);const state=element('p',undefined,'quiet');if(c){const rec=recommendationReady(c,trimFor(b,c),project.transcript.timing,project.purpose);state.textContent=rec?(fileReady(c,trimFor(b,c))?'推荐已核验 · 文件在生成页面时已核验':'推荐已核验 · 文件尚未就绪'):'推荐待核验';$('candidate-notes').append(state);}
 $('candidate-count').textContent=b.candidates.length?`${b.candidates.length} 条候选`:'无需硬配';
 const list=$('candidates');list.replaceChildren();
 b.candidates.forEach((item,i)=>{
  const button=element('button',undefined,'candidate');button.dataset.focus='candidate-'+item.id;button.setAttribute('aria-pressed',String(i===candidateIndex));button.setAttribute('aria-label',`预览候选 ${i+1}：${item.title}`);
  const thumb=localMedia(item.local_thumbnail)||safeHref(item.thumbnail_url);
  if(thumb){const img=document.createElement('img');img.src=thumb;img.alt=item.title;img.loading='lazy';img.referrerPolicy='no-referrer';img.onerror=()=>{img.replaceWith(element('span','缩略图暂不可用','thumb-fallback'));};button.append(img);}else button.append(element('span','打开原片预览','thumb-fallback'));
  const text=element('span',undefined,'candidate-text');text.append(element('strong',item.title),element('small',`${selectedId(b)===item.id?'已选 · ':''}${item.provider} · ${item.duration?item.duration.toFixed(1):'?'}s`));button.append(text);button.onclick=()=>{candidateIndex=i;render();};list.append(button);
 });
 $('candidate-heading').textContent=b.candidates.length?'比较镜头':'画面安排';
 $('selection-actions').hidden=!isStock(b);$('select-candidate').disabled=!c||!licenseOK(c,project.purpose);$('select-candidate').textContent=c&&selectedId(b)===c.id?'已采用这个镜头':'采用这个镜头';
 $('keep-host').textContent=Object.hasOwn(choices,b.id)&&choices[b.id]===null?'已保留口播':'这段保留口播';
 const warnings=(project.search_report||[]).filter(x=>x.warnings?.length).length;
 $('footer-status').textContent=warnings?`${warnings} 条检索有提示，完整记录见 project.json。`:'候选与授权均保留原片来源；抽帧检查不等于逐帧审片。';
 for(const [id,left] of Object.entries(scroll))$(id).scrollLeft=left;
 if(focused){const target=[...document.querySelectorAll('[data-focus]')].find(e=>e.dataset.focus===focused);target?.focus({preventScroll:true});}
}
function manifest(){
 const all=Object.fromEntries(project.beats.map(b=>[b.id,selectedId(b)||null]));
 return {version:1,project_id:project.id,fingerprint:project.fingerprint,choices:all,trims,timing:project.transcript.timing,aspect:project.aspect,audio:'preserve_original_speech; mute_stock_audio',decisions:project.beats.map(b=>{
  const original=b.candidates.find(c=>c.id===selectedId(b)),c=original?{...original,trim:trimFor(b,original)}:null;
  return {beat_id:b.id,cue_ids:b.cue_ids,timeline_in:b.start,timeline_out:b.end,route:c?b.route:isStock(b)?'host':b.route,
   recommendation_ready:recommendationReady(c,c?.trim,project.transcript.timing,project.purpose),ready_to_edit:recommendationReady(c,c?.trim,project.transcript.timing,project.purpose)&&fileReady(c,c?.trim),candidate:c,reason:b.reason};})};
}
function download(name,text,type){const url=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function csvCell(value){let s=value===null||value===undefined?'':String(value);if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}
$('project-title').textContent=project.title;$('project-summary').textContent=project.summary||'逐字稿驱动选片 · 真实来源 · 可修改';$('demo-label').textContent=project.demo?'演示逐字稿':'';$('timing-label').textContent=project.transcript.timing==='source'?'使用原始时间码':'未对时';$('aspect-label').textContent=project.aspect;
$('timeline-note').textContent=project.transcript.timing==='source'?'槽位按时间排序；空隙沿用原口播':'只有语义顺序，不生成假时间码';
$('previous').onclick=()=>navigate(index-1);$('next').onclick=()=>navigate(index+1);$('filter').onchange=renderRundown;
$('select-candidate').onclick=()=>{const c=candidateAt();if(!c||!licenseOK(c,project.purpose))return;choices[currentBeat().id]=c.id;save();render();};
$('keep-host').onclick=()=>{choices[currentBeat().id]=null;save();render();};
$('apply-trim').onclick=()=>{try{const b=currentBeat(),c=candidateAt(),start=Number($('trim-in').value),end=Number($('trim-out').value);checkTrim(b,c,start,end);trims[b.id]??={};trims[b.id][c.id]={in:start,out:end};save();render();const video=$('viewer').querySelector('video');if(video)video.load();$('trim-feedback').textContent=inspectedRange(c,{in:start,out:end})?'取用范围已更新。':'取用范围已更新；新范围需要重新审片。';}catch(e){$('trim-feedback').textContent=e.message;if(e.field){$(e.field).setAttribute('aria-invalid','true');$(e.field).focus({preventScroll:true});}}};
$('export-json').onclick=()=>{download('broll-selections.json',JSON.stringify(manifest(),null,2),'application/json');notify('已导出选片清单，包含真实来源、时间槽位和取用范围。保留此文件可在其他浏览器恢复选择。');};
$('export-credits').onclick=()=>download('credits.txt',creditText(manifest().decisions),'text/plain;charset=utf-8');
$('export-csv').onclick=()=>{const rows=[['beat','timeline_in','timeline_out','route','source_in','source_out','title','source_url','license','ready_to_edit']];for(const r of manifest().decisions){const c=r.candidate||{};rows.push([r.beat_id,r.timeline_in,r.timeline_out,r.route,c.trim?.in,c.trim?.out,c.title,c.source_url,c.license?.status,r.ready_to_edit]);}download('broll-edit-list.csv','\ufeff'+rows.map(r=>r.map(csvCell).join(',')).join('\r\n'),'text/csv;charset=utf-8');};
$('import-button').onclick=()=>$('selection-file').click();$('selection-file').onchange=async e=>{const file=e.target.files[0];if(!file)return;try{if(file.size>5000000)throw Error('清单不能超过 5 MB。');const data=JSON.parse(await file.text());validateSelection(data);choices=data.choices;trims=data.trims||{};save();navigate(index);notify('选片记录已恢复。');}catch(error){notify(error instanceof SyntaxError?'JSON 格式不正确，请重新导出原清单。':error.message);}finally{e.target.value='';}};
$('new-task').onclick=()=>$('new-dialog').showModal();$('copy-task').onclick=async()=>{try{await navigator.clipboard.writeText($('task-text').value);$('copy-status').textContent='已复制。回到 Codex 粘贴，并附上你的逐字稿。';}catch{$('task-text').select();$('copy-status').textContent='请按 Command+C / Ctrl+C 复制已选中的指令。';}};
document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)||$('new-dialog').open)return;if(e.key==='ArrowLeft'&&!e.target.closest('video')){e.preventDefault();navigate(index-1);}if(e.key==='ArrowRight'&&!e.target.closest('video')){e.preventDefault();navigate(index+1);}});
render();
