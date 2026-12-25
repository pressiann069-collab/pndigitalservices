#!/usr/bin/env python3
"""Builds the PN Digital Services consultation funnel as a static site.

Input:  funnel/design/*.dc.html  (the pages exported from the Claude design canvas)
Output: funnel/site/             (deploy this folder to Netlify)

English is the main page (/), Bulgarian lives at /bg/. Calendly is embedded in the
booking section, and a booked call sends the visitor to the thank-you page.

Usage: python3 funnel/build.py
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT / "design"
SITE = ROOT / "site"

SITE_URL = "https://pndigital-team.netlify.app"
CALENDLY_URL = "https://calendly.com/pressiann069/free-consultation"
# Fill in your Meta Pixel ID to start tracking (only after a visitor accepts cookies).
META_PIXEL_ID = ""

PAGES = {
    # design file: (output path, language, kind)
    "English.dc.html": ("index.html", "en", "landing"),
    "Main.dc.html": ("bg/index.html", "bg", "landing"),
    "PrivacyEN.dc.html": ("privacy/index.html", "en", "privacy"),
    "Privacy.dc.html": ("bg/privacy/index.html", "bg", "privacy"),
}
LINKS = {
    "English.dc.html": "/",
    "Main.dc.html": "/bg/",
    "PrivacyEN.dc.html": "/privacy/",
    "Privacy.dc.html": "/bg/privacy/",
}

TEXT = {
    "en": {
        "roles": ["Strategist", "Copywriter", "Camera operator", "Video editor", "Designer", "Answers comments at 11 pm"],
        "you": "You", "team": "The team",
        "board_now": "Your marketing department right now", "board_team": "Your marketing department with us",
        "flip": "Pass the baton", "flip_back": "Take me back",
        "cal_fallback": "Calendar not loading? Open it in a new tab",
        "thanks": "/thank-you/",
        "desc": "We take over your whole online presence: strategy, content and the visibility that brings clients. Book a free 20-minute consultation.",
    },
    "bg": {
        "roles": ["Стратег", "Копирайтър", "Оператор", "Монтажист", "Дизайнер", "Отговаря на коментари в 23:00"],
        "you": "Ти", "team": "Екипът",
        "board_now": "Маркетинг отделът ти в момента", "board_team": "Маркетинг отделът ти с нас",
        "flip": "Предай щафетата", "flip_back": "Върни ме обратно",
        "cal_fallback": "Календарът не се зарежда? Отвори го в нов прозорец",
        "thanks": "/bg/thank-you/",
        "desc": "Поемаме цялото ти онлайн присъствие: стратегията, съдържанието и разпознаваемостта, която носи клиенти. Запази безплатна 20-минутна консултация.",
    },
}

SCRIPT = r"""<script>
(function(){
  var LANG = document.documentElement.lang;
  var T = %(text)s;
  var PIXEL = %(pixel)s;
  var CALENDLY = %(calendly)s;

  /* "Pass the baton" board */
  var flip = document.getElementById('flipBtn'), team = false;
  if (flip) flip.addEventListener('click', function(){
    team = !team;
    document.querySelectorAll('.who-tag').forEach(function(el){
      el.textContent = team ? T.team : T.you;
      el.style.background = team ? '#c3ccff' : '#ffb21e';
    });
    document.getElementById('boardTitle').textContent = team ? T.board_team : T.board_now;
    flip.textContent = team ? T.flip_back : T.flip;
    flip.setAttribute('aria-pressed', String(team));
  });

  /* Cookie consent: Meta Pixel loads only after "Accept" */
  function getConsent(){ try { return localStorage.getItem('pn-cookies'); } catch(e) { return null; } }
  function setConsent(v){ try { localStorage.setItem('pn-cookies', v); } catch(e) {} }
  function loadPixel(){
    if (!PIXEL || window.fbq) return;
    !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');
    fbq('init', PIXEL); fbq('track', 'PageView');
    if (document.body.dataset.page === 'thanks') fbq('track', 'Schedule');
  }
  var bar = document.getElementById('cookieBar');
  function showBar(show){ if (bar) bar.hidden = !show; }
  showBar(getConsent() === null);
  if (getConsent() === 'yes') loadPixel();
  var acc = document.getElementById('cookieAccept'), dec = document.getElementById('cookieDecline'), open = document.getElementById('cookieOpen');
  if (acc) acc.addEventListener('click', function(){ setConsent('yes'); showBar(false); loadPixel(); });
  if (dec) dec.addEventListener('click', function(){ setConsent('no'); showBar(false); });
  if (open) open.addEventListener('click', function(){ showBar(true); });

  /* Calendly: pass the ad's UTM tags on, then go to the thank-you page after a booking */
  var cal = document.getElementById('calendly');
  if (cal) {
    var url = CALENDLY + '?hide_gdpr_banner=1&primary_color=2340e0';
    new URLSearchParams(location.search).forEach(function(v, k){
      if (/^utm_/.test(k)) url += '&' + encodeURIComponent(k) + '=' + encodeURIComponent(v);
    });
    cal.setAttribute('data-url', url);
    var s = document.createElement('script');
    s.src = 'https://assets.calendly.com/assets/external/widget.js'; s.async = true;
    document.body.appendChild(s);
    window.addEventListener('message', function(e){
      var host = ''; try { host = new URL(e.origin).hostname; } catch(err) { return; }
      if (/(^|\.)calendly\.com$/.test(host) && e.data && e.data.event === 'calendly.event_scheduled') {
        location.href = T.thanks;
      }
    });
  }
})();
</script>"""


def head(lang, title, desc, helmet, noindex=False, canonical=""):
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{'<meta name="robots" content="noindex">' if noindex else ''}
{f'<link rel="canonical" href="{SITE_URL}{canonical}">' if canonical else ''}
<link rel="alternate" hreflang="en" href="{SITE_URL}/">
<link rel="alternate" hreflang="bg" href="{SITE_URL}/bg/">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{helmet.strip()}
<style>[hidden]{{display:none!important}}</style>
</head>
"""


