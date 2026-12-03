import test from 'node:test';
import assert from 'node:assert/strict';
import {Dataset,DatasetError,VERSION,checkCase,selectCases,iterJsonl} from 'edgeatlas-sdk';
import {createHash} from 'node:crypto';
import {mkdtempSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
const [directory,output]=process.argv.slice(2);
const digest=data=>createHash('sha256').update(data).digest('hex');
test('installed package matches released corpus',async()=>{
  const dataset=await Dataset.open(directory);
  assert.equal(VERSION,'0.7.0');assert.equal(dataset.version,'0.7.0');assert.equal(dataset.count,30068);
  let count=0;for await(const c of dataset.iterCases())count++;
  assert.equal(count,30068);
  assert.equal((await dataset.select({version:'0.7.0'})).length,8633);
  const rows=await dataset.select({operation:'encoding.base64_decode',version:'0.6.0',tag:'base64-pair'});
  assert.ok(rows.length>0);
  const profile=rows[0].expectations[0].profile;
  assert.deepEqual(rows,await dataset.select({operation:'encoding.base64_decode',version:'0.6.0',tag:'base64-pair',profile}));
  for(const c of rows)await checkCase(c,async({input})=>{
    const text=input.value,raw=Buffer.from(text,'base64');
    return raw.toString('base64')===text?{kind:'bytes_hex',value:raw.toString('hex')}:{kind:'error',value:'invalid_encoding'};
  });
  assert.deepEqual(selectCases([...rows].reverse(),{profile}),rows);
  await assert.rejects(checkCase(rows[0],()=>({kind:'wrong',value:null})),new RegExp(rows[0].id));
  writeFileSync(output,JSON.stringify({count:rows.length,ids:digest(rows.map(c=>c.id).join('\n'))}));
});
test('integrity and compatibility failures',async()=>{
  const dataset=await Dataset.open(directory);
  const raw=(await dataset.select({version:'0.1.0'}))[0];
  const temp=mkdtempSync(join(tmpdir(),'atlas-sdk-')), corpus=join(temp,'edgeatlas.jsonl');
  try{
    function write(records,count=1,version='0.1.0'){
      const data=Buffer.from(records.map(c=>JSON.stringify(c)+'\n').join(''));
      writeFileSync(corpus,data);
      writeFileSync(join(temp,'manifest.json'),JSON.stringify({dataset_version:version,schema_version:version,verified_cases:count,
        files:[{name:'edgeatlas.jsonl',bytes:data.length,sha256:digest(data)}]}));
    }
    write([raw]);assert.deepEqual(await(await Dataset.open(temp)).select(),[raw]);
    writeFileSync(corpus,Buffer.concat([readFileSync(corpus),Buffer.from(' ')]));
    await assert.rejects(Dataset.open(temp),/integrity/);
    write([raw],2);await assert.rejects((await Dataset.open(temp)).select(),/count/);
    write([raw,raw],2);await assert.rejects((await Dataset.open(temp)).select(),/duplicate case ID/);
    write([raw],1,'0.8.0');await assert.rejects(Dataset.open(temp),DatasetError);
    write([{...raw,schema_version:'0.8.0'}]);
    await assert.rejects(async()=>{for await(const c of iterJsonl(corpus)){}},/unsupported/);
  }finally{rmSync(temp,{recursive:true,force:true});}
});
