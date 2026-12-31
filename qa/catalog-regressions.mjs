// From public-site after a production build, run node ../qa/catalog-regressions.mjs.
// Use a network-isolated environment. Only these two loopback servers are needed.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as delay } from "node:timers/promises";

const requests = [];
const api = createServer((req, res) => {
  const { pathname, searchParams } = new URL(req.url, "http://127.0.0.1");
  const slug = pathname.split("/").pop();
  requests.push({ slug, params: Object.fromEntries(searchParams) });
  function reply(status, body) {
    res.writeHead(status, { "Content-Type": "application/json" });
    res.end(JSON.stringify(body));
  }
  if (slug === "packages") {
    const prices = ["price_min", "price_max"].map(k => searchParams.get(k));
    if (prices.some(v => v && !/^\d+(\.\d+)?$/.test(v))) return reply(422, { detail: [] });
    return reply(200, []);
  }
  const attempt = requests.filter(r => r.slug === slug).length;
  if (slug === "recover" && attempt === 1) return reply(503, {});
  if (slug === "missing") return reply(404, {});
  return reply(200, {
    id: 1, slug, company_name: "Example", legal_suffix: "s.r.o.", price: "15.00",
    domain_name: "example.test", domain_status: "owned", seo_title: "Title-" + attempt,
    status: ["reserved", "sold"].includes(slug) ? slug : "published",
    style_tags: [], target_industries: [], included_assets: [], color_palette: [],
  });
});
api.listen(3101, "127.0.0.1");
await once(api, "listening");
const server = spawn(process.execPath, ["node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3199"], {
  env: { ...process.env, API_URL: "http://127.0.0.1:3101", NEXT_TELEMETRY_DISABLED: "1" },
  stdio: "ignore",
});
async function page(path, status = 200) {
  const start = requests.length;
  for (let i = 0; i < 100; i++) {
    assert.equal(server.exitCode, null);
    let response;
    try {
      response = await fetch("http://127.0.0.1:3199/nazvy-firiem" + path, { signal: AbortSignal.timeout(8000) });
    } catch (e) {
      if (e.cause?.code !== "ECONNREFUSED") throw e;
      await delay(100);
      continue;
    }
    const html = await response.text();
    assert.equal(response.status, status);
    assert.equal(requests.length - start, 1, "expected exactly one API read for " + path);
    return html;
  }
  assert.fail("Next did not start");
}
try {
  const decimal = await page("?price_min=12%2C50&price_max=20%2C90");
  assert.deepEqual(requests.at(-1).params, { limit: "60", price_min: "12.50", price_max: "20.90" });
  assert.match(decimal, /value="12,50"/);
  assert.doesNotMatch(decimal, /role="alert"|Ponuku sa teraz nepodarilo/);
  await page("?price_min=15.99&price_max=20");
  assert.deepEqual(requests.at(-1).params, { limit: "60", price_min: "15.99", price_max: "20" });
  const bad = await page("?price_min=abc");
  assert.match(bad, /role="alert"/);
  assert.match(bad, /<form\b/);
  assert.match(bad, /value="abc"/);
  assert.doesNotMatch(bad, /Ponuku sa teraz nepodarilo|nezodpovedaj\u00fa zadan/);
  const repeated = await page("?q=stare&q=nove&price_min=abc&price_min=%200%2C50%20&price_max=%20%20&style=test&domain_available=true");
  assert.deepEqual(requests.at(-1).params, { limit: "60", q: "nove", price_min: "0.50", style: "test", domain_available: "true" });
  assert.match(repeated, /<form\b/);
  assert.doesNotMatch(repeated, /role="alert"|Ponuku sa teraz nepodarilo/);
  console.log("4 price filter scenarios passed");
  const outage = await page("/recover");
  assert.match(outage, /Ponuku sa teraz nepodarilo/);
  assert.match(outage, /<meta name="robots" content="noindex"/);
  assert.doesNotMatch(outage, /<form\b|<title>Title-/);
  const recovered = await page("/recover");
  assert.match(recovered, /<title>Title-2/);
  assert.match(recovered, /<form\b/);
  assert.doesNotMatch(recovered, /Ponuku sa teraz nepodarilo/);
  await page("/missing", 404);
  for (const slug of ["sold", "reserved"]) {
    const unavailable = await page("/" + slug);
    assert.match(unavailable, /<title>Title-1/);
    assert.doesNotMatch(unavailable, /<form\b|Ponuku sa teraz nepodarilo/);
  }
  console.log("5 detail scenarios passed");
} finally {
  if (server.exitCode === null) {
    const stopped = once(server, "exit");
    server.kill();
    await stopped;
  }
  api.close();
}
