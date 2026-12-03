import fs from 'node:fs';
import process from 'node:process';

const cases = fs.readFileSync(process.argv[2], 'utf8').trimEnd().split('\n').map(line => JSON.parse(line));
const rows = [];
const decimalObservations = [];
for (const c of cases) {
  const x = c.input.value;
  let actual;
  if (c.operation.startsWith('unicode.')) {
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
  } else if (c.operation === 'name.display_nfc') {
    actual = x.normalize('NFC');
  } else if (c.operation === 'number.safe_integer') {
    actual = Number.isSafeInteger(Number(x));
  } else if (c.operation === 'json.valid') {
    try { JSON.parse(x); actual = true; } catch { actual = false; }
  } else if (c.operation === 'json.decode_string') {
    actual = JSON.parse(x);
  } else if (c.operation === 'number.decimal_add') {
    const numberResult = Number(x[0]) + Number(x[1]);
    decimalObservations.push({id:c.id,input:x,exact:c.expectations[0].value.value,binary64_rendered:String(numberResult)});
    continue;
  } else {
    continue;
  }
  const expected = c.expectations[0].value.value;
  rows.push({id:c.id,operation:c.operation,expected,actual,status:Object.is(actual,expected)?'match':'mismatch'});
}
process.stdout.write(JSON.stringify({
  node:process.version, unicode:process.versions.unicode, icu:process.versions.icu,
  results:rows, decimal_observations:decimalObservations
}));
