#!/usr/bin/env node
// Re-pick each topic cluster's pillar page from Search Console data and write data/link-pillars.json,
// which scripts/lib/link-tiers.js reads on the next page build. Also prints the content-gap report.
//
//   GSC_SERVICE_ACCOUNT_B64=... node scripts/seo/pick-pillars.js      pull fresh data (16 months)
//   node scripts/seo/pick-pillars.js --from gsc.json                    use a saved pull
//   add --dry-run to print without writing
//
// The service account must be a user on the momrise.app Search Console property. Its key is the
// same GSC_SERVICE_ACCOUNT_B64 that RoofWorks keeps in roof-catalyst/.env.local. Never commit it.
//
// Rules: a pillar is the page with the most NON-BRAND impressions in its cluster. A challenger must
// beat the current pillar by 25% and have at least 20 impressions, so pillars don't flip on noise.
// Pinned clusters (see link-tiers.js) are reported but never changed.

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { CLUSTERS, pages } = require('../lib/link-tiers');

const SITE = 'https://momrise.app/';
const BRAND = /mom\s*-?rise|momorise|momerise|mamma rise|rise mom/i;
const MIN_IMPRESSIONS = 20;
const MARGIN = 1.25;
const out = path.join(__dirname, '..', '..', 'data', 'link-pillars.json');
const args = process.argv.slice(2);
const dry = args.includes('--dry-run');
const fromIdx = args.indexOf('--from');

async function pull() {
  const b64 = (process.env.GSC_SERVICE_ACCOUNT_B64 || '').replace(/^"|"$/g, '').trim();
  if (!b64) throw new Error('Set GSC_SERVICE_ACCOUNT_B64 or pass --from <file>.');
  const sa = JSON.parse(Buffer.from(b64, 'base64').toString());
  const u = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
  // Backdated 15 min: Google rejects tokens "issued in the future" when the local clock runs fast.
  const iat = Math.floor(Date.now() / 1000) - 900;
  const head = u({ alg: 'RS256', typ: 'JWT' });
  const body = u({ iss: sa.client_email, scope: 'https://www.googleapis.com/auth/webmasters.readonly', aud: 'https://oauth2.googleapis.com/token', iat, exp: iat + 3600 });
  const sig = crypto.createSign('RSA-SHA256').update(`${head}.${body}`).sign(sa.private_key, 'base64url');
  const tr = await (await fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: `grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer&assertion=${head}.${body}.${sig}` })).json();
  if (!tr.access_token) throw new Error(`token error: ${tr.error} ${tr.error_description || ''}`);
  const end = new Date(); const start = new Date(end); start.setMonth(start.getMonth() - 16);
  const d = (x) => x.toISOString().slice(0, 10);
  const rows = [];
  for (let startRow = 0; ; startRow += 25000) {
    const r = await (await fetch(`https://searchconsole.googleapis.com/webmasters/v3/sites/${encodeURIComponent(SITE)}/searchAnalytics/query`, { method: 'POST', headers: { authorization: `Bearer ${tr.access_token}`, 'content-type': 'application/json' }, body: JSON.stringify({ startDate: d(start), endDate: d(end), dimensions: ['page', 'query'], rowLimit: 25000, startRow }) })).json();
    if (r.error) throw new Error(r.error.message);
    if (!r.rows) break;
    rows.push(...r.rows);
    if (r.rows.length < 25000) break;
  }
  return rows;
}

(async () => {
  const rows = fromIdx >= 0 ? JSON.parse(fs.readFileSync(args[fromIdx + 1], 'utf8')) : await pull();
  const norm = (url) => { const p = new URL(url).pathname; return p.endsWith('/') ? p : p + '/'; };
  const byPage = new Map();
  for (const r of rows) {
    if (BRAND.test(r.keys[1])) continue;
    const p = norm(r.keys[0]);
    const e = byPage.get(p) || { imp: 0, clicks: 0, wpos: 0, queries: [] };
    e.imp += r.impressions; e.clicks += r.clicks; e.wpos += r.position * r.impressions; e.queries.push(r);
    byPage.set(p, e);
  }
  const all = pages();
  const picks = {}; const report = [];
  for (const [key, c] of Object.entries(CLUSTERS)) {
    const members = all.filter((p) => p.cluster === key).map((p) => ({ ...p, imp: byPage.get(p.url)?.imp || 0 })).sort((a, b) => b.imp - a.imp);
    if (!members.length) continue;
    const cur = members.find((m) => m.url === c.pillar);
    const top = members[0];
    let pick = c.pillar;
    let why = 'kept';
    if (c.pin) why = 'pinned';
    else if (top.imp >= MIN_IMPRESSIONS && (!cur || top.imp >= MARGIN * cur.imp)) { pick = top.url; why = pick === c.pillar ? 'kept' : `switched from ${c.pillar || 'none'}`; }
    if (!c.pin) picks[key] = pick;
    report.push(`${key.padEnd(10)} ${String(pick || 'none').padEnd(56)} ${why}  (current ${cur ? cur.imp : 0} imp, top ${top.url} ${top.imp} imp)`);
  }
  console.log('Pillars\n' + report.map((l) => '  ' + l).join('\n'));

  // Content gaps: non-brand searches already showing this site, worth answering more directly.
  const gaps = [...byPage.entries()].flatMap(([p, e]) => e.queries.map((r) => ({ p, q: r.keys[1], imp: r.impressions, pos: r.position })))
    .filter((g) => g.imp >= 3).sort((a, b) => b.imp - a.imp);
  const near = gaps.filter((g) => g.pos <= 20).slice(0, 15);
  const far = gaps.filter((g) => g.pos > 20).slice(0, 25);
  const fmt = (g) => `  ${String(g.imp).padStart(4)} imp  pos ${g.pos.toFixed(1).padStart(5)}  ${g.q}  ->  ${g.p}`;
  console.log('\nClose to page one (position 20 or better): sharpen the title, or add an FAQ in the exact wording\n' + near.map(fmt).join('\n'));
  console.log('\nShowing but deep (past position 20): add a section or FAQ that answers the exact question\n' + far.map(fmt).join('\n'));

  if (dry) return console.log('\n--dry-run: not writing', path.relative(process.cwd(), out));
  fs.writeFileSync(out, JSON.stringify({ generated: new Date().toISOString().slice(0, 10), source: SITE, pillars: picks }, null, 2) + '\n');
  console.log('\nWrote', path.relative(process.cwd(), out), '- regenerate pages (or push; CI does it) to apply.');
})().catch((e) => { console.error(e.message); process.exit(1); });
