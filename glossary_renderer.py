"""Render source-backed, buyer-facing Medical Law Türkiye glossary pages."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from glossary_questions import QUESTIONS

SITE = "https://www.medicallawturkey.com"
UPDATED_ISO = "2026-11-19"
UPDATED_LABEL = "19 November 2026"

SOURCES = {
    "tbk": {
        "title": "Turkish Code of Obligations, Law No. 6098",
        "publisher": "Grand National Assembly of Türkiye",
        "url": "https://www.tbmm.gov.tr/Yasama/Kanun/f72877bd-e416-037b-e050-007f01005610",
    },
    "civil": {
        "title": "Turkish Civil Code, Law No. 4721",
        "publisher": "Grand National Assembly of Türkiye",
        "url": "https://www.tbmm.gov.tr/Yasama/Kanun/f72877bd-78c3-037b-e050-007f01005610",
    },
    "penal": {
        "title": "Turkish Penal Code, Law No. 5237",
        "publisher": "Grand National Assembly of Türkiye",
        "url": "https://www.tbmm.gov.tr/Yasama/Kanun/F72877BD-AA54-037B-E050-007F01005610",
    },
    "patient_rights": {
        "title": "Patient Rights Regulation",
        "publisher": "Republic of Türkiye Ministry of Health",
        "url": "https://www.saglik.gov.tr/TR-10461/hasta-haklari-yonetmeligi.html",
    },
    "consumer": {
        "title": "Consumer Protection Law No. 6502 and secondary legislation",
        "publisher": "Republic of Türkiye Ministry of Trade",
        "url": "https://ticaret.gov.tr/tuketici/mevzuat/6502-sayili-tuketicinin-korunmasi-mevzuati",
    },
    "mediation": {
        "title": "Mediation legislation and regulations",
        "publisher": "Republic of Türkiye Ministry of Justice",
        "url": "https://higm.adalet.gov.tr/Home/SayfaDetay/kanun",
    },
    "yargitay": {
        "title": "Official Court of Cassation decision search",
        "publisher": "Court of Cassation of Türkiye",
        "url": "https://karararama.yargitay.gov.tr/",
    },
    "atk": {
        "title": "Adli Tıp Kurumu official information",
        "publisher": "Forensic Medicine Institute",
        "url": "https://www.atk.gov.tr/",
    },
    "tourism": {
        "title": "International Health Tourism and Tourist Health Regulation (26 April 2025)",
        "publisher": "Republic of Türkiye Ministry of Health",
        "url": "https://shgmturizmdb.saglik.gov.tr/EN-108974/regulation-on-international-health-tourism-and-tourist-health.html",
    },
    "kvkk": {
        "title": "Personal Data Protection Law No. 6698",
        "publisher": "Personal Data Protection Authority",
        "url": "https://www.kvkk.gov.tr/Icerik/6649/Personal-Data-Protection-Law",
    },
    "ethics": {
        "title": "Rules of Medical Professional Ethics",
        "publisher": "Turkish Medical Association",
        "url": "https://www.ttb.org.tr/kutuphane/h_etikkural.pdf",
    },
    "device": {
        "title": "Medical device regulatory information",
        "publisher": "Turkish Medicines and Medical Devices Agency",
        "url": "https://www.titck.gov.tr/faaliyetalanlari/tibbicihaz",
    },
    "medicine": {
        "title": "Rational use of medicines",
        "publisher": "Turkish Medicines and Medical Devices Agency",
        "url": "https://akilciilac.titck.gov.tr/home/nedenakilcilackullanimi/",
    },
    "insurance": {
        "title": "Compulsory medical malpractice liability insurance general conditions",
        "publisher": "Insurance and Private Pension Regulation and Supervision Agency",
        "url": "https://www.seddk.gov.tr/tr/mevzuat/sigortacilik/genel-sartlar",
    },
    "sgk": {
        "title": "General Health Insurance official information",
        "publisher": "Social Security Institution",
        "url": "https://www.sgk.gov.tr/Content/Post/742c02df-68e1-422c-a387-fa2e4326b015/Genel-Saglik-Sigortasi-nedir-2023-01-25-11-25-46",
    },
}

CATEGORY_SOURCES = {
    "framework": ["patient_rights", "tbk", "consumer"],
    "liability": ["tbk", "yargitay", "patient_rights"],
    "consent": ["patient_rights", "ethics", "yargitay"],
    "procedure": ["mediation", "yargitay", "patient_rights"],
    "damages": ["tbk", "yargitay", "civil"],
    "clinical": ["patient_rights", "ethics", "yargitay"],
    "tourism": ["tourism", "consumer", "patient_rights"],
    "evidence": ["atk", "yargitay", "patient_rights"],
    "consumer": ["consumer", "mediation", "tbk"],
    "criminal": ["penal", "atk", "yargitay"],
    "product": ["device", "consumer", "tbk"],
    "insurance": ["insurance", "sgk", "tbk"],
    "contract": ["tbk", "consumer", "yargitay"],
    "rights": ["patient_rights", "kvkk", "ethics"],
    "data": ["kvkk", "patient_rights", "tourism"],
}

PATIENT_GUIDES = {
    "consent": ("patient-rights-and-informed-consent-in-turkey.html", "Consent forms and patient rights in Turkey"),
    "records": ("medical-records-request-turkey-international-patients.html", "Request your medical records from a Turkish clinic"),
    "claim": ("medical-malpractice-and-compensation-liability-in-turkey.html", "Understand the assessment of a medical malpractice claim"),
    "review": ("prepare-remote-legal-review-turkish-cosmetic-surgery-claim.html", "Prepare a legal review from abroad"),
    "expert": ("independent-medical-expert-review-cosmetic-surgery-turkey.html", "Prepare for an independent medical expert review"),
    "compensation": ("how-compensation-is-assessed-turkish-medical-malpractice.html", "How compensation is assessed in a Turkish medical claim"),
    "costs": ("corrective-treatment-costs-after-surgery-turkey.html", "Document the costs of corrective treatment at home"),
    "deadlines": ("medical-malpractice-claim-deadlines-turkey.html", "Check what can affect your medical claim deadline"),
    "power": ("power-of-attorney-medical-claim-turkey-abroad.html", "Arrange a power of attorney for a claim from abroad"),
    "promises": ("preserve-clinic-ads-promises-cosmetic-surgery-turkey.html", "Preserve clinic advertising and treatment promises"),
    "insurance": ("medical-complication-insurance-turkey-patient-guide.html", "Check insurance after a medical complication"),
    "complications": ("cosmetic-surgery-complications-turkey-legal-rights.html", "Organise the first steps after a cosmetic surgery concern"),
    "home_records": ("home-country-medical-records-turkish-malpractice-review.html", "Keep records of treatment received in your home country"),
}

CATEGORY_GUIDES = {
    "framework": ("claim", "consent"),
    "liability": ("claim", "expert"),
    "consent": ("consent", "records"),
    "procedure": ("deadlines", "power"),
    "damages": ("compensation", "costs"),
    "clinical": ("complications", "expert"),
    "tourism": ("records", "review"),
    "evidence": ("records", "expert"),
    "consumer": ("claim", "promises"),
    "criminal": ("expert", "records"),
    "product": ("claim", "records"),
    "insurance": ("insurance", "costs"),
    "contract": ("claim", "promises"),
    "rights": ("consent", "records"),
    "data": ("records", "home_records"),
}


def slugify(value: str) -> str:
    value = value.lower().replace("ı", "i")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def page_title(term: str) -> str:
    title = f"{term} in Turkish Medical Law | Medical Law Türkiye"
    if len(title) >= 70:
        return f"{term} | Medical Law Türkiye"
    return title


def related_title(slug: str, terms_by_slug: dict[str, dict]) -> str:
    return terms_by_slug.get(slug, {}).get("term", slug.replace("-", " ").title())


def source_markup(source_keys: list[str]) -> str:
    items = []
    for key in source_keys:
        source = SOURCES[key]
        items.append(
            f'<li><a href="{esc(source["url"])}" target="_blank" rel="noopener">'
            f'{esc(source["title"])}</a><span>{esc(source["publisher"])}</span></li>'
        )
    return "\n".join(items)


def evidence_markup(term: str, evidence: list[str]) -> str:
    return "\n".join(f"<li>{esc(item[0].upper() + item[1:])}</li>" for item in evidence)


def build_form(term: str) -> str:
    return f"""
        <details class="glossary-hero-form" aria-labelledby="heroFormTitle">
          <summary><h2 id="heroFormTitle">Request a confidential case review</h2></summary>
          <div class="glossary-form-content">
          <p>Tell us briefly what happened. Submitting this form does not create an attorney-client relationship.</p>
          <form class="custom-contact-form glossary-request-form" data-type="contact" action="https://api.web3forms.com/submit" method="POST">
            <p class="enquiry-data-note">Start with treatment location, approximate dates and a brief concern. Please do not include full medical records, intimate photographs or identity documents. Read the <a href="privacy-policy.html">Privacy Policy</a> and <a href="kvkk-gdpr-notice.html">personal-data notice</a> before sending.</p>
            <input type="hidden" name="access_key" value="0926a3cb-6d91-4e4d-85c6-1302d58548bf">
            <input type="hidden" name="procedure" value="Glossary enquiry: {esc(term)}">
            <div class="glossary-form-row">
              <div class="form-group"><label for="firstName">First name *</label><input id="firstName" type="text" name="firstname" autocomplete="given-name" required></div>
              <div class="form-group"><label for="lastName">Last name</label><input id="lastName" type="text" name="lastname" autocomplete="family-name"></div>
            </div>
            <div class="form-group"><label for="email">Email *</label><input id="email" type="email" name="email" autocomplete="email" required></div>
            <div class="glossary-form-row glossary-phone-row">
              <div class="form-group glossary-code"><label for="phoneCode">Code</label><select id="phoneCode" name="phonecode" aria-label="Phone country code"><option value="+90">+90</option><option value="+44">+44</option><option value="+1">+1</option><option value="+49">+49</option><option value="+33">+33</option><option value="+31">+31</option><option value="+61">+61</option></select></div>
              <div class="form-group"><label for="phone">Phone *</label><input id="phone" type="tel" name="phone" autocomplete="tel" required></div>
            </div>
            <div class="form-group"><label for="message">What happened? *</label><textarea id="message" name="message" rows="3" required></textarea></div>
            <label class="glossary-privacy-check"><input type="checkbox" name="privacy_acknowledgement" value="yes" required id="lead-1-privacy_acknowledgement"><span>I have read the <a href="privacy-policy.html" target="_blank" rel="noopener">Privacy Policy</a> and understand how my information will be used to respond to this enquiry.</span></label>
            <button type="submit" class="btn-submit specialization-submit-btn">Request case review</button>
            <div class="form-msg" role="status" aria-live="polite" aria-atomic="true"></div>
          </form>
          </div>
        </details>"""


def build_schema(item: dict, slug: str, description: str, source_keys: list[str]) -> str:
    canonical = f"{SITE}/glossary-{slug}.html"
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "@id": f"{canonical}#article",
                "headline": item["term"],
                "description": description,
                "dateModified": UPDATED_ISO,
                "mainEntityOfPage": canonical,
                "inLanguage": "en",
                "author": {
                    "@type": "Person",
                    "name": "Başak Çavuşoğulları",
                    "jobTitle": "Attorney at Law",
                    "url": f"{SITE}/attorney-basak-cavusogullari.html",
                },
                "publisher": {
                    "@type": "Organization",
                    "name": "Medical Law Türkiye",
                    "url": SITE,
                    "logo": {"@type": "ImageObject", "url": f"{SITE}/images/logo.png"},
                },
                "image": [f"{SITE}/images/glossary/{slug}-{number}.webp" for number in range(1, 3)],
                "citation": [SOURCES[key]["url"] for key in source_keys],
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Glossary", "item": f"{SITE}/glossary.html"},
                    {"@type": "ListItem", "position": 3, "name": item["term"], "item": canonical},
                ],
            },
        ],
    }
    return json.dumps(schema, ensure_ascii=False, indent=2).replace("</", "<\\/")


def render_page(item: dict, terms_by_slug: dict[str, dict]) -> str:
    term = item["term"]
    tr = item["tr"]
    slug = slugify(term)
    canonical = f"{SITE}/glossary-{slug}.html"
    description = f"Understand {term} ({tr}) in Turkish medical law: what it means, evidence to preserve, official sources and practical review steps."
    source_keys = list(CATEGORY_SOURCES[item["category"]])
    if term == "Statute of Limitations":
        source_keys = ["tbk", "consumer", "patient_rights"]
    if term == "Off-Label Drug Use":
        source_keys[1] = "medicine"
    related = "\n".join(
        f'<a href="glossary-{esc(related_slug)}.html">{esc(related_title(related_slug, terms_by_slug))}</a>'
        for related_slug in item["related"]
    )
    guides = "\n".join(
        f'<a href="{esc(PATIENT_GUIDES[key][0])}">{esc(PATIENT_GUIDES[key][1])}</a>'
        for key in CATEGORY_GUIDES[item["category"]]
    )
    question, answer = QUESTIONS[term]
    evidence = evidence_markup(term, item["evidence"])
    sources = source_markup(source_keys)
    schema = build_schema(item, slug, description, source_keys)
    form = build_form(term)
    title = page_title(term)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <script type="text/javascript">(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);}})(window,document,"clarity","script","w3ub3di1um");</script>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-L2R09RPPTV"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-L2R09RPPTV');gtag('config','AW-18437766591');</script>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="author" content="Başak Çavuşoğulları">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1">
  <link rel="canonical" href="{canonical}">
  <meta property="og:locale" content="en_US">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{esc(term)} in Turkish Medical Law">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:site_name" content="Medical Law Türkiye">
  <meta property="og:image" content="{SITE}/images/glossary/{slug}-1.webp">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(term)} in Turkish Medical Law">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{SITE}/images/glossary/{slug}-1.webp">
  <script type="application/ld+json">{schema}</script>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css?v=20261202-hub-menu1">
  <link rel="icon" href="favicon.ico" type="image/x-icon">
  <link rel="apple-touch-icon" href="images/logo.png">
  <link rel="stylesheet" href="interior.css?v=20261019-layout1">
  <script src="glossary.js?v=20261019-layout1" defer></script>
</head>
<body>
  <nav id="mainNav" class="scrolled">
    <div class="nav-inner">
      <a href="/" class="logo" aria-label="Medical Law Türkiye Home"><div class="logo-cross"><svg width="28" height="28" viewBox="0 0 28 28" fill="none"><line x1="14" y1="2" x2="14" y2="26" stroke="#0E7490" stroke-width="4"/><line x1="2" y1="14" x2="26" y2="14" stroke="#0E7490" stroke-width="4"/></svg></div><div class="logo-text"><span class="logo-main">Medical<br>Law</span><span class="logo-sub">Turkey</span></div></a>
      <ul class="nav-links" id="navLinks"><li><a href="/#about">About Us</a></li><li class="nav-specializations">
          <details class="specializations-dropdown">
            <summary class="specializations-toggle">Our Specializations</summary>
            <div class="specializations-menu">
              <div class="specializations-menu-grid">
                <ul class="specializations-menu-column">
                  <li><a href="arm-lift-malpractice.html">Arm Lift</a></li>
                  <li><a href="bbl-malpractice.html">Brazilian Butt Lift (BBL)</a></li>
                  <li><a href="breast-augmentation-malpractice.html">Breast Augmentation</a></li>
                  <li><a href="breast-lift-malpractice.html">Breast Lift</a></li>
                  <li><a href="breast-reduction-malpractice.html">Breast Reduction</a></li>
                  <li><a href="dental-treatments-malpractice.html">Dental Treatments</a></li>
                  <li><a href="ear-lift-malpractice.html">Ear Surgery</a></li>
                  <li><a href="eye-treatments.html">Eye Treatments</a></li>
                  <li><a href="eyelid-lift-malpractice.html">Eyelid Surgery</a></li>
                </ul>
                <ul class="specializations-menu-column">
                  <li><a href="french-sling-malpractice.html">French Sling</a></li>
                  <li><a href="gynecomastia-malpractice.html">Gynecomastia</a></li>
                  <li><a href="hair-transplant-malpractice.html">Hair Transplant</a></li>
                  <li><a href="hollywood-smile-malpractice.html">Hollywood Smile</a></li>
                  <li><a href="in-vitro-fertilization-malpractice.html">IVF</a></li>
                  <li><a href="leg-lift-malpractice.html">Leg Lift</a></li>
                  <li><a href="liposuction-malpractice.html">Liposuction</a></li>
                  <li><a href="non-surgical-malpractice.html">Non-surgical Treatments</a></li>
                  <li><a href="rhinoplasty-malpractice.html">Rhinoplasty</a></li>
                </ul>
              </div>
              <div class="specializations-menu-footer"><a class="specializations-menu-all" href="specializations.html">View all specializations →</a></div>
            </div>
          </details>
        </li><li><a href="casestudies.html">Case Studies</a></li><li class="nav-knowledge-hub">
          <details class="knowledge-hub-dropdown">
            <summary class="knowledge-hub-toggle active">Knowledge Hub</summary>
            <div class="knowledge-hub-menu">
              <ul class="knowledge-hub-menu-list">
                <li><a href="articles.html">Articles</a></li>
                <li><a href="glossary.html">Glossary</a></li>
                <li><a href="video-library.html">Video Library</a></li>
              </ul>
              <div class="specializations-menu-footer"><a class="specializations-menu-all" href="knowledge-hub.html">Knowledge Hub overview</a></div>
            </div>
          </details>
        </li><li><a href="/#contact">Contact</a></li></ul>
      <a href="/#contact" class="nav-cta" id="navCtaBtn">Case Review</a>
      <button class="hamburger" id="hamburgerBtn" type="button" aria-label="Toggle navigation menu" aria-controls="navLinks" aria-expanded="false"><span></span><span></span><span></span></button>
    </div>
  </nav>

  <main>
    <section class="glossary-page-hero">
      <div class="section-inner glossary-hero-grid">
        <div class="glossary-hero-copy">
          <nav class="glossary-breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><a href="glossary.html">Glossary</a><span>/</span><span aria-current="page">{esc(term)}</span></nav>
          <div class="section-eyebrow">Turkish Medical Law Glossary</div>
          <h1>{esc(term)}</h1>
          <p class="glossary-turkish-term">Turkish: {esc(tr)}</p>
          <p class="glossary-hero-definition">{esc(item['definition'])}</p>
          <div class="glossary-author-line"><span>Written by <a href="attorney-basak-cavusogullari.html">Att. Başak Çavuşoğulları</a></span><span>Updated {UPDATED_LABEL}</span></div>
        </div>
{form}
      </div>
    </section>

    <article class="glossary-article" id="article-content">
      <div class="section-inner glossary-article-inner">
        <section>
          <h2>What {esc(term)} means in a Turkish medical case</h2>
          <p>{esc(item['question'])}</p>
          <p>{esc(item['nuance'])}</p>
        </section>

        <figure class="glossary-figure glossary-figure-wide">
          <img src="images/glossary/{slug}-1.webp" alt="Professional case review illustrating {esc(term.lower())} in Turkish medical law" width="1200" height="675" loading="eager" fetchpriority="high">
        </figure>

        <section class="glossary-evidence-section">
          <div>
            <h2>Evidence that usually deserves early attention</h2>
<p>Keep the relevant records in their original form, with dates and the issuing provider identified. This checklist helps organise an initial review.</p>
            <ul class="glossary-evidence-list">{evidence}</ul>
          </div>
          <figure class="glossary-figure">
            <img src="images/glossary/{slug}-2.webp" alt="Records and evidence relevant to {esc(term.lower())}" width="1200" height="675" loading="lazy">
          </figure>
        </section>

        <section class="official-sources" aria-labelledby="officialSourcesTitle">
          <h2 id="officialSourcesTitle">Official primary sources</h2>
<p>Read the official text relevant to the treatment date and legal question. These sources explain the framework; they do not determine disputed facts in an individual case.</p>
          <ul>{sources}</ul>
        </section>

        <section>
          <h2>Related glossary concepts</h2>
          <div class="glossary-related-links">{related}</div>
        </section>

        <section>
          <h2>Related patient guides</h2>
          <div class="glossary-related-links">{guides}</div>
        </section>

        <section class="glossary-faq">
          <h2>Questions patients often ask</h2>
          <details><summary>{esc(question)}</summary><p>{esc(answer)}</p></details>
        </section>

        <aside class="glossary-legal-note"><strong>Legal information, not a case outcome:</strong> This page provides general information. It does not diagnose malpractice, guarantee compensation or create an attorney-client relationship.</aside>
      </div>
    </article>
  </main>

  <footer><div class="footer-inner"><div class="footer-top"><div class="footer-brand"><div class="footer-logo-wrap"><div class="footer-cross"><svg width="24" height="24" viewBox="0 0 28 28" fill="none"><line x1="14" y1="2" x2="14" y2="26" stroke="#0891B2" stroke-width="4"/><line x1="2" y1="14" x2="26" y2="14" stroke="#0891B2" stroke-width="4"/></svg></div><div class="footer-logo-text"><span class="footer-logo-main">Medical Law</span><span class="footer-logo-sub">Turkey</span></div></div><p>Legal representation for international patients experiencing complications after treatment in Türkiye.</p></div><div class="footer-nav"><h4>Our Specializations</h4><a href="rhinoplasty-malpractice.html">Rhinoplasty</a><a href="hair-transplant-malpractice.html">Hair Transplant</a><a href="dental-treatments-malpractice.html">Dental Care</a><a href="specializations.html">All Practice Areas</a></div><div class="footer-nav"><h4>Resources</h4><a href="articles.html">Articles</a><a href="casestudies.html">Case Studies</a><a href="glossary.html">Legal Glossary</a></div><div class="footer-legal"><h4>Legal</h4><a href="privacy-policy.html">Privacy Policy</a><a href="kvkk-gdpr-notice.html">KVKK/GDPR</a><a href="terms-of-use.html">Terms of Use</a></div></div><div class="footer-bottom"><p>Att. Başak Çavuşoğulları &amp; Att. Büşra Ocak</p><p class="footer-disclaimer">This website provides general legal information only. No attorney-client relationship is created until a formal engagement agreement is signed.</p><p>&copy; 2026 Medical Law Türkiye. All rights reserved.</p></div></div></footer>

  <script src="navigation.js?v=20261202-hub-menu1"></script>
  <script src="specialization-form.js?v=20260925-measure1"></script>
  <!-- ── FLOATING WHATSAPP ── -->
  <a href="https://wa.me/905319336316" class="floating-whatsapp" id="floatingWhatsapp" target="_blank" rel="noopener" aria-label="Contact us on WhatsApp"><svg viewBox="0 0 24 24" fill="currentColor" width="28" height="28"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347z"/><path d="M12 0C5.373 0 0 5.373 0 12c0 2.625.846 5.059 2.284 7.034L.789 23.492l4.625-1.478A11.932 11.932 0 0012 24c6.627 0 12-5.373 12-12S18.627 0 12 0zm0 21.75c-2.16 0-4.16-.69-5.795-1.86l-.415-.276-2.744.878.853-2.668-.3-.434A9.713 9.713 0 012.25 12c0-5.385 4.365-9.75 9.75-9.75s9.75 4.365 9.75 9.75-4.365 9.75-9.75 9.75z"/></svg></a>
</body>
</html>
"""


