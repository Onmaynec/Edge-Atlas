'use strict';

const data = globalThis.EDGEATLAS_DATA;
const el = id => document.getElementById(id);
const strings = {
  ru: {heading:'Данные на границе.',subtitle:'Точные входы, ожидаемые результаты и профили для проверки программ.',downloads:'Релизы',totalLabel:'проверенных записей',categoryLabel:'категорий',operationLabel:'операций',filterTitle:'Фильтры',queryLabel:'Поиск',queryPlaceholder:'ID, название, тег, байты…',categorySelectLabel:'Категория',operationSelectLabel:'Операция',scopeLabel:'Область',tagLabel:'Тег',reset:'Сбросить фильтры',filterNote:'Политики EdgeAtlas не являются универсальными нормативными требованиями.',resultsTitle:'Записи',all:'Все',normative:'Нормативный',policy:'Политика',previous:'Назад',next:'Далее',empty:'Ничего не найдено. Измените условия поиска.',close:'Закрыть',inputHeading:'Вход',expectedHeading:'Ожидание',copy:'Копировать JSON',source:'Источник методики',rawTitle:'Полная запись JSON',issues:'Сообщить об ошибке',copied:'Скопировано',copyFailed:'Копирование недоступно; раскройте JSON.',matches:'совпадений',page:'Страница'},
  en: {heading:'Data at the edge.',subtitle:'Exact inputs, expected results and profiles for testing software.',downloads:'Releases',totalLabel:'verified cases',categoryLabel:'categories',operationLabel:'operations',filterTitle:'Filters',queryLabel:'Search',queryPlaceholder:'ID, title, tag, bytes…',categorySelectLabel:'Category',operationSelectLabel:'Operation',scopeLabel:'Scope',tagLabel:'Tag',reset:'Reset filters',filterNote:'EdgeAtlas policies are not universal normative requirements.',resultsTitle:'Cases',all:'All',normative:'Normative',policy:'Policy',previous:'Previous',next:'Next',empty:'No results. Try different filters.',close:'Close',inputHeading:'Input',expectedHeading:'Expected',copy:'Copy JSON',source:'Method reference',rawTitle:'Full JSON record',issues:'Report an issue',copied:'Copied',copyFailed:'Copy unavailable; expand JSON instead.',matches:'matches',page:'Page'}
};
Object.assign(strings.ru,{introducedLabel:'Версия записи',referenceLabel:'Источник',exportSelection:'Скачать выборку JSONL',coverageTitle:'Покрытие категорий',sqlHeading:'SQL-шаблон / сценарий'});
Object.assign(strings.en,{introducedLabel:'Record version',referenceLabel:'Reference',exportSelection:'Download filtered JSONL',coverageTitle:'Category coverage',sqlHeading:'SQL template / scenario'});
const state = {lang:'ru',page:0,selected:null};
const pageSize = 24;
const categoryById = new Map(data.categories.map(c => [c.id,c]));
const byId = new Map(data.cases.map(c => [c.id,c]));
const records = data.cases.map(c => ({case:c,search:[c.id,c.title.ru,c.title.en,c.description.ru,c.description.en,c.operation,c.category,c.expectations[0].profile,c.expectations[0].scope,c.tags.join(' '),c.introduced_in,c.provenance.reference,data.operations[c.operation].sql||'',JSON.stringify(c.input),JSON.stringify(c.expectations[0].value),JSON.stringify(c.byte_facts||{})].join(' ').toLowerCase()}));
const option = (value,label) => {const node=document.createElement('option');node.value=value;node.textContent=label;return node;};
const t = key => strings[state.lang][key];
function setOptions(id,items) {
  const node=el(id), selected=node.value;
  node.replaceChildren(option('',t('all')),...items.map(([value,label])=>option(value,label)));
  if ([...node.options].some(o=>o.value===selected)) node.value=selected;
}
function updateOperations() {
  setOptions('operation',Object.entries(data.operations).filter(([,v])=>!el('category').value||v.category===el('category').value).map(([k])=>[k,k]));
}
function setLanguage(lang) {
  state.lang=lang;
  document.documentElement.lang=lang;
  el('language').textContent=lang==='ru'?'EN':'RU';
  el('total').textContent=data.cases.length.toLocaleString(lang);
  for (const [id,key] of Object.entries({'heading':'heading','subtitle':'subtitle','downloads':'downloads','total-label':'totalLabel','category-label':'categoryLabel','operation-label':'operationLabel','filter-title':'filterTitle','query-label':'queryLabel','category-select-label':'categorySelectLabel','operation-select-label':'operationSelectLabel','scope-label':'scopeLabel','tag-label':'tagLabel','reset':'reset','filter-note':'filterNote','results-title':'resultsTitle','previous':'previous','next':'next','close':'close','input-heading':'inputHeading','expected-heading':'expectedHeading','copy':'copy','source':'source','raw-title':'rawTitle','issues':'issues','introduced-label':'introducedLabel','reference-label':'referenceLabel','export-selection':'exportSelection','coverage-title':'coverageTitle','sql-heading':'sqlHeading'})) el(id).textContent=t(key);
  el('query').placeholder=t('queryPlaceholder');
  setOptions('category',data.categories.filter(c=>c.available).map(c=>[c.id,c[state.lang]]));
  updateOperations();
  setOptions('scope',[['normative',t('normative')],['policy',t('policy')]]);
  setOptions('introduced',[...new Set(data.cases.map(c=>c.introduced_in))].sort().map(v=>[v,v]));
  setOptions('reference',Object.entries(data.references).map(([k,v])=>[k,k+' · '+v.version]));
  const totals=new Map();for(const c of data.cases)totals.set(c.category,(totals.get(c.category)||0)+1);
  el('coverage').replaceChildren(...data.categories.map(c=>{const b=document.createElement('button');b.type='button';b.textContent=c[state.lang]+' · '+(totals.get(c.id)||0).toLocaleString(lang);b.addEventListener('click',()=>{reset();el('category').value=c.id;updateOperations();render();});return b;}));
  setOptions('tag',[...new Set(data.cases.flatMap(c=>c.tags))].sort().map(v=>[v,v]));
  render();
  if (state.selected) showDetails(state.selected,false);
}
function getMatches() {
  const q=el('query').value.trim().toLowerCase(), cat=el('category').value, op=el('operation').value, scope=el('scope').value, tag=el('tag').value, version=el('introduced').value, reference=el('reference').value;
  return records.filter(({case:c,search})=>(!q||search.includes(q))&&(!cat||c.category===cat)&&(!op||c.operation===op)&&(!scope||c.expectations[0].scope===scope)&&(!tag||c.tags.includes(tag))&&(!version||c.introduced_in===version)&&(!reference||c.provenance.reference===reference)).map(r=>r.case);
}
function makeRow(c) {
  const button=document.createElement('button');button.className='row';button.type='button';
  const inner=document.createElement('span');
  for(const [name,value] of [['id',c.id],['title',c.title[state.lang]],['op',c.operation]]) {const span=document.createElement('span');span.className=name;span.textContent=value;inner.append(span);}
  const pill=document.createElement('span');pill.className='pill';pill.textContent=t(c.expectations[0].scope);
  button.append(inner,pill);
  button.addEventListener('click',()=>showDetails(c,true));
  return button;
}
function render() {
  const matches=getMatches(), pages=Math.max(1,Math.ceil(matches.length/pageSize));state.page=Math.min(state.page,pages-1);
  el('export-selection').disabled=!matches.length;
  el('result-count').textContent=matches.length.toLocaleString(state.lang)+' '+t('matches');
  el('page-number').textContent=t('page')+' '+(state.page+1)+' / '+pages;
  el('previous').disabled=state.page===0;el('next').disabled=state.page===pages-1;
  el('rows').replaceChildren(...matches.slice(state.page*pageSize,(state.page+1)*pageSize).map(makeRow));
  if(!matches.length){const empty=document.createElement('p');empty.className='empty';empty.textContent=t('empty');el('rows').append(empty);}
}
function format(value) {
  return JSON.stringify(value,null,2).replace(/[\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
}
function showDetails(c,scroll) {
  state.selected=c;
  el('details').hidden=false;
  el('detail-title').textContent=c.id+' · '+c.title[state.lang];
  el('detail-description').textContent=c.description[state.lang];
  el('detail-input').textContent=format(c.input);
  el('detail-expected').textContent=format(c.expectations[0].value);
  el('raw').textContent=format(c);
  const op=data.operations[c.operation];
  el('sql-panel').hidden=!op.sql;
  el('detail-sql').textContent=op.sql||'';
  el('detail-meta').textContent=[c.operation,c.introduced_in,op.dialect||'',c.expectations[0].profile,t(c.expectations[0].scope),c.license,c.provenance.method,c.tags.join(', '),categoryById.get(c.category)[state.lang],...Object.entries(c.byte_facts||{}).map(([field,fact])=>field+': '+fact.length+' B · sha256 '+fact.sha256)].join(' · ');
  const reference=data.references[c.provenance.reference].url;
  el('source').href=reference.startsWith('https://')?reference:'https://github.com/Onmaynec/Edge-Atlas/blob/v'+data.version+'/'+reference;
  el('copy-status').textContent='';
  if(scroll){history.replaceState(null,'','#'+encodeURIComponent(c.id));el('details').scrollIntoView({block:'start'});}
}
function closeDetails(){state.selected=null;el('details').hidden=true;history.replaceState(null,'',location.pathname+location.search);}
function reset(){for(const id of ['query','category','operation','scope','tag','introduced','reference'])el(id).value='';updateOperations();state.page=0;render();}
el('total').textContent=data.cases.length.toLocaleString('ru');
el('category-count').textContent=data.categories.filter(c=>c.available).length;
el('operation-count').textContent=Object.keys(data.operations).length;
el('version').textContent='v'+data.version;
el('language').addEventListener('click',()=>setLanguage(state.lang==='ru'?'en':'ru'));
el('query').addEventListener('input',()=>{state.page=0;render();});
for(const id of ['category','operation','scope','tag','introduced','reference'])el(id).addEventListener('change',()=>{if(id==='category')updateOperations();state.page=0;render();});
el('reset').addEventListener('click',reset);
el('export-selection').addEventListener('click',()=>{const matches=getMatches();if(!matches.length)return;const url=URL.createObjectURL(new Blob([matches.map(c=>JSON.stringify(c)).join('\n')+'\n'],{type:'application/x-ndjson'}));const a=document.createElement('a');a.href=url;a.download='edgeatlas-selection.jsonl';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
el('previous').addEventListener('click',()=>{state.page--;render();});
el('next').addEventListener('click',()=>{state.page++;render();});
el('close').addEventListener('click',closeDetails);
el('copy').addEventListener('click',async()=>{if(!state.selected)return;try{await navigator.clipboard.writeText(JSON.stringify(state.selected,null,2));el('copy-status').textContent=t('copied');}catch{el('copy-status').textContent=t('copyFailed');}});
window.addEventListener('hashchange',()=>{const c=byId.get(location.hash.slice(1));if(c)showDetails(c,true);});
setLanguage('ru');
if(byId.has(location.hash.slice(1)))showDetails(byId.get(location.hash.slice(1)),true);
