import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const dimensions = ['account', 'currency', 'conversion_event', 'attribution_window', 'vat_basis'];
const numbers = ['spend', 'impressions', 'clicks', 'conversions', 'revenue'];
const required = ['date', 'platform', 'campaign', ...dimensions, ...numbers];

export function parseCsv(text) {
  text = text.replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], field = '', quoted = false, closed = false;
  const pushField = () => { row.push(field); field = ''; closed = false; };
  const pushRow = () => { pushField(); if (row.some(x => x !== '')) rows.push(row); row = []; };
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (c === '"') { quoted = false; closed = true; }
      else field += c;
    } else if (c === ',') pushField();
    else if (c === '\n' || c === '\r') {
      if (c === '\r' && text[i + 1] === '\n') i++;
      pushRow();
    } else if (c === '"' && !field && !closed) quoted = true;
    else { if (closed || c === '"') throw new Error('Invalid CSV quoting'); field += c; }
  }
  if (quoted) throw new Error('Unclosed CSV quote');
  if (field || row.length || closed) pushRow();
  return rows;
}

const key = values => JSON.stringify(values);
function metrics(rows) {
  const sums = Object.fromEntries(numbers.map(name => [name,
    rows.some(row => row[name] === null) ? null : rows.reduce((sum, row) => sum + row[name], 0)]));
  if (Object.values(sums).some(v => v !== null && !Number.isFinite(v))) throw new Error('Numeric overflow');
  const ratio = (a, b, scale = 1) => sums[a] === null || sums[b] === null || sums[b] === 0
    ? null : sums[a] / sums[b] * scale;
  const dates = [...new Set(rows.map(row => row.date))].sort();
  return { row_count: rows.length, start_date: dates[0], end_date: dates.at(-1),
    observed_days: dates.length, ...sums, ctr_pct: ratio('clicks', 'impressions', 100),
    cpc: ratio('spend', 'clicks'), cpm: ratio('spend', 'impressions', 1000),
    cvr_pct: ratio('conversions', 'clicks', 100), cpa: ratio('spend', 'conversions'),
    roas_multiple: ratio('revenue', 'spend') };
}

export function summarize(text) {
  const [headers, ...raw] = parseCsv(text);
  if (!headers || new Set(headers).size !== headers.length) throw new Error('Missing or duplicate CSV headers');
  for (const name of required) if (!headers.includes(name)) throw new Error(`Missing header: ${name}`);
  if (!raw.length) throw new Error('No data rows');
  const seen = new Set(), warnings = [], groups = new Map();
  raw.forEach((values, index) => {
    const position = `record ${index + 2}`;
    if (values.length !== headers.length) throw new Error(`Column count mismatch at ${position}`);
    const row = Object.fromEntries(headers.map((name, i) => [name, values[i].trim()]));
    for (const name of required.filter(name => !numbers.includes(name))) {
      if (!row[name]) throw new Error(`Missing ${name} at ${position}`);
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(row.date) || !Number.isFinite(Date.parse(row.date)) ||
        new Date(row.date).toISOString().slice(0, 10) !== row.date) throw new Error(`Invalid date at ${position}`);
    if (!/^[A-Z]{3}$/.test(row.currency)) throw new Error(`Invalid currency at ${position}`);
    if (!['included', 'excluded', 'unknown'].includes(row.vat_basis)) throw new Error(`Invalid vat_basis at ${position}`);
    const identity = key(['date', ...dimensions, 'platform', 'campaign'].map(name => row[name]));
    if (seen.has(identity)) throw new Error(`Duplicate grain at ${position}; aggregate detail rows first`);
    seen.add(identity);
    for (const name of numbers) {
      if (row[name] === '') { row[name] = null; warnings.push(`${position}: missing ${name}`); continue; }
      if (!/^(?:\d+(?:\.\d+)?|\.\d+)$/.test(row[name])) throw new Error(`Invalid ${name} at ${position}`);
      row[name] = Number(row[name]);
      if (!Number.isFinite(row[name])) throw new Error(`Invalid ${name} at ${position}`);
      if (['impressions', 'clicks'].includes(name) && !Number.isSafeInteger(row[name])) throw new Error(`Invalid integer ${name} at ${position}`);
    }
    if (row.attribution_window === 'unknown' || row.vat_basis === 'unknown') warnings.push(`${position}: unknown comparison basis`);
    const groupKey = key(dimensions.map(name => row[name]));
    if (!groups.has(groupKey)) groups.set(groupKey, []);
    groups.get(groupKey).push(row);
  });
  return { schema_version: 1, warnings,
    caveats: ['Platform-attributed conversions and revenue may overlap across platforms.',
      'Observed date coverage does not prove a complete reporting period.'],
    groups: [...groups.values()].map(rows => {
      const campaigns = new Map();
      for (const row of rows) {
        const id = key([row.platform, row.campaign]);
        if (!campaigns.has(id)) campaigns.set(id, []);
        campaigns.get(id).push(row);
      }
      return { ...Object.fromEntries(dimensions.map(name => [name, rows[0][name]])),
        totals: metrics(rows), campaigns: [...campaigns.values()].map(items => ({
          platform: items[0].platform, campaign: items[0].campaign, ...metrics(items) })) };
    }) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const [input, output] = process.argv.slice(2);
    if (!input) throw new Error('Usage: node summarize-ads.mjs input.csv [output.json]');
    if (output && resolve(input) === resolve(output)) throw new Error('Output must differ from input');
    const result = JSON.stringify(summarize(readFileSync(input, 'utf8')), null, 2) + '\n';
    if (output) { mkdirSync(dirname(resolve(output)), { recursive: true }); writeFileSync(output, result, { flag: 'wx' }); }
    else process.stdout.write(result);
  } catch (error) { process.stderr.write(`${error.message}\n`); process.exitCode = 1; }
}