def convert(src, lang, kind, out_path):
    html = src.read_text(encoding="utf-8")
    t = TEXT[lang]
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip()
    helmet = re.search(r"<helmet>(.*?)</helmet>", html, re.S).group(1)
    body = re.search(r"<x-dc>(.*?)</x-dc>", html, re.S).group(1)
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)

    # Links between pages
    for f, url in LINKS.items():
        body = body.replace(f'href="{f}"', f'href="{url}"')

    if kind == "landing":
        # Roles board: expand the loop and make the flip button work with plain JS
        loop = re.search(r'<sc-for list="\{\{roles\}\}"[^>]*>(.*?)</sc-for>', body, re.S)
        row = loop.group(1)
        rows = "".join(
            row.replace("{{role.name}}", name)
               .replace("background: {{tag}};", "background: #ffb21e;")
               .replace("<span style=\"background: #ffb21e;", "<span class=\"who-tag\" style=\"background: #ffb21e;")
               .replace("{{who}}", t["you"])
            for name in t["roles"])
        body = body[:loop.start()] + rows + body[loop.end():]
        body = body.replace("{{boardTitle}}", t["board_now"]).replace('<h2 style="margin: 0 0 14px;', '<h2 id="boardTitle" style="margin: 0 0 14px;')
        body = body.replace('onClick="{{flip}}"', 'id="flipBtn" aria-pressed="false"').replace("{{flipLabel}}", t["flip"])
        # Hero button scrolls to the embedded calendar
        body = body.replace('href="{{bookUrl}}" style=', 'href="#book" style=', 1)
        # Booking card: the "Choose a time" button becomes the embedded Calendly calendar
        body = re.sub(
            r'<a href="\{\{bookUrl\}\}" onClick="\{\{book\}\}"[^>]*>.*?</a>',
            f'<div id="calendly" class="calendly-inline-widget" style="min-width: 280px; height: 700px; margin: 0 -12px"></div>'
            f'<p style="margin: 0; font-size: 16px"><a href="{CALENDLY_URL}" target="_blank" rel="noopener">{t["cal_fallback"]}</a></p>',
            body, flags=re.S)
        body = re.sub(r'<sc-if value="\{\{missing\}\}"[^>]*>.*?</sc-if>', "", body, flags=re.S)
        # Cookie bar
        body = re.sub(r'<sc-if value="\{\{askCookies\}\}"[^>]*>(.*?)</sc-if>',
                      lambda m: m.group(1).replace("<section aria-label", '<section id="cookieBar" hidden aria-label', 1),
                      body, flags=re.S)
        body = body.replace('onClick="{{declineCookies}}"', 'id="cookieDecline"')
        body = body.replace('onClick="{{acceptCookies}}"', 'id="cookieAccept"')
        body = body.replace('onClick="{{openCookies}}"', 'id="cookieOpen"')

    leftover = re.findall(r"\{\{[^}]*\}\}|<sc-[a-z]+|onClick=", body)
    assert not leftover, f"{src.name}: unconverted parts {leftover}"

    js = SCRIPT % {
        "text": __import__("json").dumps({k: v for k, v in t.items() if k != "roles"}, ensure_ascii=False),
        "pixel": __import__("json").dumps(META_PIXEL_ID),
        "calendly": __import__("json").dumps(CALENDLY_URL),
    }
    canonical = "/" + out_path.replace("index.html", "")
    page = head(lang, title, t["desc"] if kind == "landing" else title, helmet, canonical=canonical)
    page += f'<body data-page="{kind}">\n{body.strip()}\n{js}\n</body>\n</html>\n'
    dest = SITE / out_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")


