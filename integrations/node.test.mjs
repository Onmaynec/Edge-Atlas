import test from 'node:test';
import assert from 'node:assert/strict';
import {selectCases,checkCase,readJsonl} from './node.mjs';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const c={id:'EA-DB-000001',category:'DB',introduced_in:'0.4.0',operation:'sql.compare',expectations:[{scope:'policy',value:{kind:'sql_rows',value:[[null,1,null]]}}]};
test('read and filter JSONL',()=>{
  const dir=mkdtempSync(join(tmpdir(),'atlas-'));
  try{
    const path=join(dir,'a.jsonl');writeFileSync(path,JSON.stringify(c)+'\n');
    assert.deepEqual(selectCases(readJsonl(path),{category:'DB',version:'0.4.0'}),[c]);
    assert.deepEqual(selectCases([c],{scope:'normative'}),[]);
  }finally{rmSync(dir,{recursive:true});}
});
test('typed outcomes and failures',async()=>{
  await checkCase(c,async()=>({kind:'sql_rows',value:[[null,1,null]]}));
  await assert.rejects(checkCase(c,()=>({kind:'sql_rows',value:[[0,1,null]]})),/EA-DB-000001/);
});
