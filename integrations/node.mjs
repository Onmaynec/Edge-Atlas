import {readFileSync} from 'node:fs';
import {isDeepStrictEqual} from 'node:util';
import assert from 'node:assert/strict';

export function readJsonl(path){
  return readFileSync(path,'utf8').split(/\r?\n/).filter(s=>s.trim()).map(s=>JSON.parse(s));
}
export function selectCases(cases,{category,operation,version,scope}={}){
  return cases.filter(c=>(category===undefined||c.category===category)&&
    (operation===undefined||c.operation===operation)&&
    (version===undefined||c.introduced_in===version)&&
    (scope===undefined||c.expectations[0].scope===scope)).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
}
export async function checkCase(c,evaluator){
  const actual=await evaluator(c), expected=c.expectations[0].value;
  assert.ok(isDeepStrictEqual(actual,expected),c.id+': expected '+JSON.stringify(expected)+', got '+JSON.stringify(actual));
  return actual;
}
