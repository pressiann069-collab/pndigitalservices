// Builds an SEO-ready static site from index.html into dist/.
// Usage: node build.js https://www.your-domain.com
// Output: dist/index.html (EN), dist/bg/index.html (BG), sitemap.xml, robots.txt, og-image.png, favicons.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const SITE = (process.argv[2] || 'https://www.example.com').replace(/\/+$/, '');
const SRC = 'file://' + path.resolve(__dirname, 'index.html');
const OUT = path.resolve(__dirname, 'dist');
const TODAY = new Date().toISOString().slice(0, 10);

const META = {
  en: {
    path: '/', file: 'index.html', locale: 'en_US',
    title: 'Web Design & Digital Marketing in Bulgaria | PN Digital Services',
    desc: 'Websites from €490, online stores, Google & Facebook ads and social media management for small businesses in Bulgaria. Get an instant price and a free consultation.',
  },
  bg: {
    path: '/bg/', file: 'bg/index.html', locale: 'bg_BG',
    title: 'Изработка на сайт и дигитален маркетинг | PN Digital Services',
    desc: 'Изработка на сайт от €490, онлайн магазини, реклама в Google и Facebook и поддръжка на социални мрежи за малкия бизнес. Изчислете цена веднага, консултацията е безплатна.',
  },
};

const FAVICON_SVG = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#121418"/><text x="32" y="42" text-anchor="middle" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-size="26" fill="#F2F3EF">PN</text></svg>`;

const OG_HTML = `<html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded:wght@800&family=Manrope:wght@600&display=swap"></head>
<body style="margin:0;width:1200px;height:630px;background:#121418;color:#F2F3EF;font-family:Manrope,sans-serif;display:flex;flex-direction:column;justify-content:space-between;padding:72px;box-sizing:border-box">
<div style="display:flex;align-items:center;gap:18px;font:800 30px Unbounded,sans-serif"><span style="display:grid;place-items:center;width:64px;height:64px;border-radius:16px;background:#F2F3EF;color:#121418;font-size:24px">PN</span>PN Digital Services</div>
<div style="font:800 76px/1.02 Unbounded,sans-serif;letter-spacing:-.03em">More customers <span style="color:#6F86FF">online.</span><br><span style="background:linear-gradient(transparent 68%,#FFB21E 68%,#FFB21E 92%,transparent 92%)">Zero</span> headaches.</div>
<div style="font-size:28px;color:#A3A8B0">Websites · Google &amp; Facebook ads · Social media · Bulgaria</div></body></html>`;

