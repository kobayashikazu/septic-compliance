# Septic Compliance Media (Cloudflare Pages Ready)

Static HTML site generator (`build_site.py`), Cloudflare Pages redirect middleware (`functions/_middleware.js`), and pre-built `dist/` output for **Septic Compliance**.
Canonical domain: `https://septic-compliance.webmaster-kazu.com`

## 1. Push to GitHub
```bash
git add .
git commit -m "US SEO best practices + custom domain redirect to septic-compliance.webmaster-kazu.com"
git push
```

## 2. Cloudflare Pages Setup (Free Tier)
1. **Custom Domain**: Cloudflare Pages → Project → **Custom domains** → Add `septic-compliance.webmaster-kazu.com`.
2. **Build Settings**:
   - Framework preset: `None`
   - Build command: `python3 build_site.py` (or leave blank to deploy pre-built `dist/`)
   - Build output directory: `dist`
3. **Automatic 301 Redirect (`pages.dev` → custom domain)**:
   - `functions/_middleware.js` automatically issues a **301 Moved Permanently** redirect from `https://septic-compliance.pages.dev/*` to `https://septic-compliance.webmaster-kazu.com/*` (preserving path and query parameters).
   - Preview URLs (`*.septic-compliance.pages.dev`) remain accessible for testing with `X-Robots-Tag: noindex, nofollow`.
   - `dist/_redirects` is also included as a static fallback.

## 3. Environment Variables (Optional)
- `SITE_URL` (default: `https://septic-compliance.webmaster-kazu.com`)
- `GUMROAD_A` / `GUMROAD_B` / `GUMROAD_BUNDLE` (pre-configured with live Gumroad URLs)
- `CORRECTIONS_EMAIL`
