import { createServer } from "node:http";
import assert from "node:assert/strict";
import worker, { wantsMarkdown, markdownPath, isPassthroughPath, HOP_HEADER } from "./worker.js";

assert.equal(wantsMarkdown("text/markdown"), true);
assert.equal(wantsMarkdown("text/html"), false);
assert.equal(markdownPath("/"), "/index.md");
assert.equal(markdownPath("/start.html"), "/start.md");
assert.equal(markdownPath("/cli-commands.html"), "/cli-commands.md");
assert.equal(markdownPath("/start-here/getting-started/"), "/start-here/getting-started/index.md");
assert.equal(markdownPath("/docs"), "/docs/index.md");
assert.equal(isPassthroughPath("/styles.css"), true);
assert.equal(isPassthroughPath("/robots.txt"), true);
assert.equal(isPassthroughPath("/start.html"), false);

const files = {
  "/": { type: "text/html", body: "<html>home</html>" },
  "/index.md": { type: "text/plain", body: "# Home\n" },
  "/start.html": { type: "text/html", body: "<html>start</html>" },
  "/start.md": { type: "text/plain", body: "# Start\n" },
  "/docs/": { type: "text/html", body: "<html>docs</html>" },
  "/docs/index.md": { type: "text/plain", body: "# Docs\n" },
};

const server = createServer((req, res) => {
  const item = files[req.url];
  if (!item) {
    res.writeHead(404, { "Content-Type": "text/html" });
    res.end("<html>404</html>");
    return;
  }
  res.writeHead(200, { "Content-Type": item.type });
  if (req.method === "HEAD") { res.end(); return; }
  res.end(item.body);
});

await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const { port } = server.address();
const origin = `http://127.0.0.1:${port}`;
const originalFetch = globalThis.fetch;
globalThis.fetch = (input, init) => {
  const req = input instanceof Request ? input : new Request(input, init);
  const u = new URL(req.url);
  return originalFetch(new Request(origin + u.pathname + u.search, req));
};

try {
  const html = await worker.fetch(new Request("https://kafmirror.scalytics.io/start.html", {
    headers: { Accept: "text/html" },
  }));
  assert.match(html.headers.get("content-type"), /text\/html/);

  const md = await worker.fetch(new Request("https://kafmirror.scalytics.io/start.html", {
    headers: { Accept: "text/markdown" },
  }));
  assert.equal(md.headers.get("content-type"), "text/markdown; charset=utf-8");
  assert.equal(md.headers.get("vary"), "Accept");
  assert.equal(await md.text(), "# Start\n");

  const claw = await worker.fetch(new Request("https://kafclaw.scalytics.io/docs/", {
    headers: { Accept: "text/markdown" },
  }));
  assert.equal(await claw.text(), "# Docs\n");

  const www = await worker.fetch(new Request("https://www.scalytics.io/", {
    headers: { Accept: "text/markdown" },
  }));
  // allowlist: host not served by this worker, pass through to whatever fetch returns
  // In this harness fetch goes to the local origin "/", which is HTML.
  assert.match(www.headers.get("content-type"), /text\/html/);

  const home = await worker.fetch(new Request("https://kafmirror.scalytics.io/", {
    headers: { Accept: "text/markdown" },
  }));
  assert.equal(await home.text(), "# Home\n");

  console.log("worker tests passed");
} finally {
  globalThis.fetch = originalFetch;
  server.close();
}