(async () => {
  fs.rmSync(OUT, { recursive: true, force: true });
  fs.mkdirSync(path.join(OUT, 'bg'), { recursive: true });
  const browser = await chromium.launch();

  for (const lang of ['en', 'bg']) {
    const page = await browser.newPage();
    await page.goto(SRC);
    await page.click('#lang-' + lang);
    const html = await page.evaluate(({ lang, META, SITE }) => {
      const m = META[lang], other = lang === 'en' ? 'bg' : 'en';
      const d = document, root = d.documentElement;
      root.lang = lang; root.dataset.static = '1';

      // Language switch becomes real links between the two pages.
      const rel = l => (lang === 'en' ? (l === 'en' ? './' : 'bg/') : (l === 'en' ? '../' : './'));
      d.querySelector('.lang').innerHTML = ['en', 'bg'].map(l =>
        `<a href="${rel(l)}" hreflang="${l}" lang="${l}"${l === lang ? ' aria-current="page"' : ''}>${l.toUpperCase()}</a>`).join('');

      // Clean up attributes the runtime switcher added.
      d.querySelectorAll('*').forEach(el => [...el.attributes].forEach(a => { if (/^data-en/.test(a.name)) el.removeAttribute(a.name); }));
      d.getElementById('formMsg').hidden = true;

      // Structured data.
      const faq = [...d.querySelectorAll('#faq details')].map(x => ({
        '@type': 'Question', name: x.querySelector('summary').textContent.trim(),
        acceptedAnswer: { '@type': 'Answer', text: x.querySelector('p').textContent.trim() },
      }));
      const offers = [...d.querySelectorAll('#calcOpts .opt')].map(o => {
        const i = o.querySelector('input');
        const monthly = !!i.dataset.month;
        return {
          '@type': 'Offer', priceCurrency: 'EUR',
          price: i.dataset.once || i.dataset.month || i.dataset.year,
          itemOffered: { '@type': 'Service', name: o.querySelector('.opt-name').textContent.trim(), description: o.querySelector('.opt-desc').textContent.trim() },
          ...(monthly ? { priceSpecification: { '@type': 'UnitPriceSpecification', price: i.dataset.month, priceCurrency: 'EUR', unitCode: 'MON' } } : {}),
        };
      });
      const url = SITE + m.path;
      const ld = [
        {
          '@context': 'https://schema.org', '@type': 'ProfessionalService', '@id': SITE + '/#business',
          name: 'PN Digital Services', url, logo: SITE + '/favicon.svg', image: SITE + '/og-image.png',
          description: m.desc, areaServed: { '@type': 'Country', name: 'Bulgaria' },
          knowsLanguage: ['bg', 'en'], priceRange: '€€',
          email: 'pndigitalservices@gmail.com', telephone: '+359882738305',
          contactPoint: { '@type': 'ContactPoint', contactType: 'sales', email: 'pndigitalservices@gmail.com', telephone: '+359882738305', availableLanguage: ['Bulgarian', 'English'] },
          openingHoursSpecification: { '@type': 'OpeningHoursSpecification', dayOfWeek: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], opens: '09:00', closes: '18:00' },
          hasOfferCatalog: { '@type': 'OfferCatalog', name: d.querySelector('#pricing h2').textContent.trim(), itemListElement: offers },
        },
        { '@context': 'https://schema.org', '@type': 'WebSite', name: 'PN Digital Services', url: SITE + '/', inLanguage: lang },
        { '@context': 'https://schema.org', '@type': 'FAQPage', mainEntity: faq },
      ];

      // Rebuild <head>: SEO tags first, then the existing font links and styles.
      const keep = [...d.head.querySelectorAll('link[rel="preconnect"], link[rel="stylesheet"], style')].map(e => e.outerHTML).join('\n');
      const esc = s => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
      d.head.innerHTML = `
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(m.title)}</title>
<meta name="description" content="${esc(m.desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="${url}">
<link rel="alternate" hreflang="en" href="${SITE}${META.en.path}">
<link rel="alternate" hreflang="bg" href="${SITE}${META.bg.path}">
<link rel="alternate" hreflang="x-default" href="${SITE}${META.en.path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PN Digital Services">
<meta property="og:title" content="${esc(m.title)}">
<meta property="og:description" content="${esc(m.desc)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${SITE}/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="${m.locale}">
<meta property="og:locale:alternate" content="${META[other].locale}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#121418">
<link rel="icon" href="${lang === 'en' ? '' : '../'}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="${lang === 'en' ? '' : '../'}apple-touch-icon.png">
${keep}
<script type="application/ld+json">${JSON.stringify(ld)}</script>`;
      return '<!doctype html>\n' + root.outerHTML;
    }, { lang, META, SITE });
    fs.writeFileSync(path.join(OUT, META[lang].file), html);
    await page.close();
  }

  // Images: social preview card and touch icon.
  const og = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await og.setContent(OG_HTML, { waitUntil: 'networkidle' });
  await og.screenshot({ path: path.join(OUT, 'og-image.png') });
  const ic = await browser.newPage({ viewport: { width: 180, height: 180 } });
  await ic.setContent(`<body style="margin:0">${FAVICON_SVG.replace('<svg ', '<svg width="180" height="180" ')}</body>`);
  await ic.screenshot({ path: path.join(OUT, 'apple-touch-icon.png') });
  await browser.close();

  fs.writeFileSync(path.join(OUT, 'favicon.svg'), FAVICON_SVG);
  fs.writeFileSync(path.join(OUT, '.nojekyll'), '');
  fs.writeFileSync(path.join(OUT, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);
  const alts = ['en', 'bg'].map(l => `    <xhtml:link rel="alternate" hreflang="${l}" href="${SITE}${META[l].path}"/>`).join('\n');
  fs.writeFileSync(path.join(OUT, 'sitemap.xml'),
`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${['en', 'bg'].map(l => `  <url>\n    <loc>${SITE}${META[l].path}</loc>\n    <lastmod>${TODAY}</lastmod>\n${alts}\n  </url>`).join('\n')}
</urlset>
`);
  console.log('Built dist/ for', SITE);
})();