def update_index(terms: list[dict], output_root: Path) -> None:
    path = output_root / "glossary.html"
    if not path.is_file():
        return
    markup = path.read_text(encoding="utf-8")
    by_file = {f"glossary-{slugify(item['term'])}.html": item for item in terms}
    seen: set[str] = set()
    def update_card(match: re.Match) -> str:
        card = match.group(0)
        item = by_file.get(match.group(1))
        if item is None:
            return card
        seen.add(match.group(1))
        card = re.sub(r"(<h3>).*?(</h3>)", lambda m: m[1] + esc(item["term"]) + m[2], card, flags=re.DOTALL)
        paragraphs = 0
        def update_paragraph(m: re.Match) -> str:
            nonlocal paragraphs
            paragraphs += 1
            text = "Turkish: " + item["tr"] if paragraphs == 1 else item["definition"]
            return m[1] + esc(text) + m[2]
        card = re.sub(r"(<p(?:\s[^>]*)?>).*?(</p>)", update_paragraph, card, flags=re.DOTALL)
        if paragraphs != 2:
            raise ValueError(f"Unexpected glossary card: {match.group(1)}")
        return card
    markup = re.sub(r'<a href="(glossary-[^"]+\.html)" class="cs-card"[^>]*>.*?</a>', update_card, markup, flags=re.DOTALL)
    if seen != set(by_file):
        raise ValueError("Glossary index does not cover the complete term catalogue")
    path.write_text(markup, encoding="utf-8")


def render_pages(terms: list[dict], output_dir: str | Path = ".") -> list[Path]:
    output_root = Path(output_dir)
    terms_by_slug = {slugify(item["term"]): item for item in terms}
    rendered: list[Path] = []
    for item in terms:
        slug = slugify(item["term"])
        markup = render_page(item, terms_by_slug)
        article_match = re.search(
            r'<article class="glossary-article" id="article-content">(.*?)</article>',
            markup,
            flags=re.DOTALL,
        )
        article_text = html.unescape(re.sub(r"<[^>]+>", " ", article_match.group(1))) if article_match else ""
        if not article_text.strip():
            raise ValueError(f"glossary-{slug}.html has no article content")
        if markup.count('class="floating-whatsapp"') != 1:
            raise ValueError(f"glossary-{slug}.html must contain exactly one floating WhatsApp button")
        path = output_root / f"glossary-{slug}.html"
        path.write_text(markup, encoding="utf-8")
        rendered.append(path)
    update_index(terms, output_root)
    return rendered
