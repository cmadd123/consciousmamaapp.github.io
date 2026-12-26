// Internal-link tiers (2026-12-26), shared by the answer / comparison / creator generators.
//
// Links only go UP a tier or ACROSS within a topic cluster:
//   Tier 1 (money):  the app (App Store CTA on every page), /meal-ideas/, /apply/ for creators
//   Tier 2 (pillar): one page per cluster, picked from Search Console impressions
//   Tier 3:          every other answer / comparison / guide in the cluster
//
// Each page gets a "More on <topic>" block: the cluster pillar first, then the next few
// siblings in the cluster (wrapping), so every page receives links from its neighbours
// and no page is left with only the catalog linking to it.

const fs = require('fs');
const path = require('path');

const repoRoot = path.resolve(__dirname, '..', '..');
const read = (f) => JSON.parse(fs.readFileSync(path.join(repoRoot, 'data', f), 'utf8'));

// category -> cluster. Categories not listed here fall into "routines".
const CLUSTER_OF = {
  'Toddler nutrition': 'nutrition', 'Toddler portions': 'picky',
  'Starting solids': 'solids', 'Feeding safety': 'solids', 'Feeding gear': 'solids',
  'Picky eating': 'picky',
  'Meal planning': 'planning', 'Family dinners': 'planning', 'Family meals': 'planning',
  'Food safety': 'planning', 'Meal planning apps': 'planning',
};

// Pillars = the page in each cluster with the most non-brand Search Console impressions.
// scripts/seo/pick-pillars.js re-picks them from fresh data into data/link-pillars.json, which
// overrides the defaults below. Clusters marked pin: true keep their pillar regardless ("planning"
// is pinned to the page closest to the product, not the one with the most impressions).
const CLUSTERS = {
  nutrition: { label: 'toddler nutrition', pillar: '/answers/how-much-milk-should-a-toddler-drink/' },
  solids: { label: 'starting solids', pillar: '/compare/baby-led-weaning-vs-purees/' },
  picky: { label: 'picky eating', pillar: '/answers/toddler-wont-eat-dinner/' },
  planning: { label: 'family meal planning', pillar: '/answers/how-to-meal-plan-with-a-toddler/', pin: true, up: { url: '/meal-ideas/', title: 'Free meal-idea generator' } },
  routines: { label: 'baby and toddler routines', pillar: null, up: { url: '/meal-ideas/', title: 'Free meal-idea generator' } },
  creators: { label: 'creator income', pillar: '/for-creators/affiliate-marketing-food-creators/', up: { url: '/apply/', title: 'Apply to the MomRise creator program' } },
};

// Apply data/link-pillars.json (if present) over the defaults.
try {
  const picked = read('link-pillars.json').pillars || {};
  for (const [k, url] of Object.entries(picked)) if (CLUSTERS[k] && !CLUSTERS[k].pin && url) CLUSTERS[k].pillar = url;
} catch { /* no picks yet: keep the defaults */ }

let PAGES = null; // [{ url, title, cluster }]
function pages() {
  if (PAGES) return PAGES;
  const answers = read('answers.json').map((a) => ({ url: `/answers/${a.slug}/`, title: a.question, cluster: CLUSTER_OF[a.category] || 'routines' }));
  const compares = read('comparisons.json').map((c) => ({ url: `/compare/${c.slug}/`, title: c.headline || c.question, cluster: CLUSTER_OF[c.category] || 'routines' }));
  const creators = read('creator-guides.json').map((g) => ({ url: `/for-creators/${g.slug}/`, title: g.headline, cluster: 'creators' }));
  PAGES = [...answers, ...compares, ...creators];
  return PAGES;
}

// Links for one page: pillar (if not self), the cluster's tier-1 link (pillars only), then
// up to `n` siblings after this page in cluster order. Skips anything already in `exclude`.
function tierLinks(url, { n = 3, exclude = [] } = {}) {
  const all = pages();
  const me = all.find((p) => p.url === url);
  if (!me) return { label: null, links: [] };
  const c = CLUSTERS[me.cluster];
  const skip = new Set([url, ...exclude]);
  const out = [];
  const push = (l) => { if (l && !skip.has(l.url)) { out.push(l); skip.add(l.url); } };
  const pillar = c.pillar && all.find((p) => p.url === c.pillar);
  if (pillar) push({ url: pillar.url, title: pillar.title, pillar: true });
  if (c.up && (url === c.pillar || !c.pillar)) push(c.up);
  const peers = all.filter((p) => p.cluster === me.cluster);
  const i = peers.findIndex((p) => p.url === url);
  for (let k = 1; k < peers.length && out.length < n + (pillar ? 1 : 0) + (c.up ? 1 : 0); k++) {
    const p = peers[(i + k) % peers.length];
    push({ url: p.url, title: p.title });
  }
  return { label: c.label, links: out };
}

function tierHtml(url, escapeHtml, opts) {
  const { label, links } = tierLinks(url, opts);
  if (!links.length) return '';
  const lis = links.map((l) => `\n        <li><a href="${escapeHtml(l.url)}">${l.pillar ? '<strong>Start here:</strong> ' : ''}${escapeHtml(l.title)}</a></li>`).join('');
  return `<section class="related" aria-label="More on ${escapeHtml(label)}">
      <h2>More on ${escapeHtml(label)}</h2>
      <ul>${lis}
      </ul>
    </section>`;
}

module.exports = { tierLinks, tierHtml, CLUSTERS, pages };
