# PN Digital Services website

Bilingual (EN/BG) sales website for PN Digital Services.

- `index.html` – source page with the EN/BG language switcher
- `build.js` – builds the deployable site into `dist/` (EN at `/`, BG at `/bg/`, plus sitemap, robots.txt and social image)

Build:

```bash
node build.js https://your-domain.com
```

Live site: https://pressiann069-collab.github.io/pndigitalservices/ (GitHub Pages, served from the `gh-pages` branch).

Publish an update:

```bash
node build.js https://pressiann069-collab.github.io/pndigitalservices
git add -A && git commit -m "Update site"
git push origin main
git subtree push --prefix dist origin gh-pages
```

The contact form sends enquiries to pndigitalservices@gmail.com through FormSubmit.
`netlify.toml` is kept so the repository can also be deployed on Netlify (publish directory: `dist`).
