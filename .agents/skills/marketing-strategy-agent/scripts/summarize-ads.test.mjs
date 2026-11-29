import test from 'node:test';
import assert from 'node:assert/strict';
import { parseCsv, summarize } from './summarize-ads.mjs';
const header = 'date,account,platform,campaign,currency,conversion_event,attribution_window,vat_basis,spend,impressions,clicks,conversions,revenue';
const first = '2026-11-01,DEMO,Meta,A,KRW,purchase,7d_click,excluded,100,1000,10,1,400';
const second = '2026-11-02,DEMO,Meta,A,KRW,purchase,7d_click,excluded,900,3000,90,9,1600';
const csv = (...rows) => [header, ...rows].join('\n');
test('aggregates counts before calculating rates', () => {
  const totals = summarize(csv(first, second)).groups[0].totals;
  assert.equal(totals.spend, 1000);
  assert.equal(totals.ctr_pct, 2.5);
  assert.equal(totals.cpa, 100);
  assert.equal(totals.roas_multiple, 2);
  assert.equal(totals.observed_days, 2);
});
test('separates accounts, currencies and attribution definitions', () => {
  const result = summarize(csv(first, first.replace('DEMO', 'OTHER'), first.replace('KRW', 'USD'), first.replace('7d_click', '1d_click')));
  assert.equal(result.groups.length, 4);
  assert.ok(result.groups.every(group => group.totals.spend === 100));
});
test('missing revenue is not zero', () => {
  const result = summarize(csv(first, second.replace(',1600', ',')));
  assert.equal(result.groups[0].totals.revenue, null);
  assert.equal(result.groups[0].totals.roas_multiple, null);
  assert.equal(result.groups[0].totals.cpa, 100);
  assert.equal(result.warnings.length, 1);
});
test('zero denominators remain undefined', () => {
  const totals = summarize(csv(first.replace('100,1000,10,1,400', '0,0,0,0,0'))).groups[0].totals;
  assert.equal(totals.ctr_pct, null);
  assert.equal(totals.cpa, null);
  assert.equal(totals.roas_multiple, null);
});
test('rejects duplicate grain, malformed numbers and impossible dates', () => {
  assert.throws(() => summarize(csv(first, first)), /Duplicate grain/);
  assert.throws(() => summarize(csv(first.replace(',100,', ',-100,'))), /Invalid spend/);
  assert.throws(() => summarize(csv(first.replace('2026-11-01', '2026-02-30'))), /Invalid date/);
});
test('CSV preserves quoted commas, newlines, escaped quotes and BOM', () => {
  assert.deepEqual(parseCsv('\uFEFFa,b\r\n"x,y","a\n""b"""\r\n'), [['a', 'b'], ['x,y', 'a\n"b"']]);
  assert.throws(() => parseCsv('a\n"unclosed'), /Unclosed/);
});
