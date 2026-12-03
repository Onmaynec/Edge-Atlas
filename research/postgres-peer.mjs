import {readFileSync} from 'node:fs';
import {PGlite} from '@electric-sql/pglite';
import {sqlitePeer} from './protocol-peers.mjs';

const db=new PGlite();
const cases=readFileSync(process.argv[2],'utf8').trimEnd().split('\n').map(JSON.parse);
const results=[];
const queries={
  'sql.compare': 'SELECT ($1::bigint=$2::bigint)::int AS a, ($1::bigint IS NOT DISTINCT FROM $2::bigint)::int AS b, ($1::bigint<$2::bigint)::int AS c',
  'sql.aggregate': 'WITH t(v) AS (VALUES ($1::int),($2::int),($3::int)) SELECT count(*)::int AS a,count(v)::int AS b,sum(v)::int AS c,min(v) AS d,max(v) AS e FROM t',
  'sql.left_join': 'WITH a(v) AS (VALUES ($1::int)),b(v) AS (VALUES ($2::int)) SELECT a.v AS a,b.v AS b FROM a LEFT JOIN b ON a.v=b.v',
  'sql.in_list': 'SELECT ($1::int IN ($2::int,$3::int))::int AS a, ($1::int NOT IN ($2::int,$3::int))::int AS b'
};
try{
  const version=(await db.query('SELECT version() AS version')).rows[0].version;
  for(const c of cases){
    if(!queries[c.operation]||!c.input.value.every(v=>v===null||Number.isSafeInteger(v)))continue;
    const r=await db.query(queries[c.operation],c.input.value.map(v=>v===null?v:String(v)));
    const actual=r.rows.map(row=>r.fields.map(f=>row[f.name]));
    const expected=c.expectations[0].value.value;
    results.push({id:c.id,operation:c.operation,expected,actual,status:JSON.stringify(actual)===JSON.stringify(expected)?'match':'mismatch'});
  }
  const dialectObservations=[];
  for(const value of ['1.9','-1.9','1e3','42tail','9223372036854775808','0001','',null]){
    let pg;
    try{pg=(await db.query('SELECT CAST(CAST($1 AS bigint) AS text) AS value',[value])).rows[0].value;}catch(e){pg={sqlstate:e.code||'unknown'};}
    dialectObservations.push({input:value,sqlite:sqlitePeer('sql.cast_integer',[value])[0][0],postgresql:pg});
  }
  process.stdout.write(JSON.stringify({version,implementation:'PGlite 0.6.1 (embedded PostgreSQL WASM)',results,cast_observations:dialectObservations}));
}finally{await db.close();}