def thank_you(lang):
    en = lang == "en"
    helmet = re.search(r"<helmet>(.*?)</helmet>", (DESIGN / "English.dc.html").read_text(encoding="utf-8"), re.S).group(1)
    c = {
        "title": "You're booked" if en else "Часът е запазен",
        "home": "/" if en else "/bg/",
        "other": ("/bg/thank-you/", "bg", "Български") if en else ("/thank-you/", "en", "English"),
        "h1": "You're booked. See you soon." if en else "Часът е запазен. До скоро!",
        "lead": ("Your confirmation and Google Meet link are on their way to your inbox. If the email isn't there in a few minutes, check your spam folder."
                 if en else "Потвърждението и линкът за Google Meet идват на имейла ти. Ако не го видиш до няколко минути, провери в папка „Спам“."),
        "prep_h": "Get the most out of your 20 minutes" if en else "Как да вземеш максимума от 20-те минути",
        "prep": (["Have your website and social media links ready.",
                  "Think of one or two goals for the next 3 months, such as more bookings or more enquiries.",
                  "Note down what you've already tried and what didn't work."] if en else
                 ["Приготви линковете към сайта и профилите си в социалните мрежи.",
                  "Помисли за една-две цели за следващите 3 месеца, например повече резервации или повече запитвания.",
                  "Запиши какво вече си пробвал и какво не е проработило."]),
        "resched": ("Can't make it? Use the reschedule link in your confirmation email, so the slot can go to someone else."
                    if en else "Няма да успееш? Използвай линка за смяна на часа в имейла с потвърждението, за да може часът да отиде при някой друг."),
        "q": "Questions before the call?" if en else "Въпроси преди разговора?",
        "call": "Call or message us on Viber or WhatsApp:" if en else "Обади се или ни пиши във Viber или WhatsApp:",
        "back": "Back to the homepage" if en else "Към началната страница",
        "privacy": "/privacy/" if en else "/bg/privacy/",
        "privacy_t": "Privacy policy" if en else "Политика за поверителност",
        "cookies": "Cookie settings" if en else "Настройки за бисквитки",
        "bar": ("With your consent we use Meta cookies to measure our ads and show them to the right people. If you decline, the page works just the same."
                if en else "С твое съгласие ползваме бисквитки на Meta, за да измерваме рекламите си и да ги показваме на подходящи хора. Ако откажеш, страницата работи по същия начин."),
        "decline": "Decline" if en else "Отказвам", "accept": "Accept" if en else "Приемам",
        "more": "Learn more" if en else "Научи повече",
    }
    steps = "".join(f'<li style="padding-left: 8px">{s}</li>' for s in c["prep"])
    body = f"""<div style="font-family: 'Manrope', Arial, sans-serif; font-size: 17px; line-height: 1.5; color: #121418; background: #ffffff; min-height: 100vh; display: flex; flex-direction: column">
<div style="background: #2340e0; color: #ffffff">
<header style="max-width: 1240px; margin: 0 auto; padding: 20px 24px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px">
<a href="{c['home']}" style="display: flex; align-items: center; gap: 12px; font-weight: 700; font-size: 18px; color: #ffffff; text-decoration: none"><span aria-hidden="true" style="display: inline-grid; place-items: center; width: 40px; height: 40px; border-radius: 10px; background: #121418; color: #f2f3ef; font-family: 'Unbounded', 'Arial Black', sans-serif; font-weight: 800; font-size: 14px">PN</span><span>PN Digital Services</span></a>
<a href="{c['other'][0]}" lang="{c['other'][1]}" style="display: inline-flex; align-items: center; min-height: 44px; color: #ffffff; font-weight: 700; text-decoration: none">{c['other'][2]}</a>
</header>
<section style="max-width: 1240px; margin: 0 auto; padding: 48px 24px 72px">
<p aria-hidden="true" style="margin: 0 0 20px; display: inline-grid; place-items: center; width: 64px; height: 64px; border-radius: 50%; background: #ffb21e; color: #121418; font-size: 32px; font-weight: 800">✓</p>
<h1 style="margin: 0 0 18px; font-size: clamp(30px, 4vw, 50px); line-height: 1.1; font-weight: 800; letter-spacing: -0.03em">{c['h1']}</h1>
<p style="margin: 0; font-size: 19px; line-height: 1.5; font-weight: 500; max-width: 34em">{c['lead']}</p>
</section>
</div>
<main style="flex: 1; max-width: 1240px; width: 100%; margin: 0 auto; padding: 72px 24px; display: flex; flex-wrap: wrap; gap: 48px 72px">
<div style="flex: 1 1 440px">
<h2 style="margin: 0 0 28px; font-size: clamp(24px, 2.6vw, 32px); line-height: 1.15; font-weight: 800">{c['prep_h']}</h2>
<ol style="margin: 0; padding-left: 1.3em; display: flex; flex-direction: column; gap: 18px">{steps}</ol>
</div>
<div style="flex: 1 1 360px; display: flex; flex-direction: column; gap: 20px">
<p style="margin: 0; padding: 24px; background: #e3e7fd; border-radius: 14px">{c['resched']}</p>
<div style="padding: 24px; background: #121418; color: #ffffff; border-radius: 14px; display: flex; flex-direction: column; gap: 12px">
<strong style="font-size: 19px">{c['q']}</strong>
<span>{c['call']}</span>
<div style="display: flex; flex-wrap: wrap; gap: 10px">
<a href="tel:+359882738305" style="color: #ffffff; font-weight: 700; white-space: nowrap">+359 88 273 8305</a>
<a href="viber://chat?number=%2B359882738305" style="color: #ffffff">Viber</a>
<a href="https://wa.me/359882738305" target="_blank" rel="noopener" style="color: #ffffff">WhatsApp</a>
</div>
</div>
<a href="{c['home']}" style="align-self: flex-start; display: inline-flex; align-items: center; min-height: 52px; padding: 12px 26px; border: 2px solid #121418; border-radius: 999px; font-weight: 700; text-decoration: none">{c['back']}</a>
</div>
</main>
<footer style="background: #121418; color: #ffffff">
<div style="max-width: 1240px; margin: 0 auto; padding: 32px 24px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px 32px; font-size: 17px">
<strong>PN Digital Services</strong><a href="tel:+359882738305" style="color: #ffffff; font-weight: 700; white-space: nowrap">+359 88 273 8305</a><a href="mailto:pndigitalservices@gmail.com" style="color: #ffffff">pndigitalservices@gmail.com</a><a href="{c['privacy']}" style="color: #ffffff">{c['privacy_t']}</a><button type="button" id="cookieOpen" style="padding: 0; font: inherit; color: #ffffff; background: none; border: 0; text-decoration: underline; cursor: pointer">{c['cookies']}</button>
</div>
</footer>
<section id="cookieBar" hidden aria-label="{c['cookies']}" style="position: sticky; bottom: 0; z-index: 5; background: #ffffff; color: #121418; border-top: 3px solid #121418">
<div style="max-width: 1240px; margin: 0 auto; padding: 18px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 14px 32px">
<p style="margin: 0; flex: 3 1 420px; font-size: 17px; line-height: 1.45">{c['bar']} <a href="{c['privacy']}">{c['more']}</a></p>
<div style="flex: 1 1 290px; display: flex; flex-wrap: wrap; gap: 12px">
<button type="button" id="cookieDecline" style="flex: 1 1 130px; min-height: 48px; padding: 10px 22px; font: inherit; font-weight: 700; color: #121418; background: #ffffff; border: 2px solid #121418; border-radius: 999px; cursor: pointer">{c['decline']}</button>
<button type="button" id="cookieAccept" style="flex: 1 1 130px; min-height: 48px; padding: 10px 22px; font: inherit; font-weight: 700; color: #121418; background: #ffffff; border: 2px solid #121418; border-radius: 999px; cursor: pointer">{c['accept']}</button>
</div>
</div>
</section>
</div>"""
    t = TEXT[lang]
    js = SCRIPT % {
        "text": __import__("json").dumps({k: v for k, v in t.items() if k != "roles"}, ensure_ascii=False),
        "pixel": __import__("json").dumps(META_PIXEL_ID),
        "calendly": __import__("json").dumps(CALENDLY_URL),
    }
    page = head(lang, c["title"] + " · PN Digital Services", c["lead"], helmet, noindex=True)
    page += f'<body data-page="thanks">\n{body}\n{js}\n</body>\n</html>\n'
    dest = SITE / (("" if en else "bg/") + "thank-you/index.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    for f, (out, lang, kind) in PAGES.items():
        convert(DESIGN / f, lang, kind, out)
    thank_you("en")
    thank_you("bg")
    fav = ROOT.parent / "dist" / "favicon.svg"
    if fav.exists():
        shutil.copy(fav, SITE / "favicon.svg")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /thank-you/\nDisallow: /bg/thank-you/\n", encoding="utf-8")
    print("Built", SITE)


if __name__ == "__main__":
    main()
