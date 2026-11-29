# PN Digital Services website

Bilingual (EN/BG) sales website for PN Digital Services.

- `index.html` – source page with the EN/BG language switcher
- `build.js` – builds the deployable site into `dist/` (EN at `/`, BG at `/bg/`, plus sitemap, robots.txt and social image)

Build:

```bash
node build.js https://your-domain.com
```

Live site: https://pndigitalservices.netlify.app (Netlify). A copy is also served by GitHub Pages from the `gh-pages` branch; its canonical links point to Netlify.

Publish an update:

```bash
node build.js https://pndigitalservices.netlify.app
git add -A && git commit -m "Update site"
git push origin main
git subtree push --prefix dist origin gh-pages
# then upload dist/ to Netlify (zip deploy) or connect the repo in Netlify for automatic deploys
```

The contact form sends enquiries to pndigitalservices@gmail.com through FormSubmit.
`netlify.toml` is kept so the repository can also be deployed on Netlify (publish directory: `dist`).
