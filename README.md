# PN Digital Services website

Bilingual (EN/BG) sales website for PN Digital Services.

- `index.html` – source page with the EN/BG language switcher
- `build.js` – builds the deployable site into `dist/` (EN at `/`, BG at `/bg/`, plus sitemap, robots.txt and social image)

Build:

```bash
node build.js https://your-domain.com
```

Deploy the contents of `dist/` to Netlify (publish directory: `dist`).
