import {createReadStream,readFileSync} from 'node:fs';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {createInterface} from 'node:readline';
import {resolve,join} from 'node:path';
import {isDeepStrictEqual} from 'node:util';
import assert from 'node:assert/strict';

export const VERSION='0.7.0';
export const SUPPORTED_SCHEMAS=Object.freeze(Array.from({length:7},(_,i)=>'0.'+(i+1)+'.0'));
export class DatasetError extends Error {
  constructor(message){super(message);this.name='DatasetError';}
}
const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const typed=v=>object(v)&&Object.keys(v).length===2&&typeof v.kind==='string'&&Object.hasOwn(v,'value');
function record(c){
  if(!object(c)||typeof c.id!=='string'||!/^EA-[A-Z]{2,3}-[0-9]{6}$/.test(c.id))
    throw new DatasetError('invalid case ID');
  if(!SUPPORTED_SCHEMAS.includes(c.schema_version)||c.introduced_in!==c.schema_version)
    throw new DatasetError(c.id+': unsupported or inconsistent schema');
  if(typeof c.category!=='string'||!c.id.startsWith('EA-'+c.category+'-')||typeof c.operation!=='string'||!c.operation
    ||!Array.isArray(c.tags)||!c.tags.every(t=>typeof t==='string'))
    throw new DatasetError(c.id+': invalid category, operation or tags');
  const e=Array.isArray(c.expectations)&&c.expectations.length===1?c.expectations[0]:null;
  if(!object(e)||!['scope','profile','reference'].every(k=>typeof e[k]==='string')||e.assertion!=='equals'||!typed(e.value)||!typed(c.input))
    throw new DatasetError(c.id+': invalid typed contract');
  return c;
}
function matches(c,{category,operation,version,scope,profile,reference,tag,caseId}={}){
  const e=c.expectations[0];
  return [[c.category,category],[c.operation,operation],[c.introduced_in,version],
    [e.scope,scope],[e.profile,profile],[e.reference,reference],[c.id,caseId]].every(([v,w])=>w===undefined||v===w)
    &&(tag===undefined||c.tags.includes(tag));
}
function parseLine(line,path,n,seen){
  try{
    const c=record(JSON.parse(line));
    if(seen.has(c.id))throw new DatasetError('duplicate case ID: '+c.id);
    seen.add(c.id);
    return c;
  }catch(e){throw new DatasetError(path+':'+n+': '+e.message);}
}
export async function* iterJsonl(path,filters={}){
  const stream=createReadStream(path,{encoding:'utf8'});
  const reader=createInterface({input:stream,crlfDelay:Infinity});
  const seen=new Set();let n=0;
  try{
    for await(const line of reader){
      const c=parseLine(line,path,++n,seen);
      if(matches(c,filters))yield c;
    }
  }finally{reader.close();stream.destroy();}
}
export function readJsonl(path,filters={}){
  const lines=readFileSync(path,'utf8').split(/\r?\n/);
  if(lines.at(-1)==='')lines.pop();
  const seen=new Set();
  return lines.map((line,i)=>parseLine(line,path,i+1,seen)).filter(c=>matches(c,filters));
}
const byId=(a,b)=>a.id<b.id?-1:a.id>b.id?1:0;
export function selectCases(cases,filters={}){
  return Array.from(cases,record).filter(c=>matches(c,filters)).sort(byId);
}
export async function checkCase(c,evaluator){
  record(c);
  const expected=structuredClone(c.expectations[0].value),id=c.id,actual=await evaluator(c);
  assert.ok(isDeepStrictEqual(actual,expected),id+': expected '+JSON.stringify(expected)+', got '+JSON.stringify(actual));
  return actual;
}
async function digest(path){
  const hash=createHash('sha256');let bytes=0;
  for await(const part of createReadStream(path)){bytes+=part.length;hash.update(part);}
  return {bytes,sha256:hash.digest('hex')};
}
export class Dataset {
  constructor(path,version,count){this.path=path;this.version=version;this.count=count;Object.freeze(this);}
  static async open(directory){
    const root=resolve(directory),m=JSON.parse(await readFile(join(root,'manifest.json'),'utf8'));
    if(!object(m)||!SUPPORTED_SCHEMAS.includes(m.dataset_version)||!SUPPORTED_SCHEMAS.includes(m.schema_version))
      throw new DatasetError('unsupported dataset or manifest schema');
    if(!Number.isSafeInteger(m.verified_cases)||m.verified_cases<1||!Array.isArray(m.files))
      throw new DatasetError('invalid manifest');
    const entries=m.files.filter(f=>object(f)&&f.name==='edgeatlas.jsonl');
    if(entries.length!==1)throw new DatasetError('manifest must describe edgeatlas.jsonl exactly once');
    const actual=await digest(join(root,'edgeatlas.jsonl')),e=entries[0];
    if(actual.bytes!==e.bytes||actual.sha256!==e.sha256)throw new DatasetError('edgeatlas.jsonl integrity mismatch');
    return new Dataset(root,m.dataset_version,m.verified_cases);
  }
  async *iterCases(filters={}){
    let n=0;
    for await(const c of iterJsonl(join(this.path,'edgeatlas.jsonl'))){
      n++;
      if(Number(c.schema_version.split('.')[1])>Number(this.version.split('.')[1]))
        throw new DatasetError(c.id+': record exceeds dataset version');
      if(matches(c,filters))yield c;
    }
    if(n!==this.count)throw new DatasetError('record count mismatch: '+n+' != '+this.count);
  }
  async select(filters={}){
    const cases=[];
    for await(const c of this.iterCases(filters))cases.push(c);
    return cases.sort(byId);
  }
}
