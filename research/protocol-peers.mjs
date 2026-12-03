import {DatabaseSync} from 'node:sqlite';
import {isIP} from 'node:net';
import {validateHeaderName} from 'node:http';

const statements={
  compare:'SELECT ?1 = ?2, ?1 IS ?2, ?1 < ?2',
  nocase:'SELECT ?1 = ?2 COLLATE NOCASE, ?1 < ?2 COLLATE NOCASE',
  logic:'SELECT ?1 AND ?2, ?1 OR ?2, NOT ?1',
  cast_integer:'SELECT CAST(CAST(?1 AS INTEGER) AS TEXT)',
  aggregate:'WITH t(v) AS (VALUES (?1), (?2), (?3)) SELECT count(*), count(v), sum(v), min(v), max(v) FROM t',
  left_join:'WITH a(v) AS (VALUES (?1)), b(v) AS (VALUES (?2)) SELECT a.v,b.v FROM a LEFT JOIN b ON a.v=b.v',
  in_list:'SELECT ?1 IN (?2,?3), ?1 NOT IN (?2,?3)'
};
const constraints={unique:'CREATE TABLE t(v UNIQUE)',not_null:'CREATE TABLE t(v NOT NULL)',check:'CREATE TABLE t(v CHECK(v >= 0))'};
const toBound=v=>typeof v==='number'?BigInt(v):v;
export function sqlitePeer(operation,values){
  const op=operation.split('.')[1], db=new DatabaseSync(':memory:');
  const run=(text,args=[])=>db.prepare(text).run(...args.map(toBound));
  const select=(text,args=[])=>{
    const statement=db.prepare(text);statement.setReturnArrays(true);statement.setReadBigInts(true);
    return statement.all(...args.map(toBound)).map(row=>row.map(v=>typeof v==='bigint'?Number(v):v));
  };
  try{
    db.exec('PRAGMA foreign_keys=ON');
    if(statements[op])return select(statements[op],values);
    if(op==="affinity"){
      db.exec("CREATE TABLE t(v NUMERIC, s TEXT, b BLOB)");
      run("INSERT INTO t VALUES (?1,?1,?1)",values);
      return select("SELECT typeof(v),CAST(v AS TEXT),typeof(s),CAST(s AS TEXT),typeof(b),CAST(b AS TEXT) FROM t");
    }
    if(constraints[op]){
      db.exec(constraints[op]);
      for(const v of values)run('INSERT INTO t VALUES (?)',[v]);
      return select('SELECT count(*) FROM t');
    }
    if(op==='foreign_key'){
      db.exec('CREATE TABLE p(id INTEGER PRIMARY KEY); CREATE TABLE c(v REFERENCES p(id))');
      run('INSERT INTO p VALUES (?)',[values[0]]);
      run('INSERT INTO c VALUES (?)',[values[1]]);
      return select('SELECT count(*) FROM c');
    }
    if(op==='transaction'){
      db.exec('CREATE TABLE t(v)');
      run('INSERT INTO t VALUES (?)',[values[0]]);
      db.exec('BEGIN');run('INSERT INTO t VALUES (?)',[values[1]]);
      db.exec(values[2]==='commit'?'COMMIT':'ROLLBACK');
      return select('SELECT count(*),sum(v) FROM t');
    }
    throw new Error('unsupported operation');
  }catch(e){
    if(e.errcode!==undefined&&(e.errcode&255)===19)return 'constraint';
    throw e;
  }finally{db.close();}
}
export function sqliteVersion(){
  const db=new DatabaseSync(':memory:');
  try{return db.prepare('SELECT sqlite_version() AS version').get().version;}finally{db.close();}
}

function token(x){
  if(!x.length)return false;
  try{validateHeaderName(x);return true;}catch{return false;}
}
const unreserved='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';
export function networkPeer(operation,x){
  const op=operation.split('.')[1];
  if(op==='method'||op==='field_name')return token(x);
  if(op==='status')return x.length===3&&[...x].every(c=>c>='0'&&c<='9')&&Number(x)>=100&&Number(x)<=599;
  if(op==='port')return x.length>0&&x.length<=5&&String(Number(x))===x&&Number.isInteger(Number(x))&&Number(x)>=0&&Number(x)<=65535;
  if(op==='ipv4')return isIP(x)===4;
  if(op==='ipv6'){
    if(isIP(x)!==6||!/^[:0-9a-f]+$/i.test(x))return 'invalid_ip';
    return new URL('http://['+x+']/').hostname.slice(1,-1);
  }
  if(op==='percent_encode')return Array.from(Buffer.from(x,'hex'),b=>unreserved.includes(String.fromCharCode(b))?String.fromCharCode(b):'%'+b.toString(16).toUpperCase().padStart(2,'0')).join('');
  if(op==='percent_decode'){
    const out=[];
    for(let i=0;i<x.length;i++){
      if(x[i]==='%'){
        const s=x.slice(i+1,i+3);
        if(s.length!==2||[...s].some(c=>!'0123456789abcdefABCDEF'.includes(c)))return 'invalid_percent';
        out.push(parseInt(s,16));i+=2;
      }else if(unreserved.includes(x[i]))out.push(x.charCodeAt(i));
      else return 'invalid_percent';
    }
    return Buffer.from(out).toString('hex');
  }
  if(op==='chunked_body'){
    const b=Buffer.from(x,'hex'), parts=[];
    let i=0,total=0;
    while(i<b.length){
      const end=b.indexOf('\r\n',i);
      if(end<0)return 'invalid_message';
      const sizeText=b.subarray(i,end).toString('latin1');
      if(!/^[a-f0-9]{1,8}$/i.test(sizeText))return 'invalid_message';
      const size=parseInt(sizeText,16);i=end+2;
      if(size===0)return i+2===b.length&&b[i]===13&&b[i+1]===10?Buffer.concat(parts).toString('hex'):'invalid_message';
      total+=size;
      if(total>4096||i+size+2>b.length||b[i+size]!==13||b[i+size+1]!==10)return 'invalid_message';
      parts.push(b.subarray(i,i+size));i+=size+2;
    }
    return 'invalid_message';
  }
  if(op==='media_type'){const p=x.split('/');return p.length===2&&p.every(token);}
  if(op==='cookie_pair'){
    const i=x.indexOf('=');
    return i>0&&token(x.slice(0,i))&&Array.from(x.slice(i+1)).every(c=>c.charCodeAt(0)>=33&&c.charCodeAt(0)<=126&&!['"',',',';','\\'].includes(c));
  }
  return undefined;
}
