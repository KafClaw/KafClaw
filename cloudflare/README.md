# Markdown Worker for kaf-mirror and KafClaw

GitHub Pages cannot honor `Accept: text/markdown`. Cloudflare Markdown for Agents needs a Pro plan or higher. This Worker is the Free-plan stand-in for both sites.

Deploy it once, then attach two host-specific routes. Do not use `*.scalytics.io/*`, which would also match `www.scalytics.io`. Scalytics Growth owns the scalytics.io zone settings. This Worker does not change zone-wide AI crawler policy.

Allowed hosts, hardcoded in `worker.js`:

- `kafmirror.scalytics.io`
- `kafclaw.scalytics.io`

## Deploy in the Cloudflare dashboard

1. `kafmirror.scalytics.io` is currently DNS-only (grey cloud) and answers as GitHub Pages, with no `cf-ray`. Before the Worker can run on that host, set its CNAME (or A/AAAA) to **Proxied** (orange cloud) and use **SSL/TLS Full** or **Full (strict)** if the GitHub Pages certificate is valid. Docs: [proxy status](https://developers.cloudflare.com/dns/proxy-status/) and [encryption modes](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/). Do not use Flexible. `kafclaw.scalytics.io` is already proxied.
2. Workers & Pages > Create > Start with Hello World! Name it `scalytics-oss-md` (or similar) and deploy once so the Worker exists.
3. Edit code, paste `worker.js` (the ES module that starts with `export default`), Deploy.
4. Settings > Domains & Routes > Add route, twice:
   - Route: `kafmirror.scalytics.io/*`, zone `scalytics.io`
   - Route: `kafclaw.scalytics.io/*`, zone `scalytics.io`
5. Do not add a route for `www.scalytics.io` or `scalytics.io`.
6. Check, after the site deploys (and after kafmirror is proxied):

```
curl -sS -D - -H 'Accept: text/markdown' https://kafclaw.scalytics.io/
curl -sS -D - -H 'Accept: text/markdown' https://kafmirror.scalytics.io/
```

Expect `content-type: text/markdown; charset=utf-8`, `vary` including `Accept`, and a markdown body. A request without that Accept should still be HTML.

Each route counts toward the [Workers Free limit](https://developers.cloudflare.com/workers/platform/pricing/) (100,000 requests per day).

## Shared zone AI policy

The scalytics.io zone already has a Content-Signal of `ai-train=no, search=yes, ai-input=yes` on www (Webflow origin). That zone-wide AI crawler policy is owned by Scalytics Growth. Do not change it from this work. If Bot Preference Sync later prepends `ai-train=no` and training-crawler Disallows onto these subdomains, that will conflict with the origin robots.txt files (`ai-train=yes` for Apache 2.0 visibility). Report that conflict rather than changing the zone setting.
