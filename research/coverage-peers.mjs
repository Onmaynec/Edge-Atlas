// Independent exact arithmetic and shape checks for existing EdgeAtlas profiles.
// These are contract comparisons, not claims about country-specific deliverability or OS behavior.
const full=(re,x)=>{const m=re.exec(x);return m&&m[0]===x?m:null;};
function dateValid(value){
  const m=full(/^([0-9]{4})-([0-9]{2})-([0-9]{2})$/,value);
  if(!m)return false;
  const [y,mo,d]=m.slice(1).map(Number);
  if(y===0||mo<1||mo>12||d<1)return false;
  // setUTCFullYear avoids Date.UTC's historical 1900 offset for years 00–99.
  const instant=new Date(0);
  instant.setUTCFullYear(y,mo-1,d);
  return instant.getUTCFullYear()===y&&instant.getUTCMonth()===mo-1&&instant.getUTCDate()===d;
}
function timestampValid(value){
  const m=full(/^([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})$/,value);
  if(!m||!dateValid(m[1])||Number(m[2])>23||Number(m[3])>59||Number(m[4])>59)return false;
  return m[5]==='Z'||Number(m[5].slice(1,3))<=23&&Number(m[5].slice(4))<=59;
}
function parts(value,separator){
  // Literal ASCII characters only; no Number conversion or locale-dependent parsing.
  const negative=value.startsWith('-');
  const body=['+','-'].includes(value[0])?value.slice(1):value;
  const fields=body.split(separator);
  const digits=s=>s.length>0&&[...s].every(c=>c>='0'&&c<='9');
  if(fields.length>2||!fields.every(digits))return null;
  return {negative,whole:fields[0],fraction:fields[1]??''};
}
function normalizedDecimal(value,separator){
  const p=parts(value,separator);
  if(!p)return 'invalid_format';
  const whole=BigInt(p.whole).toString(),fraction=p.fraction.replace(/0+$/,'');
  const magnitude=whole+(fraction?'.'+fraction:'');
  return p.negative&&magnitude!=='0'?'-'+magnitude:magnitude;
}
function bounded(value,limit){
  const p=parts(value,'.');
  if(!p)return false;
  const whole=BigInt(p.whole);
  return whole<BigInt(limit)||whole===BigInt(limit)&&[...p.fraction].every(c=>c==='0');
}
function shape(value,mask){
  return value.length===mask.length&&Array.from(mask,(m,i)=>m==='D'?value[i]>='0'&&value[i]<='9':m==='L'?value[i]>='A'&&value[i]<='Z':value[i]===m).every(Boolean);
}
export function coveragePeer(op,x){
  switch(op){
    case 'date.gregorian':return dateValid(x);
    case 'date.rfc3339_subset':return timestampValid(x);
    case 'number.int64_fits':{const n=BigInt(x);return BigInt.asIntN(64,n)===n;}
    case 'number.uint64_fits':{const n=BigInt(x);return BigInt.asUintN(64,n)===n;}
    case 'name.display_allowed':return /[^\p{White_Space}]/u.test(x)&&!/[\p{Cc}\p{Cs}\p{Zl}\p{Zp}]/u.test(x);
    case 'geo.coordinates':return bounded(x[0],90)&&bounded(x[1],180);
    case 'geo.postal_us':return shape(x,'DDDDD')||shape(x,'DDDDD-DDDD');
    case 'geo.postal_ca':return shape(x,'LDL DLD');
    case 'geo.postal_jp':return shape(x,'DDD-DDDD');
    case 'locale.decimal_dot':return normalizedDecimal(x,'.');
    case 'locale.decimal_comma':return normalizedDecimal(x,',');
    case 'locale.minor_units_0':return BigInt(x).toString();
    case 'locale.minor_units_2':
    case 'locale.minor_units_3':{
      const scale=Number(op.at(-1)),n=BigInt(x),den=10n**BigInt(scale);
      const abs=n<0n?-n:n;
      return (n<0n?'-':'')+(abs/den).toString()+'.'+(abs%den).toString().padStart(scale,'0');
    }
    default:return undefined;
  }
}
