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
