# Launch checklist

Everything between this repo on `main` and a real visitor on {{DOMAIN}}.
Tick in the pull request that does it.

- [ ] `robots.txt`: replace `Disallow: /` with `Disallow:` so crawlers
      are welcome.
- [ ] `{{DOMAIN}}` on Cloudflare DNS, custom domain on the production
      Worker (HANDOFF.md, step C2).
- [ ] `www.{{DOMAIN}}` redirects to `{{DOMAIN}}`.
- [ ] Staging and preprod Preview URLs do not get indexed: check that
      Workers Previews send `X-Robots-Tag: noindex`, or add it for
      non-prod.
- [ ] `CONTACT_EMAIL` in `src/config.ts` receives mail.
- [ ] `POSTAL_ADDRESS` in `src/config.ts` is the real address; the marker is
      gone from the footer.
- [ ] Legal pages (privacy, terms) reviewed by a lawyer; every `{{...}}`
      placeholder filled.
- [ ] Lighthouse mobile ≥ 95 on all four categories against the
      production URL.
