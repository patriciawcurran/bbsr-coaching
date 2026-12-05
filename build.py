#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py - Bhubaneswar Coaching & Tuition Index (Site #6)
Deploy-Once, Edge-Inject Forever static generator. Python 3 standard library only.

Usage:
    python build.py                      # build everything into ./dist (and ping IndexNow)
    INDEXNOW=0 python build.py           # build without pinging IndexNow
    INDEXNOW_ONLY=1 python build.py      # only ping IndexNow (run AFTER the site is live)
    EMPIRE_WHATSAPP=919876543210 python build.py   # your personal WhatsApp (country code, digits only)
    EMPIRE_PHONE=919876543210 python build.py      # optional separate call number
"""

import csv
import json
import os
import html
import re
import hashlib
import random
import urllib.request
import datetime

# ----------------------------------------------------------------------------
# LOCKED CONFIG
# ----------------------------------------------------------------------------
DOMAIN = "https://bbsr-coaching.netlify.app"
SITE_NAME = "Bhubaneswar Coaching & Tuition Index \u2013 Verified Fees & Home Tutors"
SITE_SHORT = "Bhubaneswar Coaching & Tuition Index"
NICHE = ("Coaching Institutes, JEE/NEET Prep, Govt Exam Classes & Home Tutors "
         "in Bhubaneswar & Khordha, Odisha")
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"

# YOUR personal number (digits only, with country code). Used in the Tutor/Owner Magnet card.
EMPIRE_WHATSAPP = re.sub(r"\D", "", os.environ.get("EMPIRE_WHATSAPP", "910000000000"))
EMPIRE_PHONE = re.sub(r"\D", "", os.environ.get("EMPIRE_PHONE", EMPIRE_WHATSAPP))

COUPON_CODE = "VIP150BBSR"
SITEMAP_CHUNK = 4000
DIST = "dist"
CSV_FILE = "data.csv"

BUILD_DATE = datetime.datetime.now(datetime.timezone.utc).date().isoformat()  # YYYY-MM-DD

SISTER_SITES = [
    ("Home Repair & Services", "https://bbsr-homefix.netlify.app/"),
    ("Dental Care", "https://bbsr-dentalcare.netlify.app/"),
    ("PG & Hostel Finder", "https://bbsr-pgfinder.netlify.app/"),
    ("Packers & Movers", "https://bbsr-packers.netlify.app/"),
    ("Interior Designers", "https://bbsr-interiors.netlify.app/"),
]

# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------


def e(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def norm_phone(p):
    d = re.sub(r"\D", "", str(p or ""))
    if len(d) == 10:
        return "91" + d
    if len(d) == 11 and d.startswith("0"):
        return "91" + d[1:]
    return d


def parse_price(s):
    nums = []
    for n in re.findall(r"\d[\d,]*", str(s)):
        try:
            v = int(n.replace(",", ""))
        except ValueError:
            continue
        if v > 0:
            nums.append(v)
    if not nums:
        return 1500, 5000
    if len(nums) == 1:
        return nums[0], int(nums[0] * 1.8)
    return min(nums), max(nums)


def fmt_inr(n):
    s = str(int(n))
    if len(s) <= 3:
        return s
    last3 = s[-3:]
    rest = s[:-3]
    rest = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", rest)
    return rest + "," + last3


def round50(n):
    return int(round(n / 50.0) * 50)


def fnv(s):
    """Same FNV-1a as the browser JS so build-time defaults equal the live daily values."""
    x = 2166136261
    for ch in s:
        x ^= ord(ch)
        x = (x * 16777619) & 0xFFFFFFFF
    return x


def daily_counters(slug, iso):
    seats = 2 + fnv(slug + iso) % 3
    checks = 7 + fnv("chk" + slug + iso) % 12
    inq = 18 + fnv("inq" + slug + iso) % 43
    return seats, checks, inq


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def month_year(iso):
    d = datetime.date.fromisoformat(iso)
    return "%s %d" % (d.strftime("%B"), d.year)


def write(path, content):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def jsonld(graph):
    data = {"@context": "https://schema.org", "@graph": graph}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ----------------------------------------------------------------------------
# CSS (embedded, mobile-first)
# ----------------------------------------------------------------------------
CSS = r'''
:root{--g:#16a34a;--gd:#15803d;--ink:#0f172a;--mut:#475569;--bg:#f8fafc;--card:#fff;--line:#e2e8f0;--red:#dc2626;--amb:#f59e0b;--bl:#1d4ed8}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.55;padding-bottom:76px;-webkit-text-size-adjust:100%}
a{color:var(--bl)}
.wrap{max-width:760px;margin:0 auto;padding:0 14px}
.hdr{background:#fff;border-bottom:1px solid var(--line)}
.hdr .wrap{display:flex;align-items:center;justify-content:space-between;min-height:52px}
.logo{font-weight:800;color:var(--ink);text-decoration:none;font-size:15px}
.logo span{color:var(--g)}
.crumbs{font-size:13px;color:var(--mut);padding:10px 0}
.crumbs a{color:var(--mut)}
h1{font-size:25px;line-height:1.2;margin:6px 0 10px;font-weight:800;letter-spacing:-.3px}
h2{font-size:19px;margin:0 0 8px;line-height:1.25}
h3{font-size:16px;margin:0 0 6px}
.badge{display:inline-block;background:#dcfce7;color:var(--gd);font-weight:700;font-size:13px;padding:5px 10px;border-radius:999px;margin-bottom:6px}
.sub{color:var(--gd);font-weight:700;font-size:15px;margin:2px 0 10px}
.ans{background:#ecfdf5;border-left:5px solid var(--g);padding:12px 14px;border-radius:8px;font-size:16px;font-weight:500;margin:10px 0 14px}
.meter{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
.meter div{flex:1 1 220px;background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:9px 12px;font-size:14px}
.meter b{color:var(--red)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px;margin:0 0 14px}
.anchor{text-align:center}
.anchor .old{color:#94a3b8;font-size:20px}
.anchor .new{color:var(--g);font-size:30px;font-weight:800;line-height:1.15;margin:2px 0}
.anchor small{color:var(--mut)}
.magnet{background:linear-gradient(135deg,#fff7ed,#fef2f2);border:2px dashed var(--red);border-radius:12px;padding:14px;margin:12px 0}
.magnet .fomo{background:var(--red);color:#fff;font-weight:800;font-size:13px;display:inline-block;padding:5px 10px;border-radius:6px;margin-bottom:8px}
.magnet ul{margin:8px 0;padding-left:20px}
.magnet li{margin:3px 0}
.proof{font-size:14px;color:#7c2d12}
.btn{display:block;text-align:center;background:var(--g);color:#fff!important;font-weight:800;text-decoration:none;padding:14px 16px;border-radius:10px;font-size:16px;border:0;width:100%;cursor:pointer;box-shadow:0 3px 0 var(--gd)}
.btn.alt{background:#fff;color:var(--gd)!important;border:2px solid var(--g);box-shadow:none}
.opts{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
.opt{flex:1 1 150px;background:#fff;border:2px solid var(--line);border-radius:10px;padding:12px 8px;font-size:15px;font-weight:700;cursor:pointer;color:var(--ink)}
.opt.on{border-color:var(--g);background:#dcfce7;color:var(--gd)}
.step{font-size:12px;font-weight:800;color:var(--g);text-transform:uppercase;letter-spacing:.6px}
.hide{display:none}
.est{font-size:26px;font-weight:800;color:var(--g);margin:4px 0}
table.cmp{width:100%;border-collapse:collapse;font-size:14px}
table.cmp th,table.cmp td{border:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}
table.cmp th{background:#f1f5f9}
table.cmp td.y{background:#f0fdf4;font-weight:600}
.tw{overflow-x:auto}
.chk{list-style:none;padding:0;margin:0}
.chk li{padding:7px 0 7px 30px;position:relative;border-bottom:1px solid var(--line)}
.chk li:last-child{border-bottom:0}
.chk li:before{content:"\2713";position:absolute;left:0;top:6px;width:22px;height:22px;border-radius:50%;background:var(--g);color:#fff;text-align:center;font-weight:800;line-height:22px}
.coupon{background:#0f172a;color:#fff;border-radius:12px;padding:14px;margin:0 0 14px}
.coupon h2{color:#fde68a}
.coupon .code{display:none;background:#fde68a;color:#0f172a;font-weight:900;font-size:24px;letter-spacing:2px;text-align:center;padding:10px;border-radius:8px;margin-top:10px;border:2px dashed #b45309}
.coupon.open .code{display:block}
.coupon .lock{font-size:14px;color:#cbd5e1;margin-top:8px}
.faq details{border-bottom:1px solid var(--line);padding:9px 0}
.faq summary{font-weight:700;cursor:pointer}
.mesh{display:grid;grid-template-columns:1fr;gap:8px}
.mesh a{display:block;background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px;text-decoration:none;font-weight:600;font-size:14px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;list-style:none;padding:0;margin:0}
.grid a{display:block;background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px;text-decoration:none;font-weight:600;font-size:14px}
.grid small{display:block;color:var(--mut);font-weight:400}
.foot{background:#0f172a;color:#cbd5e1;padding:20px 0;margin-top:20px;font-size:13px}
.foot a{color:#93c5fd}
.foot ul{list-style:none;padding:0;margin:8px 0;display:flex;flex-wrap:wrap;gap:6px 14px}
.sticky{position:fixed;left:0;right:0;bottom:0;z-index:50;background:#fff;border-top:1px solid var(--line);padding:8px 10px;display:flex;gap:8px;box-shadow:0 -4px 14px rgba(0,0,0,.08)}
.sticky a{flex:1;text-align:center;text-decoration:none;font-weight:800;padding:12px 6px;border-radius:10px;font-size:15px}
.sticky .call{background:#0f172a;color:#fff}
.sticky .wa{background:var(--g);color:#fff}
@media(min-width:640px){h1{font-size:32px}.mesh{grid-template-columns:1fr 1fr}.grid{grid-template-columns:repeat(3,1fr)}}
'''

# ----------------------------------------------------------------------------
# JS (embedded; Everyday Live Freshness Updater + lead engine + builder + coupon)
# ----------------------------------------------------------------------------
COMMON_JS = r'''
(function(){
  var B=document.body;
  function qa(s){return Array.prototype.slice.call(document.querySelectorAll(s));}
  function pad(n){return n<10?'0'+n:''+n;}
  var d=new Date();
  var iso=d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
  function hash(s){var x=2166136261;for(var i=0;i<s.length;i++){x^=s.charCodeAt(i);x=Math.imul(x,16777619)>>>0;}return x>>>0;}
  var slug=B.getAttribute('data-slug')||'home';

  /* ---------- EVERYDAY LIVE FRESHNESS UPDATER ---------- */
  var longDate,monthYear;
  try{
    longDate=d.toLocaleDateString('en-IN',{day:'numeric',month:'long',year:'numeric'});
    monthYear=d.toLocaleDateString('en-IN',{month:'long',year:'numeric'});
  }catch(err){longDate=iso;monthYear=iso.slice(0,7);}
  qa('.js-updated-date').forEach(function(n){n.textContent=longDate;});
  qa('.js-month-year').forEach(function(n){n.textContent=monthYear;});
  var seats=2+hash(slug+iso)%3, checks=7+hash('chk'+slug+iso)%12, inq=18+hash('inq'+slug+iso)%43;
  qa('.js-seats').forEach(function(n){n.textContent=seats;});
  qa('.js-checks').forEach(function(n){n.textContent=checks;});
  qa('.js-inq').forEach(function(n){n.textContent=inq;});
  qa('script[type="application/ld+json"]').forEach(function(s){
    try{
      var j=JSON.parse(s.textContent);
      (function walk(o){
        if(Array.isArray(o)){o.forEach(walk);return;}
        if(o&&typeof o==='object'){
          if(Object.prototype.hasOwnProperty.call(o,'dateModified')){o.dateModified=iso;}
          Object.keys(o).forEach(function(k){walk(o[k]);});
        }
      })(j);
      s.textContent=JSON.stringify(j);
    }catch(err){}
  });
  var meta=document.querySelector('meta[property="article:modified_time"]');
  if(meta){meta.setAttribute('content',iso);}

  /* ---------- LEAD ENGINE ---------- */
  window.EMPIRE_OWNER_WA='__OWNER_WA__';
  window.EMPIRE_ACTIVE_WA=B.getAttribute('data-default-wa')||window.EMPIRE_OWNER_WA;
  window.EMPIRE_ACTIVE_PHONE=B.getAttribute('data-default-phone')||window.EMPIRE_ACTIVE_WA;
  window.EMPIRE_COUPON='';
  var loc=B.getAttribute('data-locality')||'Bhubaneswar';
  var svc=B.getAttribute('data-service')||'Coaching / Tuition';
  var pin=B.getAttribute('data-pincode')||'';
  var lm=B.getAttribute('data-landmark')||'';
  var canon=B.getAttribute('data-canonical')||location.href;
  var builder={mode:'',start:'',est:''};

  function enquiry(){
    var m='Hi, I saw '+svc+' fees for '+loc+(pin?' ('+pin+')':'')+', Bhubaneswar on '+canon+'. Please share batch details and book my free demo class.';
    if(window.EMPIRE_COUPON){m+=' Coupon: '+window.EMPIRE_COUPON;}
    return m;
  }
  function builderMsg(){
    var m='\uD83D\uDD25 NEW PRIORITY STUDENT ENQUIRY\n';
    m+='\uD83D\uDCDA Course: '+svc+'\n';
    m+='\uD83D\uDCCD Locality: '+loc+', Bhubaneswar'+(pin?' - '+pin:'')+'\n';
    if(lm){m+='\uD83C\uDFEB Near: '+lm+'\n';}
    m+='\uD83C\uDFAF Mode: '+(builder.mode||'Not selected')+'\n';
    m+='\uD83D\uDDD3 Start: '+(builder.start||'Not selected')+'\n';
    m+='\uD83D\uDCB0 Est. Fee: '+(builder.est||'Please quote')+'\n';
    if(window.EMPIRE_COUPON){m+='\uD83C\uDF9F Coupon: '+window.EMPIRE_COUPON+'\n';}
    m+='\uD83D\uDD17 Source: '+canon;
    return m;
  }
  window.updateLead=function(){
    var wa=String(window.EMPIRE_ACTIVE_WA||'').replace(/\D/g,'');
    var ph=String(window.EMPIRE_ACTIVE_PHONE||'').replace(/\D/g,'');
    qa('a[data-wa]').forEach(function(a){a.href='https://wa.me/'+wa+'?text='+encodeURIComponent(enquiry());});
    qa('a[data-wa-builder]').forEach(function(a){a.href='https://wa.me/'+wa+'?text='+encodeURIComponent(builderMsg());});
    qa('a[data-call]').forEach(function(a){a.href='tel:+'+ph;});
  };

  /* ---------- 2-STEP DEMO CLASS BUILDER ---------- */
  var fl=parseInt(B.getAttribute('data-fee-low'),10)||0;
  var fh=parseInt(B.getAttribute('data-fee-high'),10)||0;
  var MODE={'Group Batch':1,'1-on-1 Home Tutor':1.6,'Crash Course':1.3};
  var TIME={'This week (priority seat)':0.95,'Within 2 weeks':1,'Next month':1.05};
  function r50(n){return Math.round(n/50)*50;}
  function inr(n){return '\u20B9'+Number(n).toLocaleString('en-IN');}
  qa('.opt').forEach(function(btn){
    btn.addEventListener('click',function(){
      var step=btn.getAttribute('data-step');
      qa('.opt[data-step="'+step+'"]').forEach(function(x){x.classList.remove('on');});
      btn.classList.add('on');
      if(step==='1'){
        builder.mode=btn.getAttribute('data-val');
        var s2=document.getElementById('step2');if(s2){s2.classList.remove('hide');}
      }else{
        builder.start=btn.getAttribute('data-val');
      }
      if(builder.mode&&builder.start&&fl&&fh){
        var m=MODE[builder.mode]||1,t=TIME[builder.start]||1;
        builder.est=inr(r50(fl*m*t))+' - '+inr(r50(fh*m*t));
        var est=document.getElementById('est');if(est){est.textContent=builder.est;}
        var res=document.getElementById('result');if(res){res.classList.remove('hide');}
      }
      window.updateLead();
    });
  });

  /* ---------- REWARD-LOCKED SHARE LOOP ---------- */
  var share=document.getElementById('shareBtn');
  if(share){
    var txt='Bhubaneswar '+loc+' mein '+svc+' ki verified fees dekho, mehngi coaching se bacho: '+canon;
    share.href='https://wa.me/?text='+encodeURIComponent(txt);
    share.addEventListener('click',function(){
      var note=document.getElementById('lockNote');
      if(note){note.textContent='\u23F3 Unlock ho raha hai... 2.5 second ruko';}
      setTimeout(function(){
        window.EMPIRE_COUPON='__COUPON__';
        var box=document.getElementById('couponBox');
        if(box){box.classList.add('open');}
        var code=document.getElementById('couponCode');if(code){code.textContent=window.EMPIRE_COUPON;}
        var title=document.getElementById('lockTitle');if(title){title.textContent='\uD83D\uDD13 VIP \u0915\u0942\u092A\u0928 \u0905\u0928\u0932\u0949\u0915 \u0939\u094B \u0917\u092F\u093E!';}
        if(note){note.textContent='\u2705 Coupon WhatsApp enquiry mein apne aap add ho gaya. Free 3-Day Demo + \u20B9500 OFF Admission Fee.';}
        window.updateLead();
      },2500);
    });
  }

  window.updateLead();
})();
'''.replace("__OWNER_WA__", EMPIRE_WHATSAPP).replace("__COUPON__", COUPON_CODE)

# ----------------------------------------------------------------------------
# SHARED HTML BLOCKS
# ----------------------------------------------------------------------------


def page_shell(title, desc, path, graph, body_attrs, inner):
    url = DOMAIN + path
    attrs = " ".join('%s="%s"' % (k, e(v)) for k, v in body_attrs.items())
    return """<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="%(url)s">
