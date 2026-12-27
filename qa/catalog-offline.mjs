// Run with Node 20+ inside the built public-site image (--network none).
// This deliberately starts its own local server with an unavailable API.
import { spawn } from "node:child_process";
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";
import { once } from "node:events";

const server = spawn(process.execPath, ["node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3199"], {
  env: { ...process.env, API_URL: "http://127.0.0.1:3101", NEXT_TELEMETRY_DISABLED: "1" },
  stdio: "ignore",
});
try {
  for (const route of ["/", "/nazvy-firiem", "/kategoria/premium-skratky", "/nazvy-firiem/test"]) {
    let response;
    for (let i = 0; i < 300; i++) {
      assert.equal(server.exitCode, null);
      try {
        response = await fetch("http://127.0.0.1:3199" + route, { redirect: "manual", signal: AbortSignal.timeout(8000) });
        break;
      } catch (e) {
        if (e.cause?.code !== "ECONNREFUSED") throw e;
        await sleep(100);
      }
    }
    assert.equal(response?.status, 200);
    const html = await response.text();
    assert.match(html, /Ponuku sa teraz nepodarilo načítať/);
    assert.match(html, /<meta name="robots" content="noindex"/);
    assert.doesNotMatch(html, /<form\b|<input\b/);
    console.log(route, "offline fallback OK");
  }
} finally {
  if (server.exitCode === null) {
    const stopped = once(server, "exit");
    server.kill();
    await stopped;
  }
}
