# Septic Compliance Media (Cloudflare Pages Ready)

Static HTML site generator (`build_site.py`) and pre-built `dist/` output for **Septic Compliance**.
Zero external dependencies (Python 3 standard library only). External CSS, fonts, JS, and images = 0.

## Quick Deploy to Cloudflare Pages (Free Tier)

### 1. Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit: Septic Compliance static site"
git branch -M main
git remote add origin https://github.com/<YOUR_USER>/<YOUR_REPO>.git
git push -u origin main
```

### 2. Connect in Cloudflare Pages
1. Open Cloudflare Dashboard → **Workers & Pages** → **Create** → **Pages** → **Connect to Git**.
2. Select your GitHub repository.
3. Configure Build Settings (choose either option):
   - **Option A (Auto-build on push — recommended):**
     - Framework preset: `None`
     - Build command: `python3 build_site.py`
     - Build output directory: `dist`
   - **Option B (Instant deploy using pre-built `dist/`):**
     - Framework preset: `None`
     - Build command: *(leave blank)*
     - Build output directory: `dist`

### 3. Environment Variables (Optional, for Option A)
Set these in Cloudflare Pages → Settings → Environment variables to inject your live URLs automatically:
- `SITE_URL` — e.g. `https://yourdomain.com`
- `GUMROAD_A` — Gumroad checkout URL for SKU A ($79)
- `GUMROAD_B` — Gumroad checkout URL for SKU B ($49)
- `GUMROAD_BUNDLE` — Gumroad checkout URL for Bundle ($99)
- `CORRECTIONS_EMAIL` — e.g. `corrections@yourdomain.com`

## Quarterly Data Update
1. Update `septic-data.json` (update `meta.verifiedOn` and `meta.version`).
2. Run `python3 build_site.py`.
3. `git add . && git commit -m "Quarterly update" && git push`.