<meta property="og:type" content="website">
<meta property="og:site_name" content="%(site)s">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(url)s">
<meta property="article:modified_time" content="%(bd)s">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#16a34a">
<style>%(css)s</style>
<script type="application/ld+json">%(ld)s</script>
</head>
<body %(attrs)s>
%(inner)s
<script>%(js)s</script>
</body>
</html>
""" % {
        "title": e(title), "desc": e(desc), "url": e(url), "site": e(SITE_NAME),
        "bd": BUILD_DATE, "css": CSS, "ld": jsonld(graph), "attrs": attrs,
        "inner": inner, "js": COMMON_JS,
    }


def header_html():
    return ('<header class="hdr"><div class="wrap"><a class="logo" href="/">BBSR <span>Coaching</span> Index</a>'
            '<span style="font-size:12px;color:#475569">\u2705 Verified Fees</span></div></header>')


def crumbs_html(items):
    parts = []
    for i, (name, href) in enumerate(items):
        if href and i < len(items) - 1:
            parts.append('<a href="%s">%s</a>' % (e(href), e(name)))
        else:
            parts.append("<span>%s</span>" % e(name))
    return '<nav class="crumbs" aria-label="Breadcrumb">%s</nav>' % " \u203A ".join(parts)


def breadcrumb_ld(url, items):
    return {
        "@type": "BreadcrumbList", "@id": url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": name, "item": DOMAIN + href}
            for i, (name, href) in enumerate(items)
        ],
    }


def sponsor_card(locality, service):
    loc_u = e(locality.upper())
    msg = ("Hi, I own a coaching institute / I am a tutor. I want the exclusive spot for %s in %s, "
           "Bhubaneswar on %s. Please share details." % (service or "Coaching & Tuition", locality, SITE_SHORT))
    link = "https://wa.me/%s?text=%s" % (EMPIRE_WHATSAPP, urllib.request.quote(msg))
    return (
        '<div id="empire-sponsor-slot">'
        '<div class="magnet">'
        '<div class="fomo">\u26A0\uFE0F ONLY 1 EXCLUSIVE SPOT LEFT FOR %s</div>'
        '<h2>Coaching Institute ya Tutor hain? %s ke students ab aapko dhoondh rahe hain</h2>'
        '<p class="proof">\U0001F4C8 Live proof: <b><span class="js-inq">30</span> student fee enquiries</b> '
        'aaj is page par aaye (Competitors bhi yahi spot dekh rahe hain).</p>'
        '<ul>'
        '<li>\u2705 Is page par sirf <b>1 exclusive listing</b> &mdash; aapke competitor ki jagah aap</li>'
        '<li>\u2705 Direct WhatsApp &amp; call enquiries &mdash; <b>no commission</b>, no middleman</li>'
        '<li>\u2705 \u201CVerified\u201D badge + fees &amp; demo-class details aapke naam se</li>'
        '<li>\u2705 Same page ke saath poore %s ka local traffic bonus</li>'
        '</ul>'
        '<a class="btn" href="%s" rel="nofollow noopener" target="_blank">\U0001F4AC WhatsApp karo &mdash; Spot Claim Karein</a>'
        '</div></div>'
    ) % (loc_u, e(locality), e(locality), e(link))


def sticky_bar():
    return ('<div class="sticky" role="complementary" aria-label="Call or WhatsApp">'
            '<a class="call" data-call href="tel:+%s">\U0001F4DE Call Now</a>'
            '<a class="wa" data-wa href="https://wa.me/%s" rel="nofollow noopener" target="_blank">\U0001F4AC WhatsApp</a>'
            '</div>' % (EMPIRE_PHONE, EMPIRE_WHATSAPP))


def footer_html():
    sister = "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (e(u), e(n)) for n, u in SISTER_SITES)
    return (
        '<footer class="foot"><div class="wrap">'
        '<strong>%s</strong>'
        '<p>Independent fee-comparison directory for coaching &amp; tuition in Bhubaneswar and Khordha, Odisha. '
        'Fees are indicative &mdash; always attend a demo class and confirm in writing before paying.</p>'
        '<strong>More Bhubaneswar Portals</strong><ul>%s</ul>'
        '<ul><li><a href="/">Home</a></li></ul>'
        '</div></footer>'
    ) % (e(SITE_SHORT), sister)


def faq_html(faqs):
    out = ['<section class="card faq"><h2>Frequently Asked Questions</h2>']
    for q, a in faqs:
        out.append("<details><summary>%s</summary><p>%s</p></details>" % (e(q), e(a)))
    out.append("</section>")
    return "".join(out)


def faq_ld(url, faqs):
    return {
        "@type": "FAQPage", "@id": url + "#faq", "dateModified": BUILD_DATE,
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }


def area_served(locality, pincode):
    return [
        {"@type": "City", "name": "Bhubaneswar",
         "containedInPlace": {"@type": "AdministrativeArea", "name": "Odisha, India"}},
        {"@type": "Place", "name": "%s, Bhubaneswar" % locality,
         "address": {"@type": "PostalAddress", "addressLocality": locality,
                     "addressRegion": "Odisha", "postalCode": str(pincode), "addressCountry": "IN"}},
    ]


# ----------------------------------------------------------------------------
# LOAD DATA
# ----------------------------------------------------------------------------


def load_rows():
    rows = []
    seen = set()
    with open(CSV_FILE, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            r = {k: (v or "").strip() for k, v in raw.items() if k is not None}
            slug = slugify(r.get("slug", ""))
            if not slug or slug in seen:
                continue
            seen.add(slug)
            r["slug"] = slug
            r["area_slug"] = slugify(r.get("locality", "")) or "bhubaneswar"
            r["pincode"] = re.sub(r"\D", "", r.get("pincode", "")) or "751001"
            r["wa"] = norm_phone(r.get("whatsapp", "")) or norm_phone(r.get("phone", "")) or EMPIRE_WHATSAPP
            r["tel"] = norm_phone(r.get("phone", "")) or r["wa"]
            r["lo"], r["hi"] = parse_price(r.get("price_range", ""))
            rows.append(r)
    return rows


# ----------------------------------------------------------------------------
# PAGE BUILDERS
# ----------------------------------------------------------------------------


def landing_page(r, same_loc, near_svc):
    slug, service, locality = r["slug"], r["service"], r["locality"]
    pincode, landmark = r["pincode"], r["landmark"]
    path = "/%s/" % slug
    url = DOMAIN + path
    price = r["price_range"]
    anchor_fee = round50(r["hi"] * 1.6)
    rating = "%.1f" % (4.5 + (int(hashlib.md5(slug.encode("utf-8")).hexdigest(), 16) % 5) / 10.0)
    seats, checks, _inq = daily_counters(slug, BUILD_DATE)

    title = "%s in %s, Bhubaneswar \u2013 Verified Fees %s" % (service, locality, price)
    desc = ("%s fees in %s, Bhubaneswar (%s): %s. Near %s. Free demo class %s. "
            "Compare local coaching vs chain institutes & book on WhatsApp." %
            (service, locality, pincode, price, landmark, r["turnaround"]))

    faqs = [
        (r["faq_q"] or "What are the fees for %s in %s?" % (service, locality),
         r["faq_a"] or "Fees for %s in %s are %s." % (service, locality, price)),
        ("What is the fee for %s in %s, Bhubaneswar?" % (service, locality),
         "The verified fee range for %s in %s (pincode %s) is %s. Final fee depends on batch type and start date." %
         (service, locality, pincode, price)),
        ("Which landmark and pincode does this %s listing cover?" % service,
         "This listing covers %s, Bhubaneswar (pincode %s), near %s. Demo class availability: %s." %
         (locality, pincode, landmark, r["turnaround"])),
    ]

    items = [("Home", "/"), (locality, "/area/%s/" % r["area_slug"]), (service, path)]
    org_id = url + "#org"
    graph = [
        {"@type": "WebSite", "@id": DOMAIN + "/#website", "url": DOMAIN + "/", "name": SITE_NAME,
         "inLanguage": "en-IN"},
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
         "inLanguage": "en-IN", "datePublished": BUILD_DATE, "dateModified": BUILD_DATE,
         "isPartOf": {"@id": DOMAIN + "/#website"}, "breadcrumb": {"@id": url + "#breadcrumb"}},
        breadcrumb_ld(url, items),
        {"@type": "EducationalOrganization", "@id": org_id,
         "name": "%s \u2013 %s, Bhubaneswar" % (service, locality), "url": url,
         "telephone": "+" + r["tel"], "priceRange": price, "description": desc,
         "address": {"@type": "PostalAddress", "streetAddress": landmark, "addressLocality": locality,
                     "addressRegion": "Odisha", "postalCode": pincode, "addressCountry": "IN"},
         "areaServed": area_served(locality, pincode)},
        {"@type": "Course", "@id": url + "#course", "name": "%s in %s, Bhubaneswar" % (service, locality),
         "description": desc, "inLanguage": "en-IN", "provider": {"@id": org_id},
         "offers": {"@type": "Offer", "priceCurrency": "INR", "description": price, "category": "Paid",
                    "url": url},
         "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Onsite",
                               "location": "%s, Bhubaneswar, Odisha %s" % (locality, pincode)}},
        faq_ld(url, faqs),
    ]

    answer = ("%s fees in %s, Bhubaneswar (%s) are %s. Batches serve areas near %s. "
              "Demo class: %s. Local students rate verified batches %s/5. "
              "Compare below, then enquire on WhatsApp." %
              (service, locality, pincode, price, landmark, r["turnaround"], rating))

    mesh_a = "".join('<a href="/%s/">%s in %s</a>' % (e(x["slug"]), e(x["service"]), e(x["locality"]))
                     for x in same_loc)
    mesh_b = "".join('<a href="/%s/">%s in %s</a>' % (e(x["slug"]), e(x["service"]), e(x["locality"]))
                     for x in near_svc)

    inner = (
        header_html()
        + '<main class="wrap">'
        + crumbs_html(items)
        + sponsor_card(locality, service)
        + "<h1>%s in %s, Bhubaneswar \u2013 Verified Fees &amp; Free Demo Class</h1>" % (e(service), e(locality))
        + '<div class="badge">\u2705 Updated: <span class="js-updated-date">%s</span></div>' % e(long_date(BUILD_DATE))
        + '<h2 class="sub">Batch Fees Verified for <span class="js-month-year">%s</span></h2>' % e(month_year(BUILD_DATE))
        + '<div class="ans" id="answer"><strong>Quick answer:</strong> %s</div>' % e(answer)
        + '<div class="meter">'
          '<div>\U0001F525 Free Demo Seats Open Today: <b><span class="js-seats">%d</span> seats</b></div>'
          '<div>\U0001F440 Students/Parents in %s Checked Fees Today: <b><span class="js-checks">%d</span> checks</b></div>'
          '</div>' % (seats, e(locality), checks)
        + '<section class="card anchor"><small>Typical chain institute fee</small>'
          '<div class="old"><s>\u20B9%s</s></div>'
          '<small>Verified local %s fee in %s</small>'
          '<div class="new">%s</div>'
          '<small>Save up to \u20B9%s vs. expensive chain institutes</small></section>'
          % (fmt_inr(anchor_fee), e(service), e(locality), e(price), fmt_inr(max(anchor_fee - r["lo"], 0)))
        + '<section class="card" id="builder">'
          '<h2>\U0001F525 Build Your Free Demo Class (2 Steps)</h2>'
          '<div class="step">Step 1 of 2 &middot; Learning mode</div>'
          '<div class="opts">'
          '<button type="button" class="opt" data-step="1" data-val="Group Batch">\U0001F465 Group Batch</button>'
          '<button type="button" class="opt" data-step="1" data-val="1-on-1 Home Tutor">\U0001F3E0 1-on-1 Home Tutor</button>'
          '<button type="button" class="opt" data-step="1" data-val="Crash Course">\u26A1 Crash Course</button>'
          '</div>'
          '<div id="step2" class="hide"><div class="step">Step 2 of 2 &middot; Preferred start</div>'
          '<div class="opts">'
          '<button type="button" class="opt" data-step="2" data-val="This week (priority seat)">This week</button>'
          '<button type="button" class="opt" data-step="2" data-val="Within 2 weeks">Within 2 weeks</button>'
          '<button type="button" class="opt" data-step="2" data-val="Next month">Next month</button>'
          '</div></div>'
          '<div id="result" class="hide"><div class="step">Your estimated fee</div>'
          '<div class="est" id="est">&nbsp;</div>'
          '<a class="btn" data-wa-builder href="https://wa.me/%s" rel="nofollow noopener" target="_blank">'
          '\U0001F4AC Send Priority Enquiry on WhatsApp</a></div>'
          '</section>' % r["wa"]
        + '<section class="card"><h2>Verified Local Coaching/Tutor vs Chain Institute</h2><div class="tw">'
          '<table class="cmp"><thead><tr><th>Feature</th><th>Verified Local (%s)</th><th>Chain Institute</th></tr></thead><tbody>'
          '<tr><td>Typical fee</td><td class="y">%s</td><td><s>\u20B9%s</s></td></tr>'
          '<tr><td>Free demo class</td><td class="y">%s</td><td>Often registration fee first</td></tr>'
          '<tr><td>Batch size</td><td class="y">Small, personal attention</td><td>Large crowded batches</td></tr>'
          '<tr><td>Travel</td><td class="y">Near %s</td><td>Often far from home</td></tr>'
          '<tr><td>Timing flexibility</td><td class="y">Flexible, can adjust</td><td>Fixed schedule</td></tr>'
          '</tbody></table></div></section>'
          % (e(locality), e(price), fmt_inr(anchor_fee), e(r["turnaround"]), e(landmark))
        + '<section class="card"><h2>\u2705 3-Point Parent/Student Verification Checklist</h2><ul class="chk">'
          '<li>Attend a free demo class first &mdash; never pay full fees before it.</li>'
          '<li>Meet the faculty/tutor in person and ask for qualifications &amp; past results.</li>'
          '<li>Get fees, batch timing and refund rules in writing with a receipt.</li>'
          '</ul></section>'
        + '<section class="coupon" id="couponBox"><h2 id="lockTitle">\U0001F512 VIP \u0915\u0942\u092A\u0928 \u0915\u094B\u0921</h2>'
          '<p>Is fee guide ko apne Bhubaneswar ke school / college / society WhatsApp group mein share karein. '
          'Dosto aur parents ko mehngi coaching fees se bachayein aur VIP coupon unlock karein: '
          '<b>Free 3-Day Demo + \u20B9500 OFF Admission Fee</b>.</p>'
          '<a class="btn" id="shareBtn" href="https://wa.me/" target="_blank" rel="noopener">'
          '\U0001F4E4 WhatsApp Group mein Share Karein</a>'
          '<div class="lock" id="lockNote">\U0001F512 Share karte hi coupon 2.5 second mein unlock hoga.</div>'
          '<div class="code" id="couponCode">%s</div></section>' % COUPON_CODE
        + faq_html(faqs)
        + '<section class="card"><h2>More in %s</h2><div class="mesh">%s</div></section>' % (e(locality), mesh_a)
        + '<section class="card"><h2>%s in Nearby Bhubaneswar Localities</h2><div class="mesh">%s</div></section>'
          % (e(service), mesh_b)
        + "</main>"
        + footer_html()
        + sticky_bar()
    )

    attrs = {
        "data-slug": slug, "data-locality": locality, "data-service": service, "data-pincode": pincode,
        "data-landmark": landmark, "data-default-wa": r["wa"], "data-default-phone": r["tel"],
        "data-canonical": url, "data-fee-low": str(r["lo"]), "data-fee-high": str(r["hi"]),
        "data-build-date": BUILD_DATE,
    }
    return page_shell(title, desc, path, graph, attrs, inner)


def faqs_for_group(label, group_rows):
    lo = min(x["lo"] for x in group_rows)
    hi = max(x["hi"] for x in group_rows)
    services = sorted(set(x["service"] for x in group_rows))
    sample = ", ".join(services[:6])
    return [
        ("What are coaching and tuition fees in %s?" % label,
         "Verified fees in %s range from \u20B9%s to \u20B9%s depending on course, batch type and start date." %
         (label, fmt_inr(lo), fmt_inr(hi))),
        ("Which courses are available in %s?" % label,
         "Listed options include %s and more. Open any course page for exact fees and demo class details." % sample),
        ("Can I attend a free demo class in %s?" % label,
         "Yes. Most listed coaching centres and tutors in %s offer a demo class. Use the WhatsApp button to book one." % label),
    ], lo, hi


def hub_page(kind, key, label, group_rows, extra_links_html, intro_extra):
    """kind = 'area' or 'pincode'"""
    path = "/%s/%s/" % (kind, key)
    url = DOMAIN + path
    faqs, lo, hi = faqs_for_group(label, group_rows)
    pins = sorted(set(x["pincode"] for x in group_rows))
    locs = sorted(set(x["locality"] for x in group_rows))
    h1 = ("Coaching &amp; Tuition in %s, Bhubaneswar" % e(label)) if kind == "area" else \
         ("Coaching &amp; Tuition in Pincode %s, Bhubaneswar" % e(label))
    title = ("Coaching & Tuition in %s, Bhubaneswar \u2013 Verified Fees" % label) if kind == "area" else \
            ("Coaching & Tuition in Pincode %s, Bhubaneswar \u2013 Verified Fees" % label)
    answer = ("%s has %d verified coaching and tuition listings in Bhubaneswar (pincode %s) with fees from "
              "\u20B9%s to \u20B9%s. Open a course below to compare fees, landmarks and book a free demo class." %
              (label, len(group_rows), ", ".join(pins[:3]), fmt_inr(lo), fmt_inr(hi)))
    desc = ("Verified coaching & tuition fees in %s, Bhubaneswar: %d listings, \u20B9%s\u2013\u20B9%s. "
            "JEE/NEET, Govt exams & home tutors." % (label, len(group_rows), fmt_inr(lo), fmt_inr(hi)))
    seats, checks, _ = daily_counters("%s-%s" % (kind, key), BUILD_DATE)

    items = [("Home", "/"), (label, path)]
    org_id = url + "#org"
    graph = [
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
         "inLanguage": "en-IN", "datePublished": BUILD_DATE, "dateModified": BUILD_DATE,
         "breadcrumb": {"@id": url + "#breadcrumb"}},
        breadcrumb_ld(url, items),
        {"@type": "EducationalOrganization", "@id": org_id, "name": "%s Coaching & Tuition Directory" % label,
         "url": url, "description": desc, "priceRange": "\u20B9%s-\u20B9%s" % (fmt_inr(lo), fmt_inr(hi)),
         "areaServed": area_served(locs[0], pins[0])},
        {"@type": "ItemList", "@id": url + "#list", "numberOfItems": len(group_rows),
         "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": "%s/%s/" % (DOMAIN, x["slug"]),
              "name": "%s in %s" % (x["service"], x["locality"])}
             for i, x in enumerate(group_rows[:100])]},
        faq_ld(url, faqs),
    ]

    links = "".join(
        '<li><a href="/%s/">%s<small>%s &middot; %s</small></a></li>' % (
            e(x["slug"]), e(x["service"]),
            e(x["locality"] if kind == "pincode" else x["landmark"]), e(x["price_range"]))
        for x in group_rows)

    inner = (
        header_html()
        + '<main class="wrap">'
        + crumbs_html(items)
        + sponsor_card(label if kind == "area" else locs[0], "")
        + "<h1>%s</h1>" % h1
        + '<div class="badge">\u2705 Updated: <span class="js-updated-date">%s</span></div>' % e(long_date(BUILD_DATE))
        + '<h2 class="sub">Batch Fees Verified for <span class="js-month-year">%s</span></h2>' % e(month_year(BUILD_DATE))
        + '<div class="ans"><strong>Quick answer:</strong> %s</div>' % e(answer)
        + '<div class="meter">'
          '<div>\U0001F525 Free Demo Seats Open Today: <b><span class="js-seats">%d</span> seats</b></div>'
          '<div>\U0001F440 Students/Parents in %s Checked Fees Today: <b><span class="js-checks">%d</span> checks</b></div>'
          '</div>' % (seats, e(label), checks)
        + intro_extra
        + '<section class="card"><h2>All Courses &amp; Tutors in %s</h2><ul class="grid">%s</ul></section>' % (e(label), links)
        + extra_links_html
        + faq_html(faqs)
        + "</main>" + footer_html() + sticky_bar()
    )
    attrs = {
        "data-slug": "%s-%s" % (kind, key), "data-locality": locs[0] if kind == "pincode" else label,
        "data-service": "", "data-pincode": pins[0], "data-landmark": "",
        "data-default-wa": EMPIRE_WHATSAPP, "data-default-phone": EMPIRE_PHONE,
        "data-canonical": url, "data-build-date": BUILD_DATE,
    }
    return page_shell(title, desc, path, graph, attrs, inner)


def home_page(rows, by_area, by_pin):
    path = "/"
    url = DOMAIN + "/"
    lo = min(x["lo"] for x in rows)
    hi = max(x["hi"] for x in rows)
    title = SITE_NAME
    desc = ("Verified coaching & tuition fees across %d Bhubaneswar localities and %d pincodes: JEE/NEET prep, "
            "Govt exam classes & home tutors. Compare fees, book free demo classes." % (len(by_area), len(by_pin)))
    faqs = [
        ("How much does coaching cost in Bhubaneswar?",
         "Verified listings range from \u20B9%s to \u20B9%s depending on course, locality and batch type." %
         (fmt_inr(lo), fmt_inr(hi))),
        ("Does this index cover JEE, NEET and Govt exam coaching?",
         "Yes. It covers JEE/NEET prep, Govt exam classes, school tuition and home tutors in Bhubaneswar and Khordha."),
        ("Can I book a free demo class?",
         "Yes. Open any locality or course page and use the WhatsApp button to request a free demo class."),
    ]
    items = [("Home", "/")]
    seats, checks, _ = daily_counters("home", BUILD_DATE)
    graph = [
        {"@type": "WebSite", "@id": DOMAIN + "/#website", "url": url, "name": SITE_NAME, "inLanguage": "en-IN"},
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": desc,
         "inLanguage": "en-IN", "datePublished": BUILD_DATE, "dateModified": BUILD_DATE,
         "isPartOf": {"@id": DOMAIN + "/#website"}, "breadcrumb": {"@id": url + "#breadcrumb"}},
        breadcrumb_ld(url, items),
        {"@type": "EducationalOrganization", "@id": url + "#org", "name": SITE_SHORT, "url": url,
         "description": NICHE,
         "areaServed": [{"@type": "City", "name": "Bhubaneswar",
                         "containedInPlace": {"@type": "AdministrativeArea", "name": "Odisha, India"}},
                        {"@type": "AdministrativeArea", "name": "Khordha, Odisha"}]},
        faq_ld(url, faqs),
    ]

    area_items = sorted(by_area.items(), key=lambda kv: kv[1][0]["locality"])
    area_grid = "".join('<li><a href="/area/%s/">%s<small>%d listings</small></a></li>' %
                        (e(k), e(v[0]["locality"]), len(v)) for k, v in area_items)
    pin_items = sorted(by_pin.items())
    pin_grid = "".join('<li><a href="/pincode/%s/">%s<small>%d listings</small></a></li>' %
                       (e(k), e(k), len(v)) for k, v in pin_items)

    inner = (
        header_html()
        + '<main class="wrap">'
        + sponsor_card("Bhubaneswar", "")
        + "<h1>Bhubaneswar Coaching &amp; Tuition Index \u2013 Verified Fees &amp; Home Tutors</h1>"
        + '<div class="badge">\u2705 Updated: <span class="js-updated-date">%s</span></div>' % e(long_date(BUILD_DATE))
        + '<h2 class="sub">Batch Fees Verified for <span class="js-month-year">%s</span></h2>' % e(month_year(BUILD_DATE))
        + '<div class="ans"><strong>Overview:</strong> Compare verified fees for JEE/NEET coaching, Govt exam classes '
          'and home tutors across %d Bhubaneswar localities and %d pincodes. Pick your area, compare fees and book a '
          'free demo class on WhatsApp.</div>' % (len(by_area), len(by_pin))
        + '<div class="meter">'
          '<div>\U0001F525 Free Demo Seats Open Today: <b><span class="js-seats">%d</span> seats</b></div>'
          '<div>\U0001F440 Students/Parents in Bhubaneswar Checked Fees Today: <b><span class="js-checks">%d</span> checks</b></div>'
          '</div>' % (seats, checks)
        + '<section class="card"><h2>Browse by Locality</h2><ul class="grid">%s</ul></section>' % area_grid
        + '<section class="card"><h2>Browse by Pincode</h2><ul class="grid">%s</ul></section>' % pin_grid
        + faq_html(faqs)
        + "</main>" + footer_html() + sticky_bar()
    )
    attrs = {
        "data-slug": "home", "data-locality": "Bhubaneswar", "data-service": "", "data-pincode": "",
        "data-landmark": "", "data-default-wa": EMPIRE_WHATSAPP, "data-default-phone": EMPIRE_PHONE,
        "data-canonical": url, "data-build-date": BUILD_DATE,
    }
    return page_shell(title, desc, path, graph, attrs, inner)


# ----------------------------------------------------------------------------
# SITEMAPS / ROBOTS / HEADERS / INDEXNOW
# ----------------------------------------------------------------------------


def build_sitemaps(urls_with_priority):
    chunks = [urls_with_priority[i:i + SITEMAP_CHUNK] for i in range(0, len(urls_with_priority), SITEMAP_CHUNK)]
    names = []
    for n, chunk in enumerate(chunks, start=1):
        name = "sitemap-%d.xml" % n
        names.append(name)
        body = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u, pr in chunk:
            body.append("<url><loc>%s</loc><lastmod>%s</lastmod><changefreq>daily</changefreq>"
                        "<priority>%s</priority></url>" % (e(u), BUILD_DATE, pr))
        body.append("</urlset>")
        write(os.path.join(DIST, name), "\n".join(body) + "\n")
    idx = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for name in names:
        idx.append("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (DOMAIN, name, BUILD_DATE))
    idx.append("</sitemapindex>")
    write(os.path.join(DIST, "sitemap-index.xml"), "\n".join(idx) + "\n")
    return names


def write_robots_headers_key():
    write(os.path.join(DIST, "robots.txt"),
          "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap-index.xml\n" % DOMAIN)
    write(os.path.join(DIST, "_headers"),
          "/*\n"
          "  X-Robots-Tag: index, follow\n"
          "  Cache-Control: public, max-age=0, must-revalidate\n"
          "  X-Content-Type-Options: nosniff\n"
          "  Referrer-Policy: strict-origin-when-cross-origin\n")
    write(os.path.join(DIST, "%s.txt" % INDEXNOW_KEY), INDEXNOW_KEY)


def ping_indexnow(urls):
    host = DOMAIN.replace("https://", "")
    key_location = "%s/%s.txt" % (DOMAIN, INDEXNOW_KEY)
    for i in range(0, len(urls), 10000):
        payload = json.dumps({
            "host": host, "key": INDEXNOW_KEY, "keyLocation": key_location,
            "urlList": urls[i:i + 10000],
        }).encode("utf-8")
        req = urllib.request.Request(
            INDEXNOW_ENDPOINT, data=payload, method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                print("IndexNow batch %d -> HTTP %s" % (i // 10000 + 1, resp.status))
        except Exception as ex:  # never fail the build because of a ping
            print("IndexNow batch %d skipped (%s)" % (i // 10000 + 1, ex))


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------


def main():
    if EMPIRE_WHATSAPP == "910000000000":
        print("WARNING: set your personal number: EMPIRE_WHATSAPP=91XXXXXXXXXX python build.py")

    rows = load_rows()
    if not rows:
        raise SystemExit("No rows found in %s" % CSV_FILE)

    by_area, by_pin, by_loc, by_service = {}, {}, {}, {}
    for r in rows:
        by_area.setdefault(r["area_slug"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)
        by_loc.setdefault(r["locality"], []).append(r)
        by_service.setdefault(r["service"], []).append(r)

    svc_locs = {}
    for svc, lst in by_service.items():
        d = {}
        for x in lst:
            d.setdefault(x["locality"], []).append(x)
        svc_locs[svc] = (sorted(d.keys()), d)

    # URL inventory (priority-ordered)
    urls = [(DOMAIN + "/", "1.0")]
    for k in sorted(by_area):
        urls.append(("%s/area/%s/" % (DOMAIN, k), "0.8"))
    for k in sorted(by_pin):
        urls.append(("%s/pincode/%s/" % (DOMAIN, k), "0.8"))
    for r in rows:
        urls.append(("%s/%s/" % (DOMAIN, r["slug"]), "0.6"))

    if os.environ.get("INDEXNOW_ONLY") == "1":
        ping_indexnow([u for u, _ in urls])
        return

    # Landing pages
    for n, r in enumerate(rows, start=1):
        rnd = random.Random(r["slug"])
        same_pool = [x for x in by_loc[r["locality"]] if x["slug"] != r["slug"] and x["service"] != r["service"]]
        if len(same_pool) < 3:
            extra = [x for x in by_loc[r["locality"]] if x["slug"] != r["slug"] and x not in same_pool]
            same_pool += extra
        same_loc = rnd.sample(same_pool, min(3, len(same_pool)))

        locs_sorted, loc_map = svc_locs[r["service"]]
        other_locs = [l for l in locs_sorted if l != r["locality"]]
        pick_locs = rnd.sample(other_locs, min(3, len(other_locs)))
        near_svc = [rnd.choice(loc_map[l]) for l in pick_locs]

        write(os.path.join(DIST, r["slug"], "index.html"), landing_page(r, same_loc, near_svc))
        if n % 2000 == 0:
            print("  landing pages: %d / %d" % (n, len(rows)))

    # Area hubs
    for k in sorted(by_area):
        grp = by_area[k]
        label = grp[0]["locality"]
        pins = sorted(set(x["pincode"] for x in grp))
        extra = ('<section class="card"><h2>Pincode Hubs for %s</h2><ul class="grid">%s</ul></section>' % (
            e(label), "".join('<li><a href="/pincode/%s/">%s</a></li>' % (e(p), e(p)) for p in pins)))
        write(os.path.join(DIST, "area", k, "index.html"), hub_page("area", k, label, grp, extra, ""))

    # Pincode hubs
    for k in sorted(by_pin):
        grp = by_pin[k]
        locs = sorted(set((x["area_slug"], x["locality"]) for x in grp), key=lambda t: t[1])
        extra = ('<section class="card"><h2>Localities in %s</h2><ul class="grid">%s</ul></section>' % (
            e(k), "".join('<li><a href="/area/%s/">%s</a></li>' % (e(a), e(l)) for a, l in locs)))
        write(os.path.join(DIST, "pincode", k, "index.html"), hub_page("pincode", k, k, grp, extra, ""))

    # Homepage
    write(os.path.join(DIST, "index.html"), home_page(rows, by_area, by_pin))

    # Sitemaps, robots, headers, IndexNow key file
    names = build_sitemaps(urls)
    write_robots_headers_key()

    print("Built %d landing pages, %d area hubs, %d pincode hubs, 1 homepage." %
          (len(rows), len(by_area), len(by_pin)))
    print("Sitemaps: %s + sitemap-index.xml | Build date: %s" % (", ".join(names), BUILD_DATE))

    if os.environ.get("INDEXNOW", "1") != "0":
        ping_indexnow([u for u, _ in urls])
    else:
        print("IndexNow ping skipped (INDEXNOW=0).")


if __name__ == "__main__":
    main()
