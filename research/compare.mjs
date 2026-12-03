import fs from 'node:fs';
import process from 'node:process';
import {coveragePeer} from './coverage-peers.mjs';
import {sqlitePeer,sqliteVersion,networkPeer} from './protocol-peers.mjs';

const cases = fs.readFileSync(process.argv[2], 'utf8').trimEnd().split('\n').map(line => JSON.parse(line));
const rows = [];
const decimalObservations = [];
const uriObservations = [];
const jsonObservations = [];
function utf32(codec,direction,x) {
  const little=codec.endsWith('le');
  if(direction==='encode'){
    if(!x.isWellFormed())return 'invalid_encoding';
    const points=Array.from(x,c=>c.codePointAt(0)), bytes=Buffer.alloc(points.length*4);
    points.forEach((cp,i)=>little?bytes.writeUInt32LE(cp,i*4):bytes.writeUInt32BE(cp,i*4));
    return bytes.toString('hex');
  }
  const bytes=Buffer.from(x,'hex');
  if(bytes.length%4)return 'invalid_encoding';
  let out='';
  for(let i=0;i<bytes.length;i+=4){
    const cp=little?bytes.readUInt32LE(i):bytes.readUInt32BE(i);
    if(cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff))return 'invalid_encoding';
    out+=String.fromCodePoint(cp);
  }
  return out;
}
function media(op,x){
  const b=Buffer.from(x,'hex'), bad='invalid_header';
  const u16=i=>b.readUInt16LE(i), u32=i=>b.readUInt32LE(i), be=i=>b.readUInt32BE(i);
  if(op==='media.png_ihdr'){
    if(b.length!==33||b.subarray(0,16).toString('hex')!=='89504e470d0a1a0a0000000d49484452')return bad;
    let crc=0xffffffff;
    for(const byte of b.subarray(12,29)){
      crc^=byte;
      for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    }
    if(((~crc)>>>0)!==be(29))return bad;
    const width=be(16),height=be(20),bit_depth=b[24],color_type=b[25],interlace=b[28];
    const valid={0:[1,2,4,8,16],2:[8,16],3:[1,2,4,8],4:[8,16],6:[8,16]};
    if(!width||!height||width>2147483647||height>2147483647||!valid[color_type]?.includes(bit_depth)||b[26]||b[27]||interlace>1)return bad;
    return {width,height,bit_depth,color_type,interlace};
  }
  if(op==='media.gif_screen'){
    if(b.length!==13||!['GIF87a','GIF89a'].includes(b.subarray(0,6).toString('latin1')))return bad;
    const width=u16(6),height=u16(8),version=b.subarray(3,6).toString('ascii'),global_entries=(b[10]&128)?(1<<((b[10]&7)+1)):0,background=b[11],aspect=b[12];
    if(!width||!height||(global_entries&&background>=global_entries))return bad;
    return {width,height,version,global_entries,background,aspect};
  }
  if(b.length<44||b.subarray(0,4).toString('hex')!=='52494646'||b.subarray(8,20).toString('hex')!=='57415645666d742010000000'||b.subarray(36,40).toString('hex')!=='64617461')return bad;
  const channels=u16(22),sample_rate=u32(24),bits_per_sample=u16(34),align=u16(32),data_bytes=u32(40);
  if(u16(20)!==1||![1,2].includes(channels)||![8,16].includes(bits_per_sample)||sample_rate<1||sample_rate>192000||align!==channels*bits_per_sample/8||u32(28)!==align*sample_rate||data_bytes%align)return bad;
  if(u32(4)!==b.length-8||b.length!==44+data_bytes+(data_bytes%2)||(data_bytes%2&&b.at(-1)!==0))return bad;
  return {channels,sample_rate,bits_per_sample,frames:data_bytes/align,data_bytes};
}
function ordered(value){
  return value&&typeof value==='object'&&!Array.isArray(value)?Object.fromEntries(Object.keys(value).sort().map(k=>[k,value[k]])):value;
}
for (const c of cases) {
  const x = c.input.value;
  let actual;
  if (c.operation.startsWith('sql.')) {
    actual=sqlitePeer(c.operation,x);
  } else if (c.operation.startsWith('net.')) {
    if(c.operation==='net.http_uri'){
      let accepted;try{const u=new URL(x);accepted=['http:','https:'].includes(u.protocol);}catch{accepted=false;}
      uriObservations.push({id:c.id,input:x,profile:c.expectations[0].value.value,whatwg:accepted});
      continue;
    }
    actual=networkPeer(c.operation,x);
    if(actual===undefined)continue;
  } else if (c.operation.startsWith('unicode.')) {
    actual = x.normalize(c.operation.split('.')[1].toUpperCase());
  } else if (c.operation.startsWith('encoding.')) {
    const [codec, direction] = c.operation.split('.')[1].split('_');
    if (codec === 'base64') {
      if (direction === 'encode') {
        actual = Buffer.from(x, 'hex').toString('base64');
      } else {
        const decoded = Buffer.from(x, 'base64');
        actual = decoded.toString('base64') === x ? decoded.toString('hex') : 'invalid_encoding';
      }
    } else if (codec.startsWith('utf32')) {
      actual=utf32(codec,direction,x);
    } else {
      const codecs = {utf8:'utf-8', utf16le:'utf-16le', utf16be:'utf-16be'};
      if (direction === 'decode') {
        try {
          actual = new TextDecoder(codecs[codec], {fatal:true, ignoreBOM:true}).decode(Buffer.from(x,'hex'));
        } catch { actual = 'invalid_encoding'; }
      } else if (!x.isWellFormed()) {
        actual = 'invalid_encoding';
      } else {
        const bytes = Buffer.from(x, codec === 'utf8' ? 'utf8' : 'utf16le');
        actual = (codec === 'utf16be' ? bytes.swap16() : bytes).toString('hex');
      }
    }
  } else if (c.operation.startsWith('media.')) {
    actual=media(c.operation,x);
  } else if (c.operation === 'name.display_nfc') {
    actual = x.normalize('NFC');
  } else if (c.operation === 'number.safe_integer') {
    actual = Number.isSafeInteger(Number(x));
  } else if (c.operation === 'json.valid') {
    try { JSON.parse(x); actual = true; } catch { actual = false; }
  } else if (c.operation === 'json.unique_keys') {
    let accepted;
    try { JSON.parse(x); accepted=true; } catch { accepted=false; }
    jsonObservations.push({id:c.id,profile:c.expectations[0].value.value,node_json_parse:accepted});
    continue;
  } else if (c.operation === 'json.decode_string') {
    actual = JSON.parse(x);
  } else if (c.operation === 'number.decimal_add') {
    const numberResult = Number(x[0]) + Number(x[1]);
    decimalObservations.push({id:c.id,input:x,exact:c.expectations[0].value.value,binary64_rendered:String(numberResult)});
    continue;
  } else {
    actual=coveragePeer(c.operation,x);
    if(actual===undefined)continue;
  }
  const expected = c.expectations[0].value.value;
  rows.push({id:c.id,operation:c.operation,expected,actual,status:JSON.stringify(ordered(actual))===JSON.stringify(ordered(expected))?'match':'mismatch'});
}
process.stdout.write(JSON.stringify({
  node:process.version, unicode:process.versions.unicode, icu:process.versions.icu,
  results:rows, decimal_observations:decimalObservations, sqlite:sqliteVersion(), uri_observations:uriObservations,json_observations:jsonObservations
}));
