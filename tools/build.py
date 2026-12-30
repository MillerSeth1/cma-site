"""Build the Copper Mountain Air static site.  Run: python3 tools/build.py
Pages are written to _site/ (GitHub Actions deploys that folder). Relative links only,
so the site works at the domain root on coppermountainair.com."""
import os, re, json, html, shutil, sys, hashlib
import markdown

_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import store_catalog as storecat
import staff_merch_costs as staffcost
import staff_merch_seal as staffseal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "_site")                       # build output (deployed by GitHub Actions)

_ASSET_VER = {}
def asset_ver(rel):
    """Short content hash so browsers fetch updated CSS/JS instead of a stale cache."""
    if rel not in _ASSET_VER:
        path = os.path.join(ROOT, rel)
        _ASSET_VER[rel] = hashlib.sha256(open(path, "rb").read()).hexdigest()[:10]
    return _ASSET_VER[rel]

def asset_href(p, rel):
    return f"{p}{rel}?v={asset_ver(rel)}"

# Inline critical nav styles: hide dropdowns and make group triggers look like nav
# links even if a cached copy of site.css (without dropdown rules) is still applied.
NAV_CRITICAL_CSS = (
    ".site-nav .nav-item.has-sub{position:relative}"
    ".site-nav .nav-sub{display:none!important;list-style:none;margin:0}"
    ".site-nav .nav-item.has-sub.open>.nav-sub{display:block!important;position:absolute!important;left:0;z-index:60}"
    ".js .site-nav.open .nav-sub{display:block!important;position:static!important;box-shadow:none!important;border:0!important;background:transparent!important;min-width:0;padding:0 0 .35rem .15rem}"
    ".no-js .site-nav .nav-item.has-sub:hover>.nav-sub,"
    ".no-js .site-nav .nav-item.has-sub:focus-within>.nav-sub{display:block!important;position:absolute!important;left:0;top:100%;z-index:60}"
    ".site-nav .nav-parent{-webkit-appearance:none;appearance:none;background:transparent;border:0;color:#f4e7d6;"
    "font:600 .92rem/1.2 inherit;padding:.5rem .7rem;border-radius:999px;cursor:pointer;white-space:nowrap;"
    "display:inline-flex;align-items:center;gap:.35rem;margin:0}"
    ".site-nav a,.site-nav .nav-parent{white-space:nowrap}"
)
# --drafts renders unpublished posts too, for LOCAL review only. The deploy workflow never passes it.
SHOW_DRAFTS = "--drafts" in sys.argv
# Store checkout (Printful Quick Store). ON: each card's button becomes "Buy now" and opens the matching Quick Store
# product in a new tab when tools/checkout_links.json has a URL for it; items without a link keep "Coming soon".
# Turn off with `--no-checkout` or CMA_CHECKOUT=0.
CHECKOUT_ENABLED = "--no-checkout" not in sys.argv and os.environ.get("CMA_CHECKOUT") != "0"
CHECKOUT_LINKS_FILE = os.path.join(ROOT, "tools", "checkout_links.json")
SITE_URL = "https://coppermountainair.com/"
PREVIEW = False                                         # True = noindex + preview banner
CONTACT_TO = "operations@coppermountainair.com"
# Contact form relay (Railway service cma-website-contact/contact-api) that emails CONTACT_TO via Resend.
CONTACT_ENDPOINT = "https://contact-api-production-d6d93922.up.railway.app/contact"
# Unlisted staff merch request. Not linked from nav, sitemap, or footer.
# The relay still delivers to CONTACT_TO until it is taught this route; the
# message names STAFF_MERCH_TO and the subject the owner asked for.
STAFF_MERCH_SLUG = "staff-merch-k4n8q2w7"
STAFF_MERCH_TO = "seth.miller@coppermountainair.com"
STAFF_NAMES = ["Patty", "Martin", "Alyssa", "Randy", "Valeria", "Jennifer"]
NOTAMS_ENDPOINT = "https://contact-api-production-d6d93922.up.railway.app/notams"
METAR_ENDPOINT = "https://contact-api-production-d6d93922.up.railway.app/metar"
FUEL_ENDPOINT = "https://contact-api-production-d6d93922.up.railway.app/fuel"
TRIP_ENDPOINT = "https://contact-api-production-d6d93922.up.railway.app/trip-request"
GA_ID = "G-RXRN6HKGZM"
GA_HEAD = """
<script>
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('consent', 'default', {
  'analytics_storage': 'denied',
  'ad_storage': 'denied',
  'ad_user_data': 'denied',
  'ad_personalization': 'denied'
});
try {
  if (localStorage.getItem('cma-cookie-consent') === 'granted') {
    gtag('consent', 'update', { 'analytics_storage': 'granted' });
  }
} catch (e) {}
</script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-RXRN6HKGZM"></script>
<script>
gtag('js', new Date());
gtag('config', 'G-RXRN6HKGZM');
</script>
"""
# Verified public contact facts (sources recorded in the commit / site copy notes):
# Address & phone: Seth's email signature; FAA airport manager record and CMA's AirNav FBO listing; Santa Cruz County airport page.
# Hours: Santa Cruz County airport page; CMA's previous coppermountainair.com (Wayback, 2025-12-14 and 2026-07-11); iFlightPlanner and PilotGPT FBO listings.
# After-hours: CMA AirNav FBO listing ("after hours call-out service (with prior arrangement and/or a callout fee)"); County page ("after-hour on call"); FBO contract requires after-hours on-call fueling.
# Full-service fuel (no self-serve): AirNav KOLS FBO listing (FS only), GlobalAir, iFlightPlanner, PilotGPT; FBO contract ("full service FBO", truck-to-aircraft dispensing).
# Cards: iFlightPlanner and PilotGPT (Visa, Mastercard, American Express, Discover); FBO contract requires credit-card acceptance. Fuel brand Phillips 66: AirNav FBO listing.
# Amenities: previous CMA website (lounge, Wi-Fi, refreshments, overnight parking); County page (restrooms, coffee/drinks, hotel and car arrangements, catering); FBO contract minimum lounge services; AirNav (passenger terminal and lounge, hangar leasing, ramp/tie-down).
PHONE = "520-287-9120"
PHONE_HREF = "tel:+15202879120"
PHONE_LINK = f'<a href="{PHONE_HREF}">{PHONE}</a>'
STREET = "11 Access Way"
HOURS = "Monday–Saturday 7:00 a.m.–7:00 p.m., Sunday 7:00 a.m.–5:00 p.m."
HOURS_HTML = "Monday–Saturday 7:00 a.m.–7:00 p.m.<br>Sunday 7:00 a.m.–5:00 p.m."
AFTER_HOURS = f"After-hours call-out is available with prior arrangement, and a call-out fee may apply. Call {PHONE_LINK} for details."
CARDS = "Visa, Mastercard, American Express and Discover"
# Official branding: Phillips 66 Aviation WingPoints Rewards program (wingpoints.com; phillips66.com/aviation/cards-rewards/).
WINGPOINTS = 'Phillips 66 <a href="https://www.wingpoints.com/" rel="noopener">WingPoints</a> rewards program participant'

# Image slots. Photos: responsive AVIF/WebP/JPEG made by tools/optimize_images.py into assets/img/photos/.
# Slots still waiting on a real photo point at an SVG placeholder ("svg": file).
MANIFEST = json.load(open(os.path.join(ROOT, "assets", "img", "photos", "manifest.json")))
GALLERY_MANIFEST = json.load(open(os.path.join(ROOT, "assets", "img", "gallery", "manifest.json")))
IMG = {
  "hero":       "Twin-engine aircraft seen head-on on the ramp at Nogales International Airport, with mountains behind",
  "ramp-band":  "Inside a hangar at Nogales International Airport",
  "airfield":   "Taxiway sign beside the airfield at Nogales International Airport, with mountains behind",
  "taxiway-signs": "Yellow taxiway direction signs at Nogales International Airport",
  "fbo":        "Aircraft inside a hangar at Nogales International Airport",
  "cargo":      "Yellow CARGO direction sign beside the airfield at Nogales International Airport",
  "cargo-sign": "Close-up of a yellow CARGO taxiway sign at Nogales International Airport",
  "kols-guide": "Red runway 22-4 sign at Nogales International Airport",
  # Official FAA Phoenix VFR Sectional crop (not a photo slot — files live in assets/img/charts/).
  "kols-sectional": {
    "alt": "FAA Phoenix VFR Sectional Chart centered on Nogales International Airport (KOLS)",
    "chart_dir": "assets/img/charts",
    "prefix": "kols-sectional",
    "widths": [480, 800, 1200, 1600, 2400],
    "w": 2400,
    "h": 1260,
  },
  # Dec 24, 2026 Phoenix Sectional crop for the KOLS VFR chart-reading post (card / hero / OG).
  "kols-phoenix-vfr": {
    "alt": "FAA Phoenix Sectional excerpt around Nogales International Airport (KOLS), effective December 24, 2026",
    "chart_dir": "assets/img/charts",
    "prefix": "kols-phoenix-vfr",
    "widths": [480, 800, 1200, 1600],
    "w": 1600,
    "h": 840,
  },
  "training":   "Yellow taxiway direction signs at Nogales International Airport",
  "charter":    "The runway at Nogales International Airport at dusk",
  "fbo-night":  "Illuminated FBO taxiway sign and taxiway lights at Nogales International Airport at night",
  "term-night": "Illuminated terminal taxiway sign and airfield lights at Nogales International Airport at night",
  "ww-airplane": "Best Plane award presented in the terminal at Copper Mountain Air's first Wings & Wheels at Nogales International Airport",
  "ww-car":      "Best Car award winner with a classic car on the ramp at Nogales International Airport, mountains behind",
  "ww-motorcycle": "Best Motorcycle award winner with a motorcycle on the ramp at Nogales International Airport, mountains behind",
  "aero-1920":  "Row of 12th Aero Squadron biplanes on the grass at Camp Stephen D. Little near Nogales, 1920 (U.S. Air Service, public domain)",
  "blog-turkey-flight": "A wild turkey in flight with wings spread",
  "blog-fuel-truck": "A 100LL aviation fuel truck servicing a light aircraft at Lošinj Airport",
  "blog-cargo-loading": "A cargo container being loaded onto an aircraft at Hong Kong International Airport",
  "blog-training-172": "A Cessna 172 on a mountain airstrip",
  "fuel":       {"file": "fuel.svg", "alt": "Placeholder: fuel photo coming soon"},
  # Drop the real photo in as assets/img/josh-berg.jpg and change "file" below to "josh-berg.jpg".
  "josh-berg":  {"file": "josh-berg.svg", "alt": "Photo placeholder: Josh Berg, photo coming"},
}
SIZES = {"full": "100vw", "half": "(min-width: 860px) 50vw, 100vw", "card": "(min-width: 1100px) 380px, (min-width: 700px) 50vw, 100vw",
         "article": "(min-width: 800px) 760px, 100vw", "third": "(min-width: 700px) 33vw, 100vw"}
# Blog figures in assets/img/charts/. Approach plates are clickable full-resolution PNGs.
# The KOLS aerial is a responsive photo (clickable JPEG) with article-fig styling.
CHARTS = {
  "rnav-gps-a": {"file": "kols-rnav-gps-a", "w": 1323, "h": 1927,
                 "alt": "FAA RNAV (GPS)-A instrument approach procedure for Nogales International Airport (KOLS)"},
  "vor-b": {"file": "kols-vor-b", "w": 1323, "h": 1920,
            "alt": "FAA VOR-B instrument approach procedure for Nogales International Airport (KOLS)"},
  "airport-aerial": {"file": "kols-aerial", "w": 3840, "h": 2560,
                     "alt": "Aerial photograph of Nogales International Airport (KOLS) showing Runway 04/22, Taxiway A, and the ramp",
                     "kind": "photo", "full_ext": "jpg", "widths": [480, 800, 1200, 1600, 2400]},
  "phoenix-sectional": {"file": "kols-phoenix-sectional", "w": 1700, "h": 994,
                        "alt": "FAA Phoenix Sectional excerpt showing Nogales International Airport (KOLS), the Nogales VOR-DME, Restricted Areas R-2303A and B, the unmarked balloon caution box, and the U.S.–Mexico border",
                        "full_ext": "jpg", "widths": [480, 800, 1200, 1600, 1700]},
}
def srcset(slot, p, ext):
    m = MANIFEST[slot]
    return ", ".join(f"{p}assets/img/photos/{slot}-{w}.{ext} {w}w" for w in m["widths"])
def srcset_custom(p, directory, prefix, widths, ext):
    return ", ".join(f"{p}{directory}/{prefix}-{w}.{ext} {w}w" for w in widths)
def img(slot, p, cls="", eager=False, sizes="half"):
    v = IMG[slot]
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    if isinstance(v, dict) and v.get("chart_dir"):
        sz = SIZES.get(sizes, sizes)
        mid = [w for w in v["widths"] if w >= 1200] or v["widths"][-1:]
        d, prefix = v["chart_dir"], v["prefix"]
        return (f'<picture><source type="image/avif" srcset="{srcset_custom(p, d, prefix, v["widths"], "avif")}" sizes="{sz}">'
                f'<source type="image/webp" srcset="{srcset_custom(p, d, prefix, v["widths"], "webp")}" sizes="{sz}">'
                f'<img src="{p}{d}/{prefix}-{mid[0]}.jpg" srcset="{srcset_custom(p, d, prefix, v["widths"], "jpg")}" sizes="{sz}" alt="{html.escape(slot_alt(slot, v["alt"]))}" '
                f'{load} decoding="async" width="{v["w"]}" height="{v["h"]}"{c}></picture>')
    if isinstance(v, dict):
        return f'<img src="{p}assets/img/{v["file"]}" alt="{html.escape(slot_alt(slot, v["alt"]))}" {load} decoding="async" width="1200" height="800"{c}>'
    m = MANIFEST[slot]; sz = SIZES.get(sizes, sizes)
    mid = [w for w in m["widths"] if w >= 1200] or m["widths"][-1:]
    return (f'<picture><source type="image/avif" srcset="{srcset(slot, p, "avif")}" sizes="{sz}">'
            f'<source type="image/webp" srcset="{srcset(slot, p, "webp")}" sizes="{sz}">'
            f'<img src="{p}assets/img/photos/{slot}-{mid[0]}.jpg" srcset="{srcset(slot, p, "jpg")}" sizes="{sz}" alt="{html.escape(slot_alt(slot, v))}" '
            f'{load} decoding="async" width="{m["w"]}" height="{m["h"]}"{c}></picture>')

def ph(t): return f'<span class="ph">[{t}]</span>'

# Language context set by page() while a page is being written.
LANG = "en"
LP = ""  # prefix to the current language root (same as asset prefix on English pages)

def is_es():
    return LANG == "es"

def en_path(path):
    return path[3:] if path.startswith("es/") else path

def rel_href(from_path, to_path):
    from_dir = from_path.rsplit("/", 1)[0] if "/" in from_path else ""
    ups = from_dir.count("/") + (1 if from_dir else 0)
    return ("../" * ups) + to_path

def canonical_url(path):
    if path == "index.html":
        return SITE_URL
    if path == "es/index.html":
        return SITE_URL + "es/"
    return SITE_URL + path

def is_staff_merch(path):
    return en_path(path).startswith(STAFF_MERCH_SLUG + "/")

def hreflang_tags(path):
    if path == "404.html" or path.startswith("preview/") or is_staff_merch(path):
        return ""
    ep = en_path(path)
    en_url = SITE_URL if ep == "index.html" else SITE_URL + ep
    es_url = SITE_URL + "es/" if ep == "index.html" else SITE_URL + "es/" + ep
    return (f'<link rel="alternate" hreflang="en" href="{en_url}">\n'
            f'<link rel="alternate" hreflang="es" href="{es_url}">\n'
            f'<link rel="alternate" hreflang="x-default" href="{en_url}">\n')

def lang_switch_html(path):
    if path.startswith("preview/") or is_staff_merch(path):
        return ""
    ep = en_path(path)
    if ep == "404.html":
        en_href = rel_href(path, "index.html")
        es_href = rel_href(path, "es/index.html")
    else:
        en_href = rel_href(path, ep)
        es_href = rel_href(path, "es/" + ep)
    en_cur, es_cur = (' aria-current="true"', "") if LANG == "en" else ("", ' aria-current="true"')
    label = "Idioma" if is_es() else "Language"
    return (f'<nav class="lang-switch" aria-label="{label}">'
            f'<a href="{en_href}" lang="en" hreflang="en"{en_cur}>EN</a>'
            f'<span class="lang-sep" aria-hidden="true">|</span>'
            f'<a href="{es_href}" lang="es" hreflang="es"{es_cur}>ES</a>'
            f'</nav>')

def slot_alt(slot, fallback):
    if LANG == "es" and slot in IMG_ALT_ES:
        return IMG_ALT_ES[slot]
    return fallback

def hours_text():
    return "Lunes a sábado de 7:00 a.m. a 7:00 p.m., domingo de 7:00 a.m. a 5:00 p.m." if is_es() else HOURS

def hours_html():
    return "Lunes a sábado de 7:00 a.m. a 7:00 p.m.<br>Domingo de 7:00 a.m. a 5:00 p.m." if is_es() else HOURS_HTML

def after_hours():
    if is_es():
        return f"El servicio fuera de horario está disponible con arreglo previo y puede aplicar un cargo. Llame al {PHONE_LINK} para más información."
    return AFTER_HOURS

def cards_text():
    return "Visa, Mastercard, American Express y Discover" if is_es() else CARDS

def wingpoints():
    if is_es():
        return 'Participante del programa de recompensas Phillips 66 <a href="https://www.wingpoints.com/" rel="noopener">WingPoints</a>'
    return WINGPOINTS

def fuel_prices():
    if is_es():
        return f'Los precios actuales de Jet A y 100LL se publican en <a href="{AIRNAV}" rel="noopener">AirNav</a>.'
    return FUEL_PRICES

IMG_ALT_ES = {
  "hero": "Avión bimotor de frente en la rampa del Aeropuerto Internacional de Nogales, con montañas al fondo",
  "ramp-band": "Interior de un hangar en el Aeropuerto Internacional de Nogales",
  "airfield": "Letrero de calle de rodaje junto al campo del Aeropuerto Internacional de Nogales, con montañas al fondo",
  "taxiway-signs": "Letreros amarillos de dirección en calles de rodaje en el Aeropuerto Internacional de Nogales",
  "fbo": "Aeronave en el interior de un hangar en el Aeropuerto Internacional de Nogales",
  "cargo": "Letrero amarillo de CARGO junto al campo del Aeropuerto Internacional de Nogales",
  "cargo-sign": "Primer plano de un letrero amarillo de CARGO en una calle de rodaje del Aeropuerto Internacional de Nogales",
  "kols-guide": "Letrero rojo de la pista 22-4 en el Aeropuerto Internacional de Nogales",
  "kols-sectional": "Carta seccional VFR de Phoenix de la FAA, centrada en el Aeropuerto Internacional de Nogales (KOLS)",
  "kols-phoenix-vfr": "Extracto de la seccional de Phoenix de la FAA alrededor del Aeropuerto Internacional de Nogales (KOLS), vigente desde el 24 de diciembre de 2026",
  "training": "Letreros amarillos de dirección en calles de rodaje en el Aeropuerto Internacional de Nogales",
  "charter": "La pista del Aeropuerto Internacional de Nogales al anochecer",
  "aero-1920": "Fila de biplanos del 12th Aero Squadron en el pasto de Camp Stephen D. Little, cerca de Nogales, 1920 (U.S. Air Service, dominio público)",
  "fuel": "Marcador de posición: foto de combustible próximamente",
  "josh-berg": "Marcador de posición: Josh Berg, foto próximamente",
  "rnav-gps-a": "Procedimiento de aproximación por instrumentos RNAV (GPS)-A de la FAA para el Aeropuerto Internacional de Nogales (KOLS)",
  "vor-b": "Procedimiento de aproximación por instrumentos VOR-B de la FAA para el Aeropuerto Internacional de Nogales (KOLS)",
  "airport-aerial": "Fotografía aérea del Aeropuerto Internacional de Nogales (KOLS) que muestra la pista 04/22, la calle de rodaje A y la rampa",
  "phoenix-sectional": "Extracto de la seccional de Phoenix de la FAA que muestra el Aeropuerto Internacional de Nogales (KOLS), el VOR-DME de Nogales, las áreas restringidas R-2303A y B, el recuadro de precaución del globo no marcado y la frontera entre Estados Unidos y México",
  "blog-turkey-flight": "Un pavo silvestre en vuelo con las alas extendidas",
  "blog-fuel-truck": "Un camión de combustible de aviación 100LL abasteciendo una aeronave ligera en el aeropuerto de Lošinj",
  "blog-cargo-loading": "Un contenedor de carga siendo embarcado en una aeronave en el Aeropuerto Internacional de Hong Kong",
  "blog-training-172": "Un Cessna 172 en una pista de montaña",
}

GALLERY_I18N = {
  "ww-airplane": ("Premio al mejor avión, primer Wings & Wheels de Copper Mountain Air en KOLS, 8 de noviembre de 2026.",
                  "Premio al mejor avión, entregado en la terminal en el primer Wings & Wheels de Copper Mountain Air en el Aeropuerto Internacional de Nogales"),
  "ww-car": ("Premio al mejor auto, Wings & Wheels en KOLS, 8 de noviembre de 2026.",
             "Ganador del premio al mejor auto, junto a un Chevrolet Camaro clásico naranja en la rampa del Aeropuerto Internacional de Nogales, con montañas al fondo"),
  "ww-motorcycle": ("Premio a la mejor motocicleta, Wings & Wheels en KOLS, 8 de noviembre de 2026.",
                    "Ganador del premio a la mejor motocicleta, junto a una motocicleta negra en la rampa del Aeropuerto Internacional de Nogales, con montañas al fondo"),
  "airfield": ("Letrero de las calles de rodaje A y D, hacia la pista y las montañas del valle de Santa Cruz.",
               "Letrero de las calles de rodaje A y D junto a la pista del Aeropuerto Internacional de Nogales, con montañas a lo lejos"),
  "taxiway-signs": ("Letreros de dirección de las calles de rodaje D y A en el campo de KOLS.",
                    "Letreros amarillos de dirección de las calles de rodaje D y A en el Aeropuerto Internacional de Nogales"),
  "runway-22": ("Letrero de ubicación de la pista 22-4 en el Aeropuerto Internacional de Nogales.",
                "Letrero rojo de ubicación de la pista 22-4 en el Aeropuerto Internacional de Nogales"),
  "taxiway-ad": ("Letreros de las calles de rodaje A y D a lo largo de la pista en KOLS.",
                 "Letreros amarillos de las calles de rodaje A y D junto a la pista del Aeropuerto Internacional de Nogales, con montañas al fondo"),
  "cargo-field": ("Letrero de CARGO junto al campo, hacia los hangares de KOLS.",
                  "Letrero amarillo de CARGO junto al campo del Aeropuerto Internacional de Nogales, con hangares y montañas a lo lejos"),
  "runway-dusk": ("Pista 4/22 al anochecer, con luces de borde y el manga de viento.",
                  "Pista del Aeropuerto Internacional de Nogales al anochecer, con luces de borde y una manga de viento"),
  "fbo-night": ("Letrero de FBO en la calle de rodaje y luces de rodaje de noche.",
                "Letrero iluminado de FBO y luces de calle de rodaje en el Aeropuerto Internacional de Nogales de noche"),
  "term-night": ("Letrero de la terminal en la calle de rodaje y luces del campo de noche.",
                 "Letrero iluminado de la terminal y luces del campo en el Aeropuerto Internacional de Nogales de noche"),
}

def gallery_copy(item, field):
    if is_es() and item.get("id") in GALLERY_I18N:
        cap, alt = GALLERY_I18N[item["id"]]
        return cap if field == "caption" else alt
    return item[field]

# Home is reached from the logo; Cargo has its own page (Seth, Nov 19, 2026).
# Header uses grouped dropdowns so labels stay on one line at common desktop widths.
NAV_GROUPS = [
    ("services", "Services", [
        ("services.html", "Services"),
        ("fuel-fbo.html", "Fuel &amp; FBO"),
        ("cargo.html", "Cargo"),
        ("charter.html", "Charter"),
        ("flight-training.html", "Flight Training"),
    ]),
    ("pilot", "Pilot Info", [
        ("weather.html", "Weather"),
        ("notams.html", "NOTAMs"),
    ]),
    ("about", "About", [
        ("about.html", "About"),
        ("gallery.html", "Gallery"),
        ("blog/index.html", "Blog"),
    ]),
]
NAV_GROUPS_ES = [
    ("services", "Servicios", [
        ("services.html", "Servicios"),
        ("fuel-fbo.html", "Combustible y FBO"),
        ("cargo.html", "Carga"),
        ("charter.html", "Chárter"),
        ("flight-training.html", "Instrucción de vuelo"),
    ]),
    ("pilot", "Info para pilotos", [
        ("weather.html", "Clima"),
        ("notams.html", "NOTAMs"),
    ]),
    ("about", "Nosotros", [
        ("about.html", "Nosotros"),
        ("gallery.html", "Galería"),
        ("blog/index.html", "Blog"),
    ]),
]
# Page-specific assets. Leaflet 1.9.4 is vendored in assets/vendor/leaflet (BSD-2-Clause) so the map never depends on a CDN.
PAGE_CSS = {
  "about.html": ["assets/css/pages.css"],
  "flight-training.html": ["assets/vendor/leaflet/leaflet.css", "assets/css/pages.css"],
  "weather.html": ["assets/vendor/leaflet/leaflet.css", "assets/css/pages.css"],
  "cargo.html": ["assets/css/pages.css"],
    "store.html": ["assets/css/store.css"],
    f"{STAFF_MERCH_SLUG}/index.html": ["assets/css/store.css", "assets/css/staff-merch.css"],
}
PAGE_JS = {
  "index.html": ["assets/js/flightplan.js", "assets/js/notams.js", "assets/js/fuel.js"],
  "fuel-fbo.html": ["assets/js/flightplan.js", "assets/js/notams.js", "assets/js/fuel.js"],
  "notams.html": ["assets/js/notams.js"],
  "flight-training.html": ["assets/vendor/leaflet/leaflet.js", "assets/js/kols.js"],
  "weather.html": ["assets/vendor/leaflet/leaflet.js", "assets/js/kols.js"],
  "store.html": ["assets/js/store.js"],
  f"{STAFF_MERCH_SLUG}/index.html": ["assets/js/staff-merch.js"],
  # gallery lightbox is the shared assets/js/lightbox.js included on every page
}

JSONLD_BIZ = {
  "@context":"https://schema.org","@type":["LocalBusiness"],"@id":SITE_URL+"#business",
  "name":"Copper Mountain Air, LLC","url":SITE_URL,
  "description":"Fuel (Jet A and 100LL), FBO services, FAA Part 61 flight training, and air and ground cargo at Nogales International Airport (KOLS) in Nogales, Arizona.",
  "telephone":"+1-520-287-9120","email":CONTACT_TO,"openingHours":["Mo-Sa 07:00-19:00","Su 07:00-17:00"],"priceRange":"",
  "logo":SITE_URL+"assets/img/logo-stacked-dark.svg","image":SITE_URL+"assets/img/og-image.jpg",
  "address":{"@type":"PostalAddress","streetAddress":"11 Access Way","addressLocality":"Nogales","addressRegion":"AZ","postalCode":"85621","addressCountry":"US"},
  "geo":{"@type":"GeoCoordinates","latitude":31.4177222,"longitude":-110.8478889},
  "areaServed":[{"@type":"City","name":"Nogales, AZ"},{"@type":"AdministrativeArea","name":"Santa Cruz County, AZ"},{"@type":"State","name":"Arizona"}],
  "containedInPlace":{"@type":"Airport","name":"Nogales International Airport","icaoCode":"KOLS",
     "address":{"@type":"PostalAddress","addressLocality":"Nogales","addressRegion":"AZ","postalCode":"85621","addressCountry":"US"}},
  "sameAs":[]
}

def head(title, desc, path, p, extra_ld=None, og_type="website", og_img=None, og_w=1200, og_h=630):
    pre = (f'<link rel="preload" as="image" type="image/avif" imagesrcset="{srcset("hero", p, "avif")}" imagesizes="100vw" fetchpriority="high">\n') if en_path(path) == "index.html" else ""
    url = canonical_url(path)
    og = SITE_URL + "assets/img/" + (og_img or "og-image.jpg")
    biz = json.loads(json.dumps(JSONLD_BIZ))
    if is_es():
        biz["description"] = "Combustible (Jet A y 100LL), servicios de FBO, instrucción de vuelo FAA Part 61, y carga aérea y terrestre en el Aeropuerto Internacional de Nogales (KOLS) en Nogales, Arizona."
    ld = [biz] + ([extra_ld] if extra_ld else [])
    robots = '<meta name="robots" content="noindex, nofollow">\n' if (PREVIEW or path.startswith("preview/") or is_staff_merch(path)) else ''
    locale = "es_MX" if is_es() else "en_US"
    locale_alt = "en_US" if is_es() else "es_MX"
    hreflang = hreflang_tags(path)
    return f"""<!doctype html>
<html lang="{'es' if is_es() else 'en'}" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{html.escape(desc)}">
{robots}<link rel="canonical" href="{url}">
{hreflang}<meta name="theme-color" content="#0a141b">
<link rel="icon" href="{p}assets/img/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{p}assets/img/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Copper Mountain Air">
<meta property="og:locale" content="{locale}">
<meta property="og:locale:alternate" content="{locale_alt}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="{og_w}">
<meta property="og:image:height" content="{og_h}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{og}">
<meta name="geo.region" content="US-AZ">
<meta name="geo.placename" content="Nogales, Arizona">
<link rel="preload" href="{p}assets/fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{p}assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
{pre}<link rel="stylesheet" href="{asset_href(p, 'assets/css/site.css')}">{''.join(f'\n<link rel="stylesheet" href="{asset_href(p, c)}">' for c in PAGE_CSS.get(en_path(path), []))}
<style>{NAV_CRITICAL_CSS}</style>
<script>document.documentElement.className="js";</script>
<script type="application/ld+json">{json.dumps(ld if len(ld)>1 else ld[0], ensure_ascii=False)}</script>
{GA_HEAD}</head>"""

def header(path, p):
    groups = NAV_GROUPS_ES if is_es() else NAV_GROUPS
    contact_label = "Contacto" if is_es() else "Contact"
    menu_label = "Menú" if is_es() else "Menu"
    skip = "Ir al contenido" if is_es() else "Skip to content"
    home_label = "Copper Mountain Air, inicio" if is_es() else "Copper Mountain Air home"
    nav_label = "Principal" if is_es() else "Primary"
    items = []
    cur_path = en_path(path)
    for key, label, links in groups:
        child_html = []
        group_current = False
        for href, clabel in links:
            is_cur = href == cur_path or (href == "blog/index.html" and cur_path.startswith("blog/"))
            if is_cur:
                group_current = True
            cur = ' aria-current="page"' if is_cur else ""
            child_html.append(f'<li><a href="{LP}{href}"{cur}>{clabel}</a></li>')
        current_cls = " is-current" if group_current else ""
        sub_id = f"nav-{key}"
        items.append(
            f'<li class="nav-item has-sub{current_cls}">'
            f'<button type="button" class="nav-parent" aria-expanded="false" aria-haspopup="true" aria-controls="{sub_id}">{label} <span class="nav-caret" aria-hidden="true"></span></button>'
            f'<ul id="{sub_id}" class="nav-sub">{"".join(child_html)}</ul>'
            f'</li>'
        )
    store_label = "Tienda" if is_es() else "Store"
    store_cur = ' aria-current="page"' if cur_path == "store.html" else ""
    items.append(f'<li><a href="{LP}store.html"{store_cur}>{store_label}</a></li>')
    contact_cur = ' aria-current="page"' if cur_path == "contact.html" else ""
    items.append(f'<li><a class="nav-cta" href="{LP}contact.html"{contact_cur}>{contact_label}</a></li>')
    bar = ('<div class="preview-bar"><strong>Preview draft.</strong> Not yet published.</div>') if PREVIEW else ""
    return f"""<body>
<a class="skip" href="#main">{skip}</a>
{bar}
<header class="site-header"><div class="wrap">
  <a class="brand" href="{LP}index.html" aria-label="{home_label}"><img src="{p}assets/img/logo-light.svg" alt="Copper Mountain Air" width="305" height="40"></a>
  <div class="header-tools">
    {lang_switch_html(path)}
    <button class="nav-toggle" aria-expanded="false" aria-controls="site-nav">{menu_label}</button>
  </div>
  <nav id="site-nav" class="site-nav" aria-label="{nav_label}"><ul>{''.join(items)}</ul></nav>
</div></header>
<main id="main">"""

SOCIAL = (
    ("Facebook", "https://www.facebook.com/410339535507235",
     '<path d="M22 12.07C22 6.48 17.52 2 11.93 2S1.86 6.48 1.86 12.07c0 5.02 3.66 9.18 8.44 9.93v-7.02H7.9v-2.91h2.4V9.84c0-2.38 1.41-3.69 3.57-3.69 1.03 0 2.12.18 2.12.18v2.33h-1.2c-1.18 0-1.55.73-1.55 1.48v1.78h2.64l-.42 2.91h-2.22V22c4.78-.75 8.44-4.91 8.44-9.93z"/>'),
    ("Instagram", "https://www.instagram.com/copper_mountain_air/",
     '<path d="M7.8 2h8.4A5.8 5.8 0 0 1 22 7.8v8.4A5.8 5.8 0 0 1 16.2 22H7.8A5.8 5.8 0 0 1 2 16.2V7.8A5.8 5.8 0 0 1 7.8 2zm0 1.8A4 4 0 0 0 3.8 7.8v8.4A4 4 0 0 0 7.8 20.2h8.4a4 4 0 0 0 4-4V7.8a4 4 0 0 0-4-4H7.8zM12 7.05A4.95 4.95 0 1 1 7.05 12 4.95 4.95 0 0 1 12 7.05zm0 1.8A3.15 3.15 0 1 0 15.15 12 3.15 3.15 0 0 0 12 8.85zM17.65 6.1a1.2 1.2 0 1 1-1.2 1.2 1.2 1.2 0 0 1 1.2-1.2z"/>'),
    ("TikTok", "https://www.tiktok.com/@copper.mountain.a0",
     '<path d="M14.2 3c.5 2.5 2.1 4.3 4.8 4.6v2.5c-1.6-.05-3.1-.55-4.4-1.4v6.8A6.2 6.2 0 1 1 8.4 9.1v2.7a3.5 3.5 0 1 0 2.4 3.3V3h3.4z"/>'),
)

def social_links():
    on = "en" if is_es() else "on"
    group = "Copper Mountain Air en redes sociales" if is_es() else "Copper Mountain Air on social media"
    items = []
    for name, href, path in SOCIAL:
        label = f"Copper Mountain Air {on} {name}" if is_es() else f"Copper Mountain Air on {name}"
        items.append(
            f'<a href="{href}" target="_blank" rel="noopener" aria-label="{label}">'
            f'<svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">{path}</svg></a>'
        )
    return f'<nav class="social social-links" aria-label="{group}">{"".join(items)}</nav>'


STORE_TRADEMARK_LINE = (
    "Copper Mountain Air® and the mountain logo are registered trademarks of Copper Mountain Air, LLC."
)


def footer(p, trademark_line=None):
    if is_es():
        blurb = "Combustible, FBO y carga en el Aeropuerto Internacional de Nogales (KOLS), al servicio de Nogales y el condado de Santa Cruz, Arizona."
        visit, contact, explore = "Visítanos", "Contacto", "Explorar"
        send = "Enviar un mensaje"
        legal_note = "El servicio de chárter bajo demanda estará disponible pronto y aún no se ofrece."
        privacy = "Privacidad"
        hours = hours_html()
        links = (
            f'<li><a href="{LP}services.html">Servicios</a></li>'
            f'<li><a href="{LP}fuel-fbo.html">Combustible y FBO</a></li>'
            f'<li><a href="{LP}weather.html">Clima</a></li>'
            f'<li><a href="{LP}notams.html">NOTAMs</a></li>'
            f'<li><a href="{LP}flight-training.html">Instrucción de vuelo</a></li>'
            f'<li><a href="{LP}cargo.html">Carga</a></li>'
            f'<li><a href="{LP}charter.html">Chárter</a></li>'
            f'<li><a href="{LP}trip-request.html">Solicite una cotización</a></li>'
            f'<li><a href="{LP}about.html">Nosotros</a></li>'
            f'<li><a href="{LP}gallery.html">Galería</a></li>'
            f'<li><a href="{LP}blog/index.html">Blog</a></li>'
            f'<li><a href="{LP}store.html">Tienda</a></li>'
        )
        send_li = f'<li><a href="{LP}contact.html">{send}</a></li><li><a href="{LP}trip-request.html">Solicite un viaje / cotización</a></li>'
    else:
        blurb = "Fuel, FBO and cargo at Nogales International Airport (KOLS), serving Nogales and Santa Cruz County, Arizona."
        visit, contact, explore = "Visit", "Contact", "Explore"
        legal_note = "On-demand charter is coming soon and is not yet offered."
        privacy = "Privacy"
        hours = HOURS_HTML
        links = (
            f'<li><a href="{p}services.html">Services</a></li>'
            f'<li><a href="{p}fuel-fbo.html">Fuel &amp; FBO</a></li>'
            f'<li><a href="{p}weather.html">Weather</a></li>'
            f'<li><a href="{p}notams.html">NOTAMs</a></li>'
            f'<li><a href="{p}flight-training.html">Flight training</a></li>'
            f'<li><a href="{p}cargo.html">Cargo</a></li>'
            f'<li><a href="{p}charter.html">Charter</a></li>'
            f'<li><a href="{p}trip-request.html">Request a quote</a></li>'
            f'<li><a href="{p}about.html">About</a></li>'
            f'<li><a href="{p}gallery.html">Gallery</a></li>'
            f'<li><a href="{p}blog/index.html">Blog</a></li>'
            f'<li><a href="{p}store.html">Store</a></li>'
        )
        send_li = f'<li><a href="{p}contact.html">Send a message</a></li><li><a href="{p}trip-request.html">Request a trip / quote</a></li>'
    tm = f'\n  <p class="trademark-note">{trademark_line}</p>' if trademark_line else ""
    return f"""</main>
<footer class="site-footer"><div class="wrap">
  <div class="cols">
    <div><img src="{p}assets/img/logo-stacked-light.svg" alt="Copper Mountain Air" width="138" height="120" loading="lazy" style="height:120px;width:auto;margin-bottom:1rem">
      <p>{blurb}</p>
      {social_links()}</div>
    <div><h3>{visit}</h3><p>Copper Mountain Air, LLC<br>Nogales International Airport (KOLS)<br>{STREET}<br>Nogales, AZ 85621</p></div>
    <div><h3>{contact}</h3><ul><li>{"Teléfono" if is_es() else "Phone"}: {PHONE_LINK}</li><li><a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a></li><li>{"Horario" if is_es() else "Hours"}: {hours}</li>{send_li}</ul></div>
    <div><h3>{explore}</h3><ul>{links}</ul></div>
  </div>
  <div class="legal"><span>© 2026 Copper Mountain Air, LLC</span><span>{legal_note}</span><a href="{LP}privacy.html">{privacy}</a></div>{tm}
</div></footer>
<script src="{asset_href(p, 'assets/js/site.js')}" defer></script>
<script src="{asset_href(p, 'assets/js/lightbox.js')}" defer></script>
</body>
</html>
"""


def is_external_href(href):
    """True for http(s) links that leave coppermountainair.com."""
    if not href:
        return False
    href = html.unescape(href).strip()
    if href.startswith(("#", "/", "mailto:", "tel:", "sms:", "javascript:", "foreflightmobile:", "garminpilot:")):
        return False
    if not re.match(r"^(https?:)?//", href, re.I):
        return False
    if re.search(r"https?://(www\.)?coppermountainair\.com(?!\w)", href, re.I):
        return False
    return True

def decorate_external_links(s):
    """Ensure external <a> tags open in a new tab with noopener noreferrer."""
    def repl(m):
        attrs = m.group(1)
        href_m = re.search(r"\bhref\s*=\s*(\"([^\"]*)\"|'([^']*)')", attrs, re.I)
        if not href_m:
            return m.group(0)
        href = href_m.group(2) if href_m.group(2) is not None else href_m.group(3)
        if not is_external_href(href):
            return m.group(0)
        if re.search(r"\btarget\s*=", attrs, re.I):
            attrs = re.sub(r"\btarget\s*=\s*(\"([^\"]*)\"|'([^']*)')", 'target="_blank"', attrs, count=1, flags=re.I)
        else:
            attrs += ' target="_blank"'
        rel_m = re.search(r"\brel\s*=\s*(\"([^\"]*)\"|'([^']*)')", attrs, re.I)
        if rel_m:
            existing = (rel_m.group(2) or rel_m.group(3) or "").split()
            lower = {x.lower() for x in existing}
            for token in ("noopener", "noreferrer"):
                if token not in lower:
                    existing.append(token)
            rel = " ".join(existing)
            attrs = re.sub(r"\brel\s*=\s*(\"([^\"]*)\"|'([^']*)')", f'rel="{rel}"', attrs, count=1, flags=re.I)
        else:
            attrs += ' rel="noopener noreferrer"'
        return f"<a{attrs}>"
    return re.sub(r"<a\b([^>]*?)>", repl, s, flags=re.I)

def page(path, title, desc, body, extra_ld=None, og_type="website", og_img=None, og_w=1200, og_h=630, lang="en"):
    global LANG, LP
    if lang == "es" and not path.startswith("es/"):
        path = "es/" + path
    LANG = lang
    p = "../" * path.count("/")
    depth = path.count("/") - (1 if path.startswith("es/") else 0)
    LP = "../" * depth
    store_tm = STORE_TRADEMARK_LINE if path.endswith("store.html") else None
    out = head(title, desc, path, p, extra_ld, og_type, og_img, og_w, og_h) + "\n" + header(path, p) + "\n" + body(p) + "\n" + footer(p, trademark_line=store_tm)
    site_js_tag = f'<script src="{asset_href(p, "assets/js/site.js")}" defer></script>\n'
    js = "".join(f'<script src="{asset_href(p, s)}" defer></script>\n' for s in PAGE_JS.get(en_path(path), []))
    if js: out = out.replace(site_js_tag, site_js_tag + js, 1)
    out = decorate_external_links(out)
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(out)
    PAGES.append(path)

PAGES = []
ARROW = '<span class="arrow" aria-hidden="true">→</span>'

def page_hero(eyebrow, h1, lede, badge=""):
    return f'<div class="page-hero"><div class="wrap">{badge}<p class="eyebrow">{eyebrow}</p><h1>{h1}</h1><p>{lede}</p></div></div>'

def cta(p, h=None, t=None):
    if h is None:
        h = "¿Necesita combustible, un lugar en rampa o una cotización de flete?" if is_es() else "Need fuel, a ramp spot or a freight quote?"
    if t is None:
        t = "Cuéntenos qué necesita y le responderemos." if is_es() else "Tell us what you need and we'll get back to you."
    label = "Contáctenos" if is_es() else "Contact us"
    quote = "Solicite un viaje / cotización" if is_es() else "Request a trip / quote"
    return f'<section><div class="wrap"><div class="cta-band reveal"><div><h2>{h}</h2><p>{t}</p></div><div style="display:flex;gap:.6rem;flex-wrap:wrap"><a class="btn btn-dark" href="{LP}contact.html">{label} {ARROW}</a><a class="btn" href="{LP}trip-request.html">{quote} {ARROW}</a></div></div></div></section>'

AIRNAV = 'https://www.airnav.com/airport/KOLS'
# Official FAA Defense Internet NOTAM Service query, pre-filled for KOLS.
NOTAMS = "https://www.notams.faa.gov/dinsQueryWeb/queryRetrievalMapAction.do?reportType=Report&retrieveLocId=KOLS&actionType=notamRetrievalByICAOs&submit=View+NOTAMs"
# Nogales VOR/DME (OLS) 114.65, at field: AirNav navaid page and FAA Chart Supplement SW p. 68, both effective 29 Oct 2026. Type is VOR/DME (not VORTAC).
AIRPORT_FACTS = f"""<div class="facts reveal">
 <div class="fact"><span class="k">Runway</span><span class="v">4/22</span><span class="s">7,200 × 100 ft asphalt</span></div>
 <div class="fact"><span class="k">Elevation</span><span class="v">3,955 ft</span><span class="s">MSL, surveyed</span></div>
 <div class="fact"><span class="k">CTAF / UNICOM</span><span class="v">122.8</span><span class="s">Non-towered field</span></div>
 <div class="fact"><span class="k">ASOS</span><span class="v">121.125</span><span class="s">Weather</span></div>
 <div class="fact"><span class="k">Nogales VOR/DME</span><span class="v">114.65</span><span class="s">Ident OLS, at field</span></div>
 <div class="fact"><span class="k">Fuel on field</span><span class="v">Jet A · 100LL</span><span class="s">From Copper Mountain Air</span></div>
 <div class="fact"><span class="k">Status</span><span class="v">Airport of entry</span><span class="s">International, per FAA data</span></div>
</div>
<p class="source">Source: FAA airport data via <a href="{AIRNAV}" rel="noopener">AirNav (KOLS)</a>, effective 29 Oct 2026. Not for navigation. Check current <a href="{NOTAMS}" target="_blank" rel="noopener">KOLS NOTAMs on the FAA site</a>.</p>"""


def airport_facts():
    if not is_es():
        return AIRPORT_FACTS
    return f"""<div class="facts reveal">
 <div class="fact"><span class="k">Pista</span><span class="v">4/22</span><span class="s">7,200 × 100 ft de asfalto</span></div>
 <div class="fact"><span class="k">Elevación</span><span class="v">3,955 ft</span><span class="s">MSL, levantada</span></div>
 <div class="fact"><span class="k">CTAF / UNICOM</span><span class="v">122.8</span><span class="s">Aeródromo sin torre</span></div>
 <div class="fact"><span class="k">ASOS</span><span class="v">121.125</span><span class="s">Meteorología</span></div>
 <div class="fact"><span class="k">Nogales VOR/DME</span><span class="v">114.65</span><span class="s">Ident OLS, en el campo</span></div>
 <div class="fact"><span class="k">Combustible en el campo</span><span class="v">Jet A · 100LL</span><span class="s">Con Copper Mountain Air</span></div>
 <div class="fact"><span class="k">Estatus</span><span class="v">Aeropuerto de entrada</span><span class="s">Internacional, según datos de la FAA</span></div>
</div>
<p class="source">Fuente: datos de aeropuerto de la FAA a través de <a href="{AIRNAV}" rel="noopener">AirNav (KOLS)</a>, vigentes al 29 de oct. de 2026. No usar para navegación. Consulte los <a href="{NOTAMS}" target="_blank" rel="noopener">NOTAM vigentes de KOLS en el sitio de la FAA</a>.</p>"""

def notams_panel():
    if is_es():
        return f"""
<div class="kols-notams reveal" id="notams" data-endpoint="{NOTAMS_ENDPOINT}" data-official="{NOTAMS}">
  <div class="fuel-notam-banner" data-notams="fuel-banner" hidden></div>
  <h3>NOTAM activos para KOLS</h3>
  <p class="notams-updated" data-notams="updated" hidden></p>
  <p class="notams-status" data-notams="status">Cargando los NOTAM vigentes de KOLS…</p>
  <ul class="notam-list" data-notams="list"></ul>
  <p class="notams-more" data-notams="more-wrap" hidden><button type="button" class="notams-toggle" data-notams="toggle" aria-expanded="false">Ver todos los NOTAM</button></p>
  <p class="source">No usar para planificación de vuelo: verifique con las fuentes oficiales de la FAA. <a href="{NOTAMS}" target="_blank" rel="noopener">Ver los NOTAM de KOLS en el sitio de la FAA</a>.</p>
</div>
"""
    return f"""
<div class="kols-notams reveal" id="notams" data-endpoint="{NOTAMS_ENDPOINT}" data-official="{NOTAMS}">
  <div class="fuel-notam-banner" data-notams="fuel-banner" hidden></div>
  <h3>Active NOTAMs for KOLS</h3>
  <p class="notams-updated" data-notams="updated" hidden></p>
  <p class="notams-status" data-notams="status">Loading current KOLS NOTAMs…</p>
  <ul class="notam-list" data-notams="list"></ul>
  <p class="notams-more" data-notams="more-wrap" hidden><button type="button" class="notams-toggle" data-notams="toggle" aria-expanded="false">Show all NOTAMs</button></p>
  <p class="source">Not for flight planning — verify with official FAA sources. <a href="{NOTAMS}" target="_blank" rel="noopener">View KOLS NOTAMs on the FAA site</a>.</p>
</div>
"""

FUEL_PRICES = f'Current Jet A and 100LL prices are posted on <a href="{AIRNAV}" rel="noopener">AirNav</a>.'

def _days(n):
    n = float(n)
    return str(int(n)) if n == int(n) else f"{n:.1f}"

def climate_panel():
    data = json.load(open(os.path.join(ROOT, "assets", "data", "kols-climatology.json")))
    a = data["averageDaysPerYear"]
    months_es = {"Jan":"Ene","Feb":"Feb","Mar":"Mar","Apr":"Abr","May":"May","Jun":"Jun","Jul":"Jul","Aug":"Ago","Sep":"Sep","Oct":"Oct","Nov":"Nov","Dec":"Dic"}
    cat_labels = (("VFR", "Días VFR al año"), ("MVFR", "Días MVFR al año"), ("IFR", "Días IFR al año"), ("LIFR", "Días LIFR al año")) if is_es() else (("VFR", "VFR days / year"), ("MVFR", "MVFR days / year"), ("IFR", "IFR days / year"), ("LIFR", "LIFR days / year"))
    cats = []
    for key, label in cat_labels:
        cats.append(f'<div class="climate-cat" data-cat="{key}"><div class="climate-num">{_days(a[key])}</div><div class="climate-lbl">{label}</div></div>')
    cols = []
    for m in data["monthly"]:
        name = months_es.get(m["name"], m["name"]) if is_es() else m["name"]
        segs = []
        for key, cls in (("LIFR", "lifr"), ("IFR", "ifr"), ("MVFR", "mvfr"), ("VFR", "vfr")):
            h = max(0.0, float(m[key]) / 31.0 * 100.0)
            if h <= 0:
                continue
            unit = "días" if is_es() else "days"
            colors = {"lifr": "#d946ef", "ifr": "#ef4444", "mvfr": "#3b82f6", "vfr": "#22c55e"}
            segs.append(f'<span class="bar {cls}" style="height:{h:.2f}%;flex-grow:{h:.2f};background:{colors[cls]}" title="{name} {key} {_days(m[key])} {unit}"></span>')
        cols.append(f'<div class="climate-col"><div class="bars">{"".join(segs)}</div><span class="mo">{name}</span></div>')
    rows = []
    for m in data["monthly"]:
        name = months_es.get(m["name"], m["name"]) if is_es() else m["name"]
        rows.append(
            "<tr>"
            f'<th scope="row">{name}</th>'
            f'<td class="c-vfr">{_days(m["VFR"])}</td>'
            f'<td class="c-mvfr">{_days(m["MVFR"])}</td>'
            f'<td class="c-ifr">{_days(m["IFR"])}</td>'
            f'<td class="c-lifr">{_days(m["LIFR"])}</td>'
            f'<td>{_days(m["clear"])}</td>'
            f'<td>{_days(m["cloudy"])}</td>'
            "</tr>"
        )
    years = html.escape(data["yearLabel"])
    src_name = html.escape(data["source"])
    src_url = html.escape(data["sourceUrl"], quote=True)
    if is_es():
        method = (
            "La categoría de vuelo de un día es la categoría más restrictiva de la FAA entre las observaciones horarias rutinarias del ASOS de 7:00 a.m. a 7:00 p.m., hora de Arizona "
            "(America/Phoenix; LIFR &gt; IFR &gt; MVFR &gt; VFR). Categorías de la FAA: VFR es techo por encima de 3,000 ft y visibilidad por encima de 5 SM; "
            "MVFR es techo de 1,000–3,000 ft o visibilidad de 3–5 SM; IFR es techo de 500 a menos de 1,000 ft o visibilidad de 1 a menos de 3 SM; "
            "LIFR es techo por debajo de 500 ft o visibilidad por debajo de 1 SM. Se omiten los días sin una observación usable de visibilidad diurna, por lo que los totales anuales suman un poco menos de 365. "
            "Un día se cuenta como despejado o soleado si más de la mitad de esas observaciones diurnas son CLR, SKC o FEW; de lo contrario se cuenta como nublado (SCT, BKN, OVC o VV)."
        )
        outage = "Las cifras son días observados sin escalar, así que los años con interrupciones del ASOS (en particular huecos en 2022) suman un poco menos de 365. Solo para conciencia situacional, no para planificación de vuelo."
        return (
            f'<div class="wx-climate" id="climatology">'
            f'<div class="section-head reveal">'
            f'<p class="eyebrow">Climatología de KOLS &middot; {years}</p>'
            f'<h2>¿Con qué frecuencia se puede volar?</h2>'
            f'<p>Promedio de días al año en cada categoría de vuelo de la FAA, a partir de seis años completos de observaciones horarias oficiales del ASOS en el Aeropuerto Internacional de Nogales.</p>'
            f'</div>'
            f'<div class="climate-cats">{"".join(cats)}</div>'
            f'<div class="climate-sky">'
            f'<div><span class="climate-num">{_days(a["clear"])}</span> <span class="climate-lbl">días despejados / soleados al año</span></div>'
            f'<div><span class="climate-num">{_days(a["cloudy"])}</span> <span class="climate-lbl">días nublados al año</span></div>'
            f'</div>'
            f'<p class="wx-now-kicker" style="margin:0 0 .55rem">Promedio de días al mes</p>'
            f'<div class="climate-chart" aria-hidden="true">{"".join(cols)}</div>'
            f'<ul class="climate-legend" aria-hidden="true">'
            f'<li><i style="background:var(--vfr)"></i>VFR</li>'
            f'<li><i style="background:var(--mvfr)"></i>MVFR</li>'
            f'<li><i style="background:var(--ifr)"></i>IFR</li>'
            f'<li><i style="background:var(--lifr)"></i>LIFR</li>'
            f'</ul>'
            f'<table class="climate-table">'
            f'<caption class="visually-hidden">Promedio de días al mes en KOLS por categoría de vuelo y cobertura del cielo, {years}</caption>'
            f'<thead><tr><th>Mes</th><th>VFR</th><th>MVFR</th><th>IFR</th><th>LIFR</th><th>Despejado</th><th>Nublado</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
            f'<p class="wx-foot">{method} Fuente: <a href="{src_url}" target="_blank" rel="noopener">{src_name}</a>. '
            f'{outage}</p></div>'
        )
    method = html.escape(data["method"])
    return (
        f'<div class="wx-climate" id="climatology">'
        f'<div class="section-head reveal">'
        f'<p class="eyebrow">KOLS climatology &middot; {years}</p>'
        f'<h2>How often is it flyable?</h2>'
        f'<p>Average days per year in each FAA flight category, from six full years of official hourly ASOS observations at Nogales International.</p>'
        f'</div>'
        f'<div class="climate-cats">{"".join(cats)}</div>'
        f'<div class="climate-sky">'
        f'<div><span class="climate-num">{_days(a["clear"])}</span> <span class="climate-lbl">clear / sunny days per year</span></div>'
        f'<div><span class="climate-num">{_days(a["cloudy"])}</span> <span class="climate-lbl">cloudy days per year</span></div>'
        f'</div>'
        f'<p class="wx-now-kicker" style="margin:0 0 .55rem">Average days per month</p>'
        f'<div class="climate-chart" aria-hidden="true">{"".join(cols)}</div>'
        f'<ul class="climate-legend" aria-hidden="true">'
        f'<li><i style="background:var(--vfr)"></i>VFR</li>'
        f'<li><i style="background:var(--mvfr)"></i>MVFR</li>'
        f'<li><i style="background:var(--ifr)"></i>IFR</li>'
        f'<li><i style="background:var(--lifr)"></i>LIFR</li>'
        f'</ul>'
        f'<table class="climate-table">'
        f'<caption class="visually-hidden">Average days per month at KOLS by flight category and sky cover, {years}</caption>'
        f'<thead><tr><th>Month</th><th>VFR</th><th>MVFR</th><th>IFR</th><th>LIFR</th><th>Clear</th><th>Cloudy</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
        f'<p class="wx-foot">{method} Source: <a href="{src_url}" target="_blank" rel="noopener">{src_name}</a>. '
        f'Figures are unscaled observed days, so years with ASOS outages (notably gaps in 2022) sum to a little under 365. '
        f'For situational awareness only — not for flight planning.</p></div>'
    )

def wx_now_and_radar():
    if is_es():
        return (
            '<div class="wx-now-grid">'
            '<article class="wx-now glass" aria-label="Clima actual en KOLS">'
            '<div class="wx-now-top">'
            '<div class="wx-icon" data-wx="icon" aria-hidden="true"></div>'
            '<div>'
            '<p class="wx-now-kicker">Ahora en KOLS</p>'
            '<div class="wx-badge" data-wx="cat">—</div>'
            '<p class="wx-now-time">Observado <span data-wx="time">—</span></p>'
            '</div></div>'
            '<ul class="wx-now-stats">'
            '<li><span>Viento</span><b data-wx="wind">—</b></li>'
            '<li><span>Visibilidad</span><b><span data-wx="vis">—</span> SM</b></li>'
            '<li><span>Cielo / techo</span><b data-wx="sky">—</b></li>'
            '<li><span>Temperatura</span><b data-wx="temp">—</b></li>'
            '<li><span>Altímetro</span><b data-wx="alt">—</b></li>'
            '<li><span>Altitud de densidad</span><b data-wx="da">—</b></li>'
            '</ul>'
            '<pre class="wx-now-raw"><code data-wx="metar">Cargando el METAR más reciente de KOLS…</code></pre>'
            '</article>'
            '<div class="wx-radar glass">'
            '<h3>Radar meteorológico <small>Centrado en Nogales</small></h3>'
            '<div id="wx-radar-map" role="region" aria-label="Radar meteorológico centrado en Nogales"></div>'
            '<p class="wx-foot">Imágenes de radar de <a href="https://www.rainviewer.com/" target="_blank" rel="noopener">RainViewer</a>; se cargan al llegar a este mapa. Solo para conciencia situacional, no para planificación de vuelo.</p>'
            '</div></div>'
        )
    return (
        '<div class="wx-now-grid">'
        '<article class="wx-now glass" aria-label="Current KOLS weather">'
        '<div class="wx-now-top">'
        '<div class="wx-icon" data-wx="icon" aria-hidden="true"></div>'
        '<div>'
        '<p class="wx-now-kicker">Now at KOLS</p>'
        '<div class="wx-badge" data-wx="cat">—</div>'
        '<p class="wx-now-time">Observed <span data-wx="time">—</span></p>'
        '</div></div>'
        '<ul class="wx-now-stats">'
        '<li><span>Wind</span><b data-wx="wind">—</b></li>'
        '<li><span>Visibility</span><b><span data-wx="vis">—</span> SM</b></li>'
        '<li><span>Sky / ceiling</span><b data-wx="sky">—</b></li>'
        '<li><span>Temperature</span><b data-wx="temp">—</b></li>'
        '<li><span>Altimeter</span><b data-wx="alt">—</b></li>'
        '<li><span>Density alt</span><b data-wx="da">—</b></li>'
        '</ul>'
        '<pre class="wx-now-raw"><code data-wx="metar">Loading the latest KOLS METAR…</code></pre>'
        '</article>'
        '<div class="wx-radar glass">'
        '<h3>Weather radar <small>Centered on Nogales</small></h3>'
        '<div id="wx-radar-map" role="region" aria-label="Weather radar centered on Nogales"></div>'
        '<p class="wx-foot">Radar imagery from <a href="https://www.rainviewer.com/" target="_blank" rel="noopener">RainViewer</a>, loaded when you scroll to this map. For situational awareness only — not for flight planning.</p>'
        '</div></div>'
    )

def conditions_section():
    """Live ASOS panel, radar, wind components, climatology and field frequencies."""
    wp = wingpoints()
    if is_es():
        return f"""
<section class="cockpit" id="conditions" aria-label="Condiciones en vivo de KOLS"><div class="wrap" id="wx" data-metar-endpoint="{METAR_ENDPOINT}">
  <div class="section-head reveal"><p class="eyebrow">Condiciones en vivo · ASOS de KOLS</p><h2>Lo que está haciendo el campo ahora mismo.</h2><p>Observaciones en vivo del ASOS del Aeropuerto Internacional de Nogales, actualizadas cada cinco minutos, con categoría de vuelo, componentes de viento en pista y altitud de densidad ya calculados para usted.</p></div>
  {wx_now_and_radar()}
  <div class="catbar" role="list" aria-label="Categorías de vuelo de la FAA">
    <div class="cat" role="listitem" data-cat="VFR"><b>VFR</b><span>Techo por encima de 3,000 ft y visibilidad por encima de 5 SM</span></div>
    <div class="cat" role="listitem" data-cat="MVFR"><b>MVFR</b><span>Techo de 1,000–3,000 ft o visibilidad de 3–5 SM</span></div>
    <div class="cat" role="listitem" data-cat="IFR"><b>IFR</b><span>Techo de 500 a menos de 1,000 ft o visibilidad de 1 a menos de 3 SM</span></div>
    <div class="cat" role="listitem" data-cat="LIFR"><b>LIFR</b><span>Techo por debajo de 500 ft o visibilidad por debajo de 1 SM</span></div>
  </div>
  <div class="panel-grid">
    <div class="glass"><h3>Viento en la pista 04/22 <small>Dibujado al norte magnético</small></h3>
      {wind_rose()}
      <div class="comps"><div><span>Preferida</span><b data-wx="rwy">—</b></div><div><span>Frontal / de cola</span><b data-wx="head">—</b></div><div><span>Viento de través</span><b data-wx="cross">—</b></div></div>
      <p class="comps-sub" data-wx="rwy-sub"></p>
    </div>
    <div class="glass"><h3>Lecturas del ASOS <small data-wx="ago"></small></h3>
      <div class="readouts">
        <div class="ro"><span>Viento</span><b data-wx="wind">—</b><small data-wx="wind-sub">&nbsp;</small></div>
        <div class="ro"><span>Visibilidad</span><b><span data-wx="vis">—</span> SM</b><small>Millas estatutarias</small></div>
        <div class="ro"><span>Cielo / techo</span><b data-wx="sky">—</b><small data-wx="sky-sub">&nbsp;</small></div>
        <div class="ro"><span>Temperatura</span><b data-wx="temp">—</b><small data-wx="dew">&nbsp;</small></div>
        <div class="ro"><span>Altímetro</span><b data-wx="alt">—</b><small data-wx="alt-sub">inHg</small></div>
        <div class="ro hl"><span>Altitud de densidad</span><b data-wx="da">—</b><small data-wx="da-sub">A partir de la elevación del campo, el altímetro y la temperatura</small></div>
      </div>
      <div class="metar">
        <div><code data-wx="metar">Cargando el METAR más reciente de KOLS…</code><div class="meta">Observado <b data-wx="time">—</b> · <span data-wx="status"></span> <span data-wx="src"></span></div><div class="meta" data-wx="sample"></div></div>
        <div class="btns"><button class="mbtn" type="button" id="wx-refresh">↻ Actualizar</button><button class="mbtn" type="button" id="wx-copy">Copiar METAR</button><a class="mbtn" href="https://aviationweather.gov/data/metar/?ids=KOLS&amp;hours=0&amp;include_taf=yes" target="_blank" rel="noopener">AviationWeather.gov</a></div>
      </div>
    </div>
  </div>
  {climate_panel()}
  <div class="infocard">
    <div class="glass"><h3>Campo de KOLS <small>FAA Chart Supplement, ciclo del 29 de oct. de 2026</small></h3>
      <dl class="dl">
        <dt>Pista</dt><dd><b>04/22</b> · 7,200 × 100 ft de asfalto · 1.6% de subida hacia el noreste · rumbos magnéticos 037° / 217°</dd>
        <dt>Iluminación</dt><dd>Luces de pista de intensidad media (MIRL), activadas por el piloto en CTAF 122.8 · REIL en ambos extremos · faro rotatorio</dd>
        <dt>Pendiente de planeo</dt><dd>PAPI de 4 luces a la izquierda: 3.0° pista 04, 4.0° pista 22</dd>
        <dt>Circuito</dt><dd>Tráfico a la izquierda en ambas pistas · la pista 22 es la de viento en calma · umbral de la pista 22 desplazado 899 ft · toma y despegue no autorizada en la pista 04</dd>
        <dt>Elevación</dt><dd>3,955 ft MSL (levantada) · variación 9° E</dd>
        <dt>Aproximaciones</dt><dd>RNAV (GPS)-A · VOR-B · Nogales VOR/DME (OLS) 114.65 en el campo</dd>
        <dt>En el campo</dt><dd>Phillips 66 Jet A y 100LL, servicio completo de Copper Mountain Air · {wp} · atención de 7 a.m. a 7 p.m.</dd>
        <dt>Entrada</dt><dd>Aeropuerto internacional de entrada (U.S. Customs and Border Protection)</dd>
      </dl>
    </div>
    <div class="glass"><h3>Frecuencias y teléfonos</h3>
      <div class="freqs">
        <div class="freq"><span>ASOS</span><b>121.125</b><small><a href="tel:+15202879332">520-287-9332</a></small></div>
        <div class="freq"><span>CTAF / UNICOM</span><b>122.8</b><small>Iluminación controlada por el piloto</small></div>
        <div class="freq"><span>Nogales VOR/DME</span><b>114.65</b><small>Ident OLS, en el campo</small></div>
        <div class="freq"><span>Tucson App / Dep</span><b>118.75</b><small>Autorización: <a href="tel:+15208296121">520-829-6121</a></small></div>
        <div class="freq"><span>Prescott Radio</span><b>122.4</b><small>RCO · cerrar planes de vuelo</small></div>
      </div>
      <p class="wx-foot">Meteorología: ASOS de la FAA a través de <a href="https://aviationweather.gov/data/metar/?ids=KOLS&amp;hours=0&amp;include_taf=yes" target="_blank" rel="noopener">AviationWeather.gov</a>, la <a href="https://www.weather.gov/documentation/services-web-api" target="_blank" rel="noopener">API del National Weather Service</a> y el <a href="https://mesonet.agron.iastate.edu/" target="_blank" rel="noopener">Iowa Environmental Mesonet</a>. Datos del aeropuerto: FAA Chart Supplement y <a href="{AIRNAV}" target="_blank" rel="noopener">AirNav KOLS</a>. Solo para conciencia situacional, no para planificación de vuelo. No usar para navegación; obtenga un briefing oficial antes de cada vuelo.</p>
    </div>
  </div>
</div></section>
"""
    return f"""
<section class="cockpit" id="conditions" aria-label="Live KOLS conditions"><div class="wrap" id="wx" data-metar-endpoint="{METAR_ENDPOINT}">
  <div class="section-head reveal"><p class="eyebrow">Live conditions · KOLS ASOS</p><h2>What the field is doing right now.</h2><p>Live observations from the Nogales International ASOS, refreshed every five minutes, with flight category, runway wind components and density altitude worked out for you.</p></div>
  {wx_now_and_radar()}
  <div class="catbar" role="list" aria-label="FAA flight categories">
    <div class="cat" role="listitem" data-cat="VFR"><b>VFR</b><span>Ceiling above 3,000 ft and visibility above 5 SM</span></div>
    <div class="cat" role="listitem" data-cat="MVFR"><b>MVFR</b><span>Ceiling 1,000–3,000 ft or visibility 3–5 SM</span></div>
    <div class="cat" role="listitem" data-cat="IFR"><b>IFR</b><span>Ceiling 500 to below 1,000 ft or visibility 1 to below 3 SM</span></div>
    <div class="cat" role="listitem" data-cat="LIFR"><b>LIFR</b><span>Ceiling below 500 ft or visibility below 1 SM</span></div>
  </div>
  <div class="panel-grid">
    <div class="glass"><h3>Runway 04/22 wind <small>Drawn to magnetic north</small></h3>
      {wind_rose()}
      <div class="comps"><div><span>Favored</span><b data-wx="rwy">—</b></div><div><span>Head / tail</span><b data-wx="head">—</b></div><div><span>Crosswind</span><b data-wx="cross">—</b></div></div>
      <p class="comps-sub" data-wx="rwy-sub"></p>
    </div>
    <div class="glass"><h3>ASOS readouts <small data-wx="ago"></small></h3>
      <div class="readouts">
        <div class="ro"><span>Wind</span><b data-wx="wind">—</b><small data-wx="wind-sub">&nbsp;</small></div>
        <div class="ro"><span>Visibility</span><b><span data-wx="vis">—</span> SM</b><small>Statute miles</small></div>
        <div class="ro"><span>Sky / ceiling</span><b data-wx="sky">—</b><small data-wx="sky-sub">&nbsp;</small></div>
        <div class="ro"><span>Temperature</span><b data-wx="temp">—</b><small data-wx="dew">&nbsp;</small></div>
        <div class="ro"><span>Altimeter</span><b data-wx="alt">—</b><small data-wx="alt-sub">inHg</small></div>
        <div class="ro hl"><span>Density altitude</span><b data-wx="da">—</b><small data-wx="da-sub">From field elevation, altimeter and temperature</small></div>
      </div>
      <div class="metar">
        <div><code data-wx="metar">Loading the latest KOLS METAR…</code><div class="meta">Observed <b data-wx="time">—</b> · <span data-wx="status"></span> <span data-wx="src"></span></div><div class="meta" data-wx="sample"></div></div>
        <div class="btns"><button class="mbtn" type="button" id="wx-refresh">↻ Refresh</button><button class="mbtn" type="button" id="wx-copy">Copy METAR</button><a class="mbtn" href="https://aviationweather.gov/data/metar/?ids=KOLS&amp;hours=0&amp;include_taf=yes" target="_blank" rel="noopener">AviationWeather.gov</a></div>
      </div>
    </div>
  </div>
  {climate_panel()}
  <div class="infocard">
    <div class="glass"><h3>KOLS airfield <small>FAA Chart Supplement, 29 Oct 2026 cycle</small></h3>
      <dl class="dl">
        <dt>Runway</dt><dd><b>04/22</b> · 7,200 × 100 ft asphalt · 1.6% up to the northeast · magnetic headings 037° / 217°</dd>
        <dt>Lighting</dt><dd>Medium-intensity runway lights (MIRL), pilot-activated on CTAF 122.8 · REIL both ends · rotating beacon</dd>
        <dt>Glidepath</dt><dd>4-light PAPI on the left: 3.0° Runway 04, 4.0° Runway 22</dd>
        <dt>Pattern</dt><dd>Left traffic both runways · Runway 22 is the calm-wind runway · Runway 22 threshold displaced 899 ft · Runway 04 touch-and-go not authorized</dd>
        <dt>Elevation</dt><dd>3,955 ft MSL (surveyed) · variation 9° E</dd>
        <dt>Approaches</dt><dd>RNAV (GPS)-A · VOR-B · Nogales VOR/DME (OLS) 114.65 on the field</dd>
        <dt>On field</dt><dd>Phillips 66 Jet A and 100LL, full service from Copper Mountain Air · {wp} · attended 7 a.m.–7 p.m.</dd>
        <dt>Entry</dt><dd>International airport of entry (U.S. Customs and Border Protection)</dd>
      </dl>
    </div>
    <div class="glass"><h3>Frequencies &amp; phones</h3>
      <div class="freqs">
        <div class="freq"><span>ASOS</span><b>121.125</b><small><a href="tel:+15202879332">520-287-9332</a></small></div>
        <div class="freq"><span>CTAF / UNICOM</span><b>122.8</b><small>Pilot-controlled lighting</small></div>
        <div class="freq"><span>Nogales VOR/DME</span><b>114.65</b><small>Ident OLS, at field</small></div>
        <div class="freq"><span>Tucson App / Dep</span><b>118.75</b><small>Clearance: <a href="tel:+15208296121">520-829-6121</a></small></div>
        <div class="freq"><span>Prescott Radio</span><b>122.4</b><small>RCO · close flight plans</small></div>
      </div>
      <p class="wx-foot">Weather: FAA ASOS via <a href="https://aviationweather.gov/data/metar/?ids=KOLS&amp;hours=0&amp;include_taf=yes" target="_blank" rel="noopener">AviationWeather.gov</a>, the <a href="https://www.weather.gov/documentation/services-web-api" target="_blank" rel="noopener">National Weather Service API</a> and the <a href="https://mesonet.agron.iastate.edu/" target="_blank" rel="noopener">Iowa Environmental Mesonet</a>. Airport data: FAA Chart Supplement and <a href="{AIRNAV}" target="_blank" rel="noopener">AirNav KOLS</a>. For situational awareness only. Not for navigation; get an official briefing before every flight.</p>
    </div>
  </div>
</div></section>
"""

def weather(p):
    if is_es():
        hero = page_hero(
            "Clima · Aeropuerto Internacional de Nogales · KOLS",
            "El clima en vivo en KOLS.",
            "Observaciones en vivo del ASOS del Aeropuerto Internacional de Nogales, con categoría de vuelo, radar, componentes de viento en pista, altitud de densidad y climatología VFR.",
        )
    else:
        hero = page_hero(
            "Weather · Nogales International · KOLS",
            "Live weather at KOLS.",
            "Live observations from the Nogales International ASOS, with flight category, radar, runway wind components, density altitude and VFR climatology.",
        )
    return hero + conditions_section()

def notams(p):
    if is_es():
        hero = page_hero(
            "NOTAM · Aeropuerto Internacional de Nogales · KOLS",
            "NOTAM vigentes en KOLS.",
            "Avisos a los aviadores (NOTAM) en vivo para el Aeropuerto Internacional de Nogales, con un enlace a la consulta oficial de la FAA.",
        )
        aria = "NOTAM de KOLS"
    else:
        hero = page_hero(
            "NOTAMs · Nogales International · KOLS",
            "Current NOTAMs at KOLS.",
            "Live Notices to Airmen (NOTAMs) for Nogales International Airport, plus a link to the official FAA query.",
        )
        aria = "KOLS NOTAMs"
    return hero + f"""
<section class="dark" aria-label="{aria}"><div class="wrap">
  {notams_panel()}
</div></section>
"""

def privacy(p):
    return page_hero("Privacy", "How we use this site.", "A short note on cookies, analytics and how to reach us.") + f"""
<section><div class="wrap" style="max-width:42rem">
  <p>Copper Mountain Air uses Google Analytics 4 to understand how visitors use coppermountainair.com — for example, which pages are read most often. Analytics cookies are not set until you accept the cookie notice, and we do not use advertising cookies or ads on this site.</p>
  <p>If you decline, the site still works; we simply will not measure your visit with Google Analytics. You can change your choice anytime with the buttons below, or by clearing this site's stored data in your browser.</p>
  <p>Questions about this notice can be sent to <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a>.</p>
  <p class="cookie-prefs">
    <button type="button" class="btn btn-primary" data-cookie="accept">Accept analytics</button>
    <button type="button" class="btn btn-ghost" data-cookie="decline">Decline analytics</button>
    <span class="cookie-pref-status" data-cookie="status"></span>
  </p>
</div></section>
"""

POSTS = []
UNLISTED = []
def kols_link(p, text):
    """Only link the KOLS guide once that post is published (or in a local --drafts build)."""
    if any(x["slug"] == "kols-pilot-guide" for x in POSTS):
        return f'<p style="margin-top:1.5rem"><a class="btn btn-ghost" href="{LP}blog/kols-pilot-guide.html">{text} {ARROW}</a></p>'
    return ""

def flight_plan_widget():
    """Deep links to plan a flight into KOLS. Formats documented in assets/js/flightplan.js."""
    sky_apt = "https://skyvector.com/airport/OLS/Nogales-International-Airport"
    if is_es():
        return f"""
<div class="flightplan reveal" id="plan-flight">
  <div class="flightplan-card">
    <p class="eyebrow">Planificación de vuelo</p>
    <h2>Planifique su vuelo a KOLS.</h2>
    <p>Ingrese su aeropuerto de salida para abrir una ruta al Aeropuerto Internacional de Nogales (KOLS) en ForeFlight, Garmin Pilot o SkyVector. Déjelo en blanco para abrir solo KOLS.</p>
    <form id="flightplan-form" class="flightplan-form" action="#plan-flight" method="get">
      <div class="field">
        <label for="dep-icao">Aeropuerto de salida <span class="hint">(ICAO, opcional)</span></label>
        <input id="dep-icao" name="dep" type="text" inputmode="text" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="8" placeholder="ej. KTUS" aria-describedby="dep-hint flightplan-error">
        <p id="dep-hint" class="hint">Use un identificador de 3 o 4 caracteres, como KTUS. El destino siempre es KOLS.</p>
        <p id="flightplan-error" class="flightplan-error" role="alert" hidden></p>
      </div>
      <div class="flightplan-actions">
        <a class="btn btn-primary" id="fp-foreflight" href="foreflightmobile://maps/search?q=KOLS">Abrir en ForeFlight</a>
        <a class="btn btn-dark" id="fp-garmin" href="garminpilot://airport?id=KOLS">Abrir en Garmin Pilot</a>
        <a class="btn btn-dark" id="fp-skyvector" href="{sky_apt}" target="_blank" rel="noopener">Abrir en SkyVector</a>
      </div>
    </form>
    <p class="note">ForeFlight se abre en la app en iPad/iPhone. Garmin Pilot se abre en la app en iPad, iPhone o Android. SkyVector se abre en el navegador, en cualquier dispositivo.</p>
    <p class="note">Garmin Pilot no publica un esquema oficial de URL; el enlace de ruta es un formato de uso común y puede no cargar en todas las versiones. Si no funciona, arme el plan en la app o use SkyVector. Estos enlaces son solo para planificación y no son un briefing ni un plan de vuelo presentado.</p>
  </div>
</div>"""
    return f"""
<div class="flightplan reveal" id="plan-flight">
  <div class="flightplan-card">
    <p class="eyebrow">Flight planning</p>
    <h2>Plan your flight to KOLS.</h2>
    <p>Enter your departure airport to open a route to Nogales International (KOLS) in ForeFlight, Garmin Pilot or SkyVector. Leave it blank to open KOLS on its own.</p>
    <form id="flightplan-form" class="flightplan-form" action="#plan-flight" method="get">
      <div class="field">
        <label for="dep-icao">Departure airport <span class="hint">(ICAO, optional)</span></label>
        <input id="dep-icao" name="dep" type="text" inputmode="text" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="8" placeholder="e.g. KTUS" aria-describedby="dep-hint flightplan-error">
        <p id="dep-hint" class="hint">Use a 3- or 4-character identifier, such as KTUS. Destination is always KOLS.</p>
        <p id="flightplan-error" class="flightplan-error" role="alert" hidden></p>
      </div>
      <div class="flightplan-actions">
        <a class="btn btn-primary" id="fp-foreflight" href="foreflightmobile://maps/search?q=KOLS">Open in ForeFlight</a>
        <a class="btn btn-dark" id="fp-garmin" href="garminpilot://airport?id=KOLS">Open in Garmin Pilot</a>
        <a class="btn btn-dark" id="fp-skyvector" href="{sky_apt}" target="_blank" rel="noopener">Open in SkyVector</a>
      </div>
    </form>
    <p class="note">ForeFlight opens in the app on iPad/iPhone. Garmin Pilot opens in the app on iPad, iPhone or Android. SkyVector opens in your browser on any device.</p>
    <p class="note">Garmin Pilot does not publish an official URL scheme; the route link is a commonly used format and may not load in every version. If it does not, enter the plan in the app or use SkyVector. These links are for planning only and are not a briefing or a filed flight plan.</p>
  </div>
</div>"""


def hero_status():
    """Compact fuel + NOTAM status cards for the homepage hero."""
    if is_es():
        group = "Precios de combustible y NOTAM de KOLS"
        fuel_k = "Combustible"
        fuel_fallback = "Precios actuales de Jet A y 100LL"
        notam_k = "NOTAM de KOLS"
        notam_meta = "Consultando avisos vigentes"
    else:
        group = "Fuel prices and KOLS NOTAMs"
        fuel_k = "Fuel"
        fuel_fallback = "Current Jet A and 100LL prices"
        notam_k = "KOLS NOTAMs"
        notam_meta = "Checking current notices"
    return f"""
    <div class="hero-status" role="group" aria-label="{group}">
      <a class="hero-status-card" href="{LP}fuel-fbo.html" data-fuel="badge" data-endpoint="{FUEL_ENDPOINT}">
        <span class="hero-status-k">{fuel_k}</span>
        <span class="hero-status-prices">
          <span class="hero-status-grade"><span class="g">100LL</span><strong data-fuel="badge-100ll">—</strong><span class="unit">/ gal</span></span>
          <span class="hero-status-grade"><span class="g">Jet A</span><strong data-fuel="badge-jeta">—</strong><span class="unit">/ gal</span></span>
        </span>
        <span class="hero-status-fallback" data-fuel="badge-text" hidden>{fuel_fallback}</span>
        <span class="hero-status-meta" data-fuel="badge-updated" hidden></span>
      </a>
      <a class="hero-status-card" id="hero-notams" href="{LP}notams.html" data-endpoint="{NOTAMS_ENDPOINT}">
        <span class="hero-status-k">{notam_k}</span>
        <span class="hero-status-value" data-notams-hero="count">—</span>
        <span class="hero-status-meta" data-notams-hero="label">{notam_meta}</span>
      </a>
    </div>"""

# ---------- HOME ----------
def home(p):
    return f"""
<section class="hero" aria-label="Introduction" style="padding:0">
  <div class="hero-media">{img("hero", p, eager=True, sizes="full")}</div>
  <div class="wrap hero-inner">
    <p class="eyebrow">Nogales International Airport · KOLS</p>
    <h1>Fuel, freight &amp; flight <span class="cu">on the border.</span></h1>
    <p class="lede">Copper Mountain Air keeps Southern Arizona moving: Jet A and Avgas on the ramp, FBO service at KOLS, Part 61 flight training, and air and ground cargo out of Nogales.</p>
    <div class="actions"><a class="btn btn-primary" href="{p}contact.html">Get in touch {ARROW}</a><a class="btn btn-ghost" href="{p}trip-request.html">Request a trip / quote</a><a class="btn btn-ghost" href="{p}fuel-fbo.html">Fuel &amp; FBO</a><a class="btn btn-ghost" href="#plan-flight">Plan your flight</a></div>
    {hero_status()}
    <div class="hero-strip"><span>Jet A</span><span>100LL Avgas</span><span>FBO</span><span>Flight training</span><span>Air &amp; ground cargo</span><span>Santa Cruz County, AZ</span></div>
  </div>
</section>

<section><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">What we do</p><h2>One stop at KOLS.</h2><p>Whether you're fueling up on a cross-country, parking for the night or moving a time-critical load, start here.</p></div>
  <div class="grid cards">
    <article class="card reveal"><div class="media">{img("fuel", p, sizes="card")}</div><div class="body"><span class="num">01</span><h3>Fuel</h3><p>Jet A and 100LL Avgas at Nogales International.</p><p class="note" data-fuel="card" data-endpoint="{FUEL_ENDPOINT}">{FUEL_PRICES}</p><a class="more" href="{p}fuel-fbo.html">Fuel details {ARROW}</a></div></article>
    <article class="card reveal"><div class="media">{img("fbo", p, sizes="card")}</div><div class="body"><span class="num">02</span><h3>FBO services</h3><p>Ground handling, ramp and tie-down parking, and hangar space on the field.</p><a class="more" href="{p}fuel-fbo.html#fbo">FBO services {ARROW}</a></div></article>
    <article class="card reveal"><div class="media">{img("cargo", p, sizes="card")}</div><div class="body"><span class="num">03</span><h3>Cargo &amp; freight</h3><p>Time-critical freight out of Nogales by air and ground, including on-demand expedited freight.</p><a class="more" href="{p}cargo.html">Cargo services {ARROW}</a> · <a class="more" href="{p}trip-request.html?service=cargo">Request a quote {ARROW}</a></div></article>
  </div>
</div></section>

<figure class="photo-band">{img("ramp-band", p, sizes="full")}<figcaption>Hangars at KOLS</figcaption></figure>

<section class="dark"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Flying in?</p><h2>Nogales International at a glance.</h2><p>A 7,200-foot runway at the foot of the Santa Cruz Valley, about 7 miles northeast of downtown Nogales.</p></div>
  {AIRPORT_FACTS}
  <p>Live <a href="{p}notams.html">KOLS NOTAMs</a> are on their own page. Always verify with official FAA sources before you fly.</p>
  {flight_plan_widget()}
  {kols_link(p, "Read the KOLS pilot guide")}
</div></section>

<section><div class="wrap split">
  <div class="frame reveal">{img("training", p)}</div>
  <div class="reveal"><p class="eyebrow">Flight training</p><h2>Learn to fly at KOLS.</h2>
    <p>FAA Part 61 single-engine flight training is available now at Nogales International Airport. Multi-engine training is arriving shortly, and FAA Part 141 flight school certification is in process.</p>
    <p>On-demand charter is coming soon and is not yet offered.</p>
    <p><a class="btn btn-dark" href="{p}contact.html?topic=Flight%20training">Start flight training {ARROW}</a></p>
    <p><a href="{p}flight-training.html">Flight training</a> · <a href="{p}cargo.html">Cargo</a> · <a href="{p}charter.html">Charter</a></p></div>
</div></section>
{cta(p)}
"""

def services(p):
    return page_hero("Services", "Built for the border.", "Fuel, FBO services and cargo at Nogales International Airport (KOLS), serving Nogales, Santa Cruz County and Southern Arizona.") + f"""
<section id="cargo"><div class="wrap split">
  <div class="frame reveal">{img("cargo-sign", p)}</div>
  <div class="reveal"><p class="eyebrow">Cargo &amp; freight</p><h2>Air and ground, on demand.</h2>
    <p>When a shipment can't wait, we move it. Copper Mountain Air handles time-critical freight out of Nogales by ground and coordinates air cargo at KOLS.</p>
    <ul class="checks">
      <li>Ground trucking across Southern Arizona and beyond</li>
      <li>On-demand expedited freight</li>
      <li>Air cargo coordination and ramp handling at KOLS</li>
    </ul>
    <p style="display:flex;gap:.6rem;flex-wrap:wrap"><a class="btn btn-dark" href="{p}cargo.html">Cargo &amp; fleet details {ARROW}</a><a class="btn" style="border-color:#d9c9b5;color:var(--ink)" href="{p}trip-request.html?service=cargo">Request a freight quote</a></p></div>
</div>
<div class="wrap" style="padding-top:0">
  <div class="section-head reveal"><p class="eyebrow">Fleet</p><h2>Our trucks.</h2><p>Two trucks for on-demand moves, from smaller van loads to dock-height freight.</p></div>
  <div class="grid cards">
    <article class="card reveal"><div class="body">
      <h3>Ford E-150 Cargo Van</h3>
      <ul class="checks">
        <li>Usable cargo length: 108 in (9 ft)</li>
        <li>Door opening width: approx. 55 in</li>
        <li>Max cargo height: 40 in</li>
        <li>Max payload: approx. 1,600 lbs</li>
      </ul>
    </div></article>
    <article class="card reveal"><div class="body">
      <h3>Hino 268 Box Truck</h3>
      <p>26-foot dock-height with liftgate</p>
      <ul class="checks">
        <li>Cargo box length: 26 ft (dock-height)</li>
        <li>Liftgate for ground-level loading and delivery</li>
        <li>GVWR: 25,999 lbs (16,500 lbs empty weight)</li>
        <li>Max payload: up to 9,499 lbs theoretical (actual usable payload accounts for driver, fuel, equipment, and axle limits)</li>
      </ul>
    </div></article>
  </div>
</div></section>
<section class="sand" id="fuel"><div class="wrap split rev">
  <div class="frame reveal">{img("fuel", p)}</div>
  <div class="reveal"><p class="eyebrow">Fuel</p><h2>Jet A and 100LL.</h2>
    <p>Both jet fuel and Avgas are available on the field at Nogales International.</p>
    <ul class="checks"><li>Full-service Jet A (including with additive)</li><li>Full-service 100LL Avgas</li><li>Phillips 66</li><li>{WINGPOINTS}</li><li>{FUEL_PRICES}</li></ul>
    <a class="btn btn-dark" href="{p}fuel-fbo.html">Fuel &amp; FBO details {ARROW}</a></div>
</div></section>
<section id="fbo"><div class="wrap split">
  <div class="frame reveal">{img("fbo", p)}</div>
  <div class="reveal"><p class="eyebrow">FBO</p><h2>Your stop at KOLS.</h2>
    <ul class="checks"><li>Aircraft ground handling</li><li>Ramp and tie-down parking</li><li>Hangar leasing — call or email for current availability and rates</li><li>Passenger terminal and pilot lounge with Wi-Fi, restrooms, coffee and refreshments, and a flight-planning desk</li></ul>
    <a class="btn btn-dark" href="{p}fuel-fbo.html#fbo">See FBO services {ARROW}</a></div>
</div></section>
<section id="training"><div class="wrap split">
  <div class="frame reveal">{img("training", p)}</div>
  <div class="reveal"><p class="eyebrow">Flight training</p><h2>Learn to fly at KOLS.</h2>
    <p>FAA Part 61 single-engine flight training is available now at Nogales International Airport.</p>
    <ul class="checks">
      <li>Part 61 single-engine training, available now</li>
      <li>Multi-engine training arriving shortly</li>
      <li>FAA Part 141 flight school certification in process</li>
    </ul>
    <a class="btn btn-dark" href="{p}flight-training.html">Flight training details {ARROW}</a></div>
</div></section>
<section class="dark" id="charter"><div class="wrap split">
  <div class="frame reveal">{img("charter", p)}</div>
  <div class="reveal"><span class="badge soon">Coming soon</span><p class="eyebrow">Charter</p><h2>On-demand charter from KOLS.</h2>
    <p>An FAA Part 135 on-demand charter program is in development and is not yet offered. Join the interest list and we'll reach out when the service opens.</p>
    <a class="btn btn-ghost" href="{p}charter.html">Charter updates {ARROW}</a></div>
</div></section>
{cta(p)}"""

def fuel_fbo(p):
    return page_hero("Fuel &amp; FBO · KOLS", "Fuel up at Nogales International.", "Jet A and 100LL Avgas, plus ramp, hangar and handling services at Nogales International Airport (KOLS).") + f"""
<section id="fuel"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Fuel</p><h2>Jet A &amp; 100LL.</h2><p>Live prices from our <a href="{AIRNAV}" rel="noopener">AirNav KOLS listing</a>.</p></div>
  <div class="fuel-notam-banner" data-notams="fuel-banner" data-endpoint="{NOTAMS_ENDPOINT}" hidden></div>
  <table class="price-table reveal" data-fuel="table" data-endpoint="{FUEL_ENDPOINT}"><thead><tr><th scope="col">Fuel</th><th scope="col">Service</th><th scope="col">Current price</th></tr></thead>
  <tbody><tr><td><strong>Jet A</strong> (including with additive)</td><td data-fuel="jeta-service">Full service</td><td data-fuel="jeta-price">Loading current price…</td></tr>
  <tr><td><strong>100LL Avgas</strong></td><td data-fuel="100ll-service">Full service</td><td data-fuel="100ll-price">Loading current price…</td></tr></tbody></table>
  <p class="note fuel-updated" data-fuel="updated">Prices are posted on <a href="{AIRNAV}" rel="noopener">AirNav</a>. If a price does not load, call {PHONE_LINK}.</p>
  <p class="note" style="margin-top:1rem">Phillips 66 · {WINGPOINTS} · Fuel hours: {HOURS} · {AFTER_HOURS} · Payment: {CARDS}.</p>
</div></section>
<section class="sand" id="fbo"><div class="wrap split">
  <div class="frame reveal">{img("fbo", p)}</div>
  <div class="reveal"><p class="eyebrow">FBO services</p><h2>Ramp, hangar &amp; handling.</h2>
    <ul class="checks"><li>Aircraft ground handling</li><li>Ramp and tie-down parking — call or email for current rates</li><li>Hangar leasing — call or email for current availability and rates</li><li>Passenger terminal and pilot lounge with Wi-Fi, restrooms, coffee and refreshments, and a flight-planning desk. We can also help with hotel and rental-car arrangements, and with catering.</li></ul>
    <a class="btn btn-dark" href="{p}contact.html?topic=FBO%20%2F%20ramp%20%2F%20hangar">Reserve a ramp spot or hangar {ARROW}</a></div>
</div></section>
<section class="dark"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Airport info</p><h2>KOLS for pilots.</h2></div>
  {AIRPORT_FACTS}
  <p>Live <a href="{p}notams.html">KOLS NOTAMs</a> are on their own page. Always verify with official FAA sources before you fly.</p>
  {flight_plan_widget()}
  {kols_link(p, "Full KOLS pilot guide")}
</div></section>
{cta(p, "Inbound to KOLS?", f"Let us know your ETA and fuel needs. Phone: {PHONE_LINK}")}"""

# ---------- FLIGHT TRAINING + CARGO (aviation pages) ----------
# KOLS data verified 2026-11-19 against the FAA Chart Supplement (SW, 29 Oct–24 Dec 2026, p. 68) and AirNav KOLS.
# Destination airports: coordinates from AirNav (FAA data); airspace/tower from the same Chart Supplement cycle.
# Distances are great-circle NM from the KOLS ARP; magnetic course uses KOLS 9°E variation. Not for navigation.
FLIGHTCIRCLE = "https://www.flightcircle.com/v1/"
KOLS = {"lat": 31.4177222, "lon": -110.8478889, "elev": "3,955"}
XC = [
  ("KFHU", "Sierra Vista Muni–Libby AAF", 31.5884611, -110.3443750, True,  "Class D (Libby Tower 124.95, weekday hours; Class G other times)", "Closest towered field: joint civil/military Class D practice."),
  ("KTUS", "Tucson International",        32.1170703, -110.9414625, True,  "Class C (Tucson Tower 118.3)", "Class C radar services and big-airport towered ops."),
  ("E95",  "Benson Muni",                 31.9994444, -110.3579722, False, "Non-towered · CTAF/UNICOM 122.8", "Non-towered cross-country stop in the San Pedro Valley."),
  ("KRYN", "Ryan Field",                  32.1422111, -111.1745792, True,  "Class D 6 a.m.–8 p.m. MST (Tower 125.8)", "Towered Class D practice west of Tucson."),
  ("KAVQ", "Marana Regional",             32.4095556, -111.2183889, False, "Non-towered · CTAF/UNICOM 123.0", "More than 50 NM straight-line: a qualifying long cross-country leg."),
  ("KDUG", "Bisbee Douglas International", 31.4689444, -109.6037500, False, "Non-towered · CTAF/UNICOM 123.0 (Class E 6 a.m.–9 p.m. MST)", "More than 50 NM straight-line: a qualifying long cross-country leg."),
]
def _gc(lat1, lon1, lat2, lon2):
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2); dl = math.radians(lon2 - lon1)
    d = 2 * 3440.065 * math.asin(math.sqrt(math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))
    b = (math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl))) + 360) % 360
    return d, b
def xc_data():
    out = []
    for i, n, la, lo, twr, asp, why in XC:
        d, b = _gc(KOLS["lat"], KOLS["lon"], la, lo)
        out.append({"id": i, "name": n, "lat": la, "lon": lo, "towered": twr, "airspace": asp, "why": why,
                    "dist": round(d), "tc": f"{round(b) % 360:03d}", "mc": f"{round(b - 9) % 360:03d}"})
    return out

def ico(name):
    P = {
      "phone": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
      "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
      "runway": '<path d="M9 2 5 22M15 2l4 20M12 4v3M12 10v3M12 16v3"/>',
      "mountain": '<path d="m3 20 6-11 4 6 2-3 6 8z"/><path d="M9 9 7.5 12"/>',
      "tower": '<path d="M8 22h8M10 22l1-11h2l1 11M7 8h10l-1 3H8zM12 2v6M9 5h6"/>',
      "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
      "compass": '<circle cx="12" cy="12" r="10"/><path d="m16.2 7.8-2.1 6.3-6.3 2.1 2.1-6.3z"/>',
      "fuel": '<path d="M3 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18M3 22h12M3 10h12M15 13h2a2 2 0 0 1 2 2v3a1.5 1.5 0 0 0 3 0V9l-3-3"/>',
      "plane": '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/>',
      "truck": '<path d="M1 4h14v12H1zM15 9h4l3 3v4h-7z"/><circle cx="5.5" cy="18.5" r="2"/><circle cx="18.5" cy="18.5" r="2"/>',
      "map": '<path d="m1 6 7-4 8 4 7-4v16l-7 4-8-4-7 4z"/><path d="M8 2v16M16 6v16"/>',
      "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
      "box": '<path d="m21 16-9 5-9-5V8l9-5 9 5z"/><path d="m3.3 7 8.7 5 8.7-5M12 22V12"/>',
      "ext": '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14 21 3"/>',
      "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
      "headset": '<path d="M3 18v-6a9 9 0 0 1 18 0v6"/><path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3zM3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>',
    }
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{P[name]}</svg>'

def wind_rose():
    import math
    c, R = 160, 140
    ticks = []
    for d in range(0, 360, 10):
        r1 = R - (14 if d % 30 == 0 else 7)
        a = math.radians(d)
        ticks.append(f'<line x1="{c + R*math.sin(a):.1f}" y1="{c - R*math.cos(a):.1f}" x2="{c + r1*math.sin(a):.1f}" y2="{c - r1*math.cos(a):.1f}" stroke="{"#e9a06a" if d % 90 == 0 else "rgba(230,237,241,.45)"}" stroke-width="{2 if d % 30 == 0 else 1}"/>')
    labels = []
    for d in range(0, 360, 30):
        a = math.radians(d); r = R - 28
        t = {0: "N", 90: "E", 180: "S", 270: "W"}.get(d, f"{d//10:02d}")
        labels.append(f'<text x="{c + r*math.sin(a):.1f}" y="{c - r*math.cos(a) + 5:.1f}" text-anchor="middle" font-size="{15 if d % 90 == 0 else 11}" fill="{"#e9a06a" if d % 90 == 0 else "#9fb0ba"}">{t}</text>')
    def at(b, r):
        a = math.radians(b); return c + r*math.sin(a), c - r*math.cos(a)
    x04, y04 = at(217, 70); x22, y22 = at(37, 70)
    return f'''<svg class="rose" viewBox="0 0 320 336" role="img" aria-label="Wind rose for KOLS Runway 04/22, drawn to magnetic north, with the live wind direction">
<defs><radialGradient id="rg" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#14303f"/><stop offset="1" stop-color="#071017"/></radialGradient>
<marker id="ah" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill="#e9a06a"/></marker></defs>
<circle cx="160" cy="160" r="150" fill="url(#rg)" stroke="rgba(233,160,106,.35)"/>
<circle cx="160" cy="160" r="70" fill="none" stroke="rgba(230,237,241,.08)"/>
{''.join(ticks)}{''.join(labels)}
<g transform="rotate(37 160 160)"><rect x="146" y="66" width="28" height="188" rx="2" fill="#2a3640" stroke="#c9d4da" stroke-width="1.2"/>
<line x1="160" y1="104" x2="160" y2="216" stroke="#fff" stroke-width="1.5" stroke-dasharray="8 7"/>
<rect x="148" y="66" width="24" height="4" fill="#fff" opacity=".8"/><rect x="148" y="250" width="24" height="4" fill="#fff" opacity=".8"/></g>
<text class="rwy-end" data-rwy="04" x="{x04:.1f}" y="{y04 + 5:.1f}" text-anchor="middle" transform="rotate(37 {x04:.1f} {y04:.1f})">04</text>
<text class="rwy-end" data-rwy="22" x="{x22:.1f}" y="{y22 + 5:.1f}" text-anchor="middle" transform="rotate(217 {x22:.1f} {y22:.1f})">22</text>
<g id="wind-arrow" opacity="0" style="transition:transform .8s cubic-bezier(.2,.7,.2,1)"><line x1="160" y1="22" x2="160" y2="112" stroke="#e9a06a" stroke-width="5" stroke-linecap="round" marker-end="url(#ah)"/><circle cx="160" cy="22" r="6" fill="#e9a06a"/></g>
<circle cx="160" cy="160" r="4" fill="#e9a06a"/>
<text id="wind-label" x="160" y="331" text-anchor="middle" font-size="12" fill="#e6edf1">{"CARGANDO…" if is_es() else "LOADING…"}</text>
<text x="300" y="20" text-anchor="end" font-size="10" fill="#9fb0ba">MAG</text>
</svg>'''

def flight_training(p):
    xc = xc_data()
    xc_json = json.dumps({"kols": KOLS, "dest": xc}).replace("</", "<\\/")
    fc = f'<a class="btn btn-glass" href="{FLIGHTCIRCLE}" target="_blank" rel="noopener">Student portal · FlightCircle {ARROW}</a>'
    xc_btns = "".join(f'<button class="xc" type="button" data-goto="{d["id"]}"><span class="id">{d["id"]}</span><span class="nm">{html.escape(d["name"])}</span><span class="d">{d["dist"]} NM<small>{d["mc"]}° mag</small></span><span class="as">{html.escape(d["airspace"])}</span></button>' for d in sorted(xc, key=lambda d: d["dist"]))
    steps = [
      ("01", "Discovery flight", "ask", "Call to schedule", "Your first lesson.", "Meet the airplane and fly it yourself with an instructor beside you, right here at KOLS. It's the easiest way to find out if flight training is for you.", ["Fly from a 7,200-ft runway", "See the Santa Cruz Valley from the air", "Talk through your goals, schedule and next steps"]),
      ("02", "Private pilot", "now", "Part 61 · Enrolling now", "Earn your private pilot certificate.", "FAA Part 61 single-engine training, available now at Nogales International. Train at your own pace with a schedule built around you.", ["Ground and flight training toward the FAA private pilot certificate", "Cross-country flying across Southern Arizona", "Towered Class C and Class D practice within about 50 NM"]),
      ("03", "Instrument rating", "ask", "Ask about availability", "Fly by the instruments.", "KOLS has a VOR/DME on the field plus RNAV (GPS)-A and VOR-B approaches, with Tucson Approach overhead. Ask us about instrument training.", ["On-field Nogales VOR/DME (114.65)", "Published RNAV (GPS)-A and VOR-B approaches", "Tucson Approach and Center services nearby"]),
      ("04", "Commercial pilot", "ask", "Ask about availability", "Take the next step.", "Ask us about commercial pilot training under Part 61 and how it fits with what you've already logged.", ["Build on your private and instrument training", "Real high-elevation and mountain flying", "Long cross-country legs to KDUG and KAVQ"]),
      ("05", "Multi-engine", "soon", "Arriving shortly", "Add a second engine.", "Multi-engine training is arriving shortly at Copper Mountain Air. Join the list and we'll reach out as soon as it opens.", ["Multi-engine add-on rating", "Join the interest list today", "Part 141 certification is in process"]),
      ("06", "Flight reviews & proficiency", "ask", "Ask about availability", "Stay sharp and current.", "Already a pilot? Ask us about flight reviews, proficiency flying and getting comfortable at a high-elevation, non-towered airport.", ["Flight reviews and proficiency flights", "Density-altitude and mountain-airport practice", "Non-towered pattern work on Runway 04/22"]),
    ]
    tabs = "".join(f'<button class="tab" role="tab" id="tab-{n}" aria-controls="tp-{n}" aria-selected="{"true" if i == 1 else "false"}" tabindex="{0 if i == 1 else -1}"><span class="n">{n}</span>{t}</button>' for i, (n, t, *_r) in enumerate(steps))
    panels = "".join(f'''<div class="tabpanel" role="tabpanel" id="tp-{n}" aria-labelledby="tab-{n}"{"" if i == 1 else " hidden"}>
  <div class="tp-body"><span class="status-badge {st}">{stl}</span><h3 style="font-size:clamp(1.5rem,3vw,2.1rem)">{h}</h3><p style="color:var(--muted);font-size:1.08rem">{d}</p>
    <p style="margin:1.4rem 0 0;display:flex;gap:.6rem;flex-wrap:wrap"><a class="btn btn-dark" href="{p}contact.html?topic=Flight%20training">Ask about {t.lower()} {ARROW}</a><a class="btn" style="border-color:#d9c9b5;color:var(--ink)" href="{PHONE_HREF}">Call {PHONE}</a></p></div>
  <div class="tp-side" data-step="{n}"><h4>What it looks like at KOLS</h4><ul>{"".join(f"<li>{x}</li>" for x in li)}</ul></div>
</div>''' for i, (n, t, st, stl, h, d, li) in enumerate(steps))
    return f"""
<section class="xhero" aria-label="Flight training at KOLS">
  <div class="hero-media">{img("charter", p, eager=True, sizes="full")}</div><div class="grid-lines" aria-hidden="true"></div>
  <div class="wrap">
    <div class="xhero-inner">
      <div>
        <ul class="chips" aria-label="Training status">
          <li class="chip live"><i></i>FAA Part 61 · Enrolling now</li><li class="chip"><i></i>Single-engine · Active</li>
          <li class="chip soon"><i></i>Multi-engine · Arriving soon</li><li class="chip proc"><i></i>Part 141 · In process</li></ul>
        <p class="eyebrow">Flight Training · Nogales International · KOLS</p>
        <h1>Learn to fly <span class="cu">where the sky opens up.</span></h1>
        <p class="lede">FAA Part 61 single-engine flight training on a 7,200-foot runway at the foot of the Santa Cruz Valley. Non-towered, high-elevation and minutes from Tucson's Class C airspace, so you build real-world airmanship from your very first lesson.</p>
        <div class="actions"><a class="btn btn-primary" href="{p}contact.html?topic=Flight%20training" id="start-training">Start flight training {ARROW}</a>{fc}</div>
      </div>
      <aside class="livecard" aria-label="Live KOLS field status" data-metar-endpoint="{METAR_ENDPOINT}">
        <div class="top"><span class="tag">Live field status</span><span class="status" data-wx="status">Loading live KOLS data…</span></div>
        <div class="catbig"><span class="c" data-wx="cat">—</span><span class="w">Flight category</span></div>
        <div class="pill"><span class="led"></span><span data-wx="pill">KOLS · ASOS 121.125</span></div>
        <div class="mini"><div><span>Wind</span><b data-wx="wind">—</b></div><div><span>Visibility</span><b><span data-wx="vis">—</span> SM</b></div><div><span>Density alt</span><b data-wx="da">—</b></div></div>
        <a class="more" href="{p}weather.html">Full ASOS panel {ARROW}</a>
      </aside>
    </div>
    <div class="qstrip">
      <div><span>Field elevation</span><b>3,955 ft</b><small>MSL, surveyed</small></div>
      <div><span>Runway 04/22</span><b>7,200 × 100</b><small>ft · asphalt · MIRL</small></div>
      <div><span>CTAF / UNICOM</span><b>122.8</b><small>Non-towered field</small></div>
      <div><span>ASOS</span><b>121.125</b><small>520-287-9332</small></div>
      <div><span>Nogales VOR/DME</span><b>114.65</b><small>Ident OLS, at field</small></div>
      <div><span>Tucson Approach</span><b>118.75</b><small>App / Dep</small></div>
    </div>
  </div>
</section>

<section aria-label="KOLS weather"><div class="wrap">
  <p>Live KOLS weather, radar and VFR climatology are on the <a href="{p}weather.html">Weather</a> page.</p>
</div></section>

<section class="mapsec" id="map" aria-label="Training area map"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">FAA VFR Sectional · Training corridor</p><h2>Your classroom is Southern Arizona.</h2><p>Live FAA charts centered on Nogales International. Switch between the VFR Sectional, IFR Enroute Low, satellite and terrain, and tap a destination to see the cross-country leg.</p></div>
  <div class="mapwrap">
    <div><div id="kols-map" role="region" aria-label="Interactive FAA sectional chart map centered on KOLS"></div>
      <div class="legend"><span><i style="background:var(--copper)"></i>KOLS · home base</span><span><i style="background:#1d4ed8"></i>Towered (Class C/D)</span><span><i style="background:#7c3aed"></i>Non-towered</span><span><i class="ring"></i>25 / 50 NM rings</span></div>
      <div class="disclaimer">⚠ <span>Situational awareness and planning preview only. Not for navigation. Use current FAA charts and an official weather briefing for flight planning.</span></div>
    </div>
    <div class="xc-list" aria-label="Cross-country destinations">
      <button class="xc" type="button" data-goto="KOLS"><span class="id">KOLS</span><span class="nm">Nogales International · home base</span><span class="d">0 NM<small>3,955 ft</small></span><span class="as">Non-towered · CTAF 122.8 · ASOS 121.125</span></button>
      {xc_btns}
      <p class="wx-foot" style="margin:0">Straight-line distance and magnetic course from KOLS (9° E variation). Airspace and tower hours per the FAA Chart Supplement.</p>
    </div>
  </div>
</div>
<script type="application/json" id="xc-data">{xc_json}</script>
</section>

<section aria-label="Pilot training pathway"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Your pathway</p><h2>From first flight to the right seat.</h2><p>Pick where you are today. Part 61 single-engine training is available now; tap a step to see what it looks like at KOLS.</p></div>
  <div class="tabs" role="tablist" aria-label="Training steps">{tabs}</div>
  {panels}
  <div class="road" aria-hidden="true"><div><b>Discovery</b>First lesson</div><div><b>Private</b>Part 61 · now</div><div><b>Instrument</b>Ask us</div><div><b>Commercial</b>Ask us</div><div class="soon"><b>Multi-engine</b>Arriving shortly</div><div><b>Proficiency</b>Ask us</div></div>
  <div class="matrix">
    <div class="mx now"><span class="st">● Available now</span><h3>FAA Part 61 single-engine</h3><p>Flight training on the field at Nogales International Airport (KOLS).</p></div>
    <div class="mx soon"><span class="st">● Arriving shortly</span><h3>Multi-engine training</h3><p>Join the interest list and we'll reach out when it opens.</p></div>
    <div class="mx proc"><span class="st">● In process</span><h3>FAA Part 141 flight school</h3><p>Part 141 certification is currently in process.</p></div>
  </div>
</div></section>

<section class="dark" aria-label="Why train at KOLS"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Why Nogales?</p><h2>Why train at KOLS.</h2><p>Real-world flying from day one, without the congestion of a big-city airport.</p></div>
  <div class="why reveal">
    <div><span class="ic">{ico("runway")}</span><h3>A 7,200-ft runway, no tower lines</h3><p>Non-towered with <b>7,200 × 100 ft</b> of asphalt, so more of your lesson is spent flying and less waiting in line to take off.</p></div>
    <div><span class="ic">{ico("mountain")}</span><h3>High-elevation airmanship</h3><p>At <b>3,955 ft</b> field elevation with mountains all around, you learn density altitude and mountain flying for real, not just from a textbook.</p></div>
    <div><span class="ic">{ico("tower")}</span><h3>Towered airspace next door</h3><p>Sierra Vista (Class D) is <b>{xc[0]["dist"]} NM</b> away and Tucson International (Class C) is <b>{next(d for d in xc if d["id"]=="KTUS")["dist"]} NM</b>, an easy hop for radio and towered-airport practice.</p></div>
    <div><span class="ic">{ico("compass")}</span><h3>Instrument-ready field</h3><p>A <b>VOR/DME on the field</b>, published RNAV (GPS)-A and VOR-B approaches, and Tucson Approach overhead.</p></div>
    <div><span class="ic">{ico("sun")}</span><h3>Desert flying weather</h3><p>Southern Arizona's dry climate means flyable weather much of the year. See <a href="{p}weather.html">live conditions and VFR climatology</a> for today and the year.</p></div>
    <div><span class="ic">{ico("fuel")}</span><h3>Full-service FBO on the field</h3><p>Phillips 66 Jet A and 100LL, a pilot lounge and flight-planning desk, all from Copper Mountain Air at KOLS.</p></div>
  </div>
</div></section>

<figure class="photo-band">{img("kols-guide", p, sizes="full")}<figcaption>Runway 4-22 at KOLS</figcaption></figure>

<section aria-label="Student portal"><div class="wrap">
  <div class="fcband reveal">
    <div><p class="eyebrow">Students · FlightCircle</p><h2>Schedule and manage your training online.</h2><p>Copper Mountain Air uses FlightCircle for flight school scheduling and student accounts. Current students can sign in any time. New students: call or email us and we'll get your FlightCircle account set up.</p></div>
    <div class="btns"><a class="btn btn-primary" href="{FLIGHTCIRCLE}" target="_blank" rel="noopener">Sign in to FlightCircle {ARROW}</a><a class="btn btn-ghost" href="{p}contact.html?topic=Flight%20training">New student? Start here</a></div>
  </div>
</div></section>
{cta(p, "Ready to fly?", f'Call {PHONE_LINK} or email <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a> and we’ll help you get started at KOLS.')}"""

def truck_svg(kind):
    if kind == "box":
        return '''<svg viewBox="0 0 520 210" role="img" aria-label="Illustration of a 26-foot box truck with a liftgate">
<defs><linearGradient id="bx" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#f4e7d6"/><stop offset="1" stop-color="#d9c4aa"/></linearGradient><linearGradient id="cb" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#e9a06a"/><stop offset="1" stop-color="#c4703d"/></linearGradient></defs>
<ellipse cx="260" cy="192" rx="250" ry="8" fill="rgba(0,0,0,.45)"/>
<rect x="18" y="26" width="350" height="136" rx="6" fill="url(#bx)"/>
<rect x="18" y="26" width="350" height="12" rx="4" fill="#c9b293"/>
<g stroke="rgba(13,27,36,.12)" stroke-width="2">''' + "".join(f'<line x1="{x}" y1="40" x2="{x}" y2="160"/>' for x in range(60, 368, 44)) + '''</g>
<text x="193" y="104" text-anchor="middle" font-family="Archivo,Arial" font-weight="900" font-size="26" fill="#0d1b24" letter-spacing="3">26 FT BOX</text>
<rect x="6" y="160" width="20" height="12" fill="#3a4a55"/><rect x="0" y="170" width="44" height="6" rx="2" fill="#86efac"/>
<text x="22" y="200" text-anchor="middle" font-family="Inter,Arial" font-weight="700" font-size="11" fill="#86efac">LIFTGATE</text>
<path d="M372 70h70c14 0 22 6 30 18l26 38c5 7 8 14 8 22v14H372z" fill="url(#cb)"/>
<path d="M386 82h52c8 0 13 3 18 10l18 28h-88z" fill="#0d1b24" opacity=".85"/>
<rect x="368" y="160" width="142" height="12" rx="3" fill="#2a3640"/><rect x="18" y="160" width="350" height="10" fill="#2a3640"/>
<g fill="#0d1b24"><circle cx="90" cy="174" r="22"/><circle cx="140" cy="174" r="22"/><circle cx="440" cy="174" r="22"/></g>
<g fill="#9fb0ba"><circle cx="90" cy="174" r="9"/><circle cx="140" cy="174" r="9"/><circle cx="440" cy="174" r="9"/></g>
<rect x="496" y="134" width="12" height="8" rx="2" fill="#fde68a"/>
</svg>'''
    return '''<svg viewBox="0 0 520 210" role="img" aria-label="Illustration of a full-size cargo van">
<defs><linearGradient id="vn" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#f4e7d6"/><stop offset="1" stop-color="#d9c4aa"/></linearGradient></defs>
<ellipse cx="260" cy="192" rx="210" ry="8" fill="rgba(0,0,0,.45)"/>
<path d="M60 52c0-10 8-18 18-18h250c14 0 24 5 32 14l50 52c22 4 46 10 54 20 6 8 8 18 8 30v22H60z" fill="url(#vn)"/>
<path d="M340 52h12c8 0 14 3 19 8l40 44h-71z" fill="#0d1b24" opacity=".85"/>
<line x1="230" y1="40" x2="230" y2="158" stroke="rgba(13,27,36,.18)" stroke-width="2"/><line x1="335" y1="44" x2="335" y2="158" stroke="rgba(13,27,36,.18)" stroke-width="2"/>
<rect x="60" y="120" width="412" height="8" fill="#c4703d"/>
<text x="150" y="100" text-anchor="middle" font-family="Archivo,Arial" font-weight="900" font-size="22" fill="#0d1b24" letter-spacing="3">HOT SHOT</text>
<rect x="56" y="156" width="420" height="14" rx="4" fill="#2a3640"/>
<g fill="#0d1b24"><circle cx="130" cy="172" r="22"/><circle cx="400" cy="172" r="22"/></g>
<g fill="#9fb0ba"><circle cx="130" cy="172" r="9"/><circle cx="400" cy="172" r="9"/></g>
<rect x="462" y="130" width="12" height="8" rx="2" fill="#fde68a"/>
</svg>'''

def cargo(p):
    return f"""
<section class="xhero cargo-hero" aria-label="Cargo from KOLS" style="min-height:min(86vh,820px)">
  <div class="hero-media">{img("cargo-sign", p, eager=True, sizes="full")}</div><div class="grid-lines" aria-hidden="true"></div>
  <div class="wrap">
    <div class="xhero-inner" style="grid-template-columns:1fr">
      <div>
        <ul class="chips" aria-label="Cargo capabilities"><li class="chip live"><i></i>Dispatch from KOLS</li><li class="chip"><i></i>Liftgate box truck</li><li class="chip"><i></i>Cargo van hot shots</li><li class="chip"><i></i>Ramp-to-truck</li></ul>
        <p class="eyebrow">Cargo · Nogales International Airport · KOLS</p>
        <h1>Freight that <span class="cu">can't wait.</span></h1>
        <p class="lede">Expedited ground and air-to-ground cargo from Nogales International Airport, right on the Nogales, Rio Rico and Santa Cruz County border corridor. Dock-to-dock, liftgate and ramp-to-truck moves, dispatched by our own team at KOLS.</p>
        <div class="actions"><a class="btn btn-primary" href="{PHONE_HREF}">Call dispatch · {PHONE} {ARROW}</a><a class="btn btn-glass" href="{p}trip-request.html?service=cargo">Request a freight quote</a></div>
      </div>
    </div>
    <div class="qstrip">
      <div><span>Box truck</span><b>Hino 268</b><small>26-ft dock-height · liftgate</small></div>
      <div><span>Cargo van</span><b>Ford E-150</b><small>Hot-shot and small loads</small></div>
      <div><span>Based at</span><b>KOLS</b><small>Nogales, AZ 85621</small></div>
      <div><span>Hours</span><b>7 days</b><small>Mon–Sat 7–7 · Sun 7–5</small></div>
    </div>
  </div>
</section>

<section aria-label="Cargo capabilities"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">What we move</p><h2>Ramp, dock and door.</h2><p>When a shipment can't wait for the next scheduled truck, call us. We handle time-critical freight out of Nogales by ground and coordinate air cargo on the ramp at KOLS.</p></div>
  <div class="caps">
    <article class="cap reveal"><span class="ic">{ico("plane")}</span><h3>Ramp-to-truck at KOLS</h3><p>Air cargo coordination and ramp handling on the field, with freight moved straight from the aircraft to our truck.</p></article>
    <article class="cap reveal"><span class="ic">{ico("box")}</span><h3>Nogales &amp; Rio Rico pickups</h3><p>Warehouse, plant and dock pickups across Nogales, Rio Rico and Santa Cruz County.</p></article>
    <article class="cap reveal"><span class="ic">{ico("map")}</span><h3>Southern Arizona &amp; beyond</h3><p>On-demand expedited ground moves across Southern Arizona and beyond.</p></article>
    <article class="cap reveal"><span class="ic">{ico("phone")}</span><h3>Direct dispatch</h3><p>Talk to our operations team at KOLS directly. No call centers, just the people moving your freight.</p></article>
  </div>
</div></section>

<section class="dark" id="fleet" aria-label="Fleet"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Fleet</p><h2>Two trucks, ready to roll.</h2><p>From a single urgent pallet to a full dock-height load.</p></div>
  <div class="fleet">
    <article class="truck reveal">
      <div class="art">{truck_svg("box")}</div>
      <div class="tb"><span class="kick">Box truck</span><h3>Hino 268</h3><p class="lead">26-foot dock-height box with a liftgate, for loading docks and ground-level deliveries alike.</p>
        <span class="feature">✓ Liftgate</span><span class="feature cu">✓ Dock-height</span>
        <div class="specs">
          <div><span>Cargo box</span><b>26 ft</b><small>Dock-height</small></div>
          <div><span>Liftgate</span><b>Yes</b><small>Ground-level loading &amp; delivery</small></div>
          <div><span>GVWR</span><b>25,999 lb</b><small>16,500 lb empty weight</small></div>
          <div><span>Max payload</span><b>Up to 9,499 lb</b><small>Theoretical</small></div>
        </div>
        <p class="note">Actual usable payload accounts for driver, fuel, equipment and axle limits.</p></div>
    </article>
    <article class="truck reveal">
      <div class="art">{truck_svg("van")}</div>
      <div class="tb"><span class="kick">Cargo van</span><h3>Ford E-150</h3><p class="lead">Ideal for urgent hot-shot runs and time-critical small shipments.</p>
        <span class="feature cu">✓ Hot-shot ready</span>
        <div class="specs">
          <div><span>Usable cargo length</span><b>108 in</b><small>9 ft</small></div>
          <div><span>Door opening width</span><b>≈ 55 in</b><small>Approx.</small></div>
          <div><span>Max cargo height</span><b>40 in</b><small>&nbsp;</small></div>
          <div><span>Max payload</span><b>≈ 1,600 lb</b><small>Approx.</small></div>
        </div></div>
    </article>
  </div>
</div></section>

<section aria-label="Request a quote"><div class="wrap split">
  <div class="frame reveal">{img("cargo", p)}</div>
  <div class="reveal"><p class="eyebrow">Get a quote</p><h2>What to send us.</h2>
    <p>Send these details and we'll get back to you with a quote.</p>
    <ul class="checks quote-list"><li>Pickup and delivery locations</li><li>Ready time and required delivery time</li><li>Pieces, dimensions and weight</li><li>Dock, liftgate or ramp handling needed</li><li>Any hazmat or special handling needs</li></ul>
    <div class="dispatch">
      <a href="{PHONE_HREF}"><span class="ic">{ico("phone")}</span><span><span class="lbl">Call dispatch</span><b>{PHONE}</b></span></a>
      <a href="{p}trip-request.html?service=cargo"><span class="ic">{ico("mail")}</span><span><span class="lbl">Request a quote</span><b>Trip request form</b></span></a>
    </div>
  </div>
</div></section>
{cta(p, "Freight that can't wait?", f'Call dispatch at {PHONE_LINK} or email <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a>. Hours: {HOURS}.')}"""

def coming_soon_charter(p):
    hero = page_hero("Charter", "Fly direct from KOLS.", "An FAA Part 135 on-demand charter program from Nogales International is in development. It is not offered yet.", '<span class="badge soon">Coming soon</span>')
    return hero + f"""
<section><div class="wrap split">
  <div class="frame reveal">{img("charter", p)}</div>
  <div class="reveal"><span class="badge soon">Coming soon</span><h2>On-demand charter is in the works.</h2>
    <p>We're working toward FAA Part 135 on-demand charter from Nogales International. We can't book charter flights yet. You can send a quote request or join the interest list, and we'll follow up when the service opens.</p>
    <p style="display:flex;gap:.6rem;flex-wrap:wrap"><a class="btn btn-dark" href="{p}trip-request.html?service=charter">Request a charter quote {ARROW}</a><a class="btn" style="border-color:#d9c9b5;color:var(--ink)" href="{p}contact.html?topic=Charter%20interest">Join the interest list</a></p></div>
</div></section>{cta(p, "Questions in the meantime?", "We're happy to talk. Fuel, FBO, cargo and Part 61 flight training are available today.")}"""

# History copy follows /workspace/cma-kols-history-research.md (Nov 19, 2026); every clause is tied to a source listed in HISTORY_SOURCES.
HISTORY_SOURCES = [
  ('Coffman Associates, <em>Airport Master Plan, Nogales International Airport</em>, Santa Cruz County, February 2015 (history chapter and Table 1B, development history)', 'https://web.archive.org/web/20250305003134/https://apps.azdot.gov/files/Airports/MP_PDF/Nogales/Nogales-Master-Plan-2015.pdf'),
  ('U.S. Army Corps of Engineers, Formerly Used Defense Sites: Camp Little; Camp Stephen D. Little historical marker (1978)', 'https://www.spl.usace.army.mil/Missions/Formerly-Used-Defense-Sites/Camp-Little/'),
  ('12th Aero Squadron and the U.S. Army Border Air Patrol (unit lineage, citing Maurer, <em>Aviation in the U.S. Army, 1919–1939</em>)', 'https://en.wikipedia.org/wiki/12th_Reconnaissance_Squadron'),
  ('U.S. Army Air Service photograph, 1920, “12th Aero Squadron at Camp Little near Nogales, Arizona” (public domain, Wikimedia Commons)', 'https://commons.wikimedia.org/wiki/File:12th_Aero_Squadron_-_Nogales_Arizona.jpg'),
  ('Bureau of Air Commerce, <em>Descriptions of Airports and Landing Fields in the United States</em> (1937), via the Davis-Monthan Airfield Register', 'https://dmairfield.org/places/nogales_az/index.html'),
  ('United States Code, 1946 supplement, airports of entry list; and 19 CFR § 122.13 (current)', 'https://www.ecfr.gov/current/title-19/chapter-I/part-122/subpart-B/section-122.13'),
  ('Historic airline records: Cavalcade of Wings (Arizona Airways; Frontier Airlines); The Airport Historian (Douglas, AZ); Departed Flights, OLS timetable of April 1, 1981', 'https://www.departedflights.com/OLS81intro.html'),
  ('<em>Nogales International</em>, “State grant to fund upgrades at Nogales International Airport,” January 28, 2022; and “Sky is the limit,” January 10, 2025', 'https://www.nogalesinternational.com/news/sky-is-the-limit-nogales-international-airport-lands-new-upgrades-management/article_e8215dc4-cd29-11ef-acd2-bf9c53f1ebae.html'),
]

def history(p):
    def fig(slot, cap, cls="crop"):
        return f'<figure class="tfig {cls}">{img(slot, p, sizes="(min-width: 980px) 560px, 100vw")}<figcaption>{cap}</figcaption></figure>'
    items = [
      ("pro", "Prologue", "1910–1933", "A border camp with an aviation field",
       """<p>U.S. Army troops arrived at Nogales in <b>November 1910</b> as the Mexican Revolution began. On <b>December 14, 1915</b>, the post was named Camp Stephen D. Little, for a private killed in the November 1915 border clash. At its largest the camp spread across a cantonment, a target range and an <b>aviation field</b>, the earliest documented flying field in Nogales. The Army formally abandoned Camp Little on <b>May 5, 1933</b>.</p>
<p class="note-pro">Camp Little stood at the north edge of the Nogales townsite. It was <b>not</b> today's airport, which sits 7 to 8 miles northeast of downtown on State Route 82.</p>"""),
      ("pro", "Prologue", "1920–1921", "DH-4s on border patrol",
       fig("aero-1920", "12th Aero Squadron aircraft at Camp Stephen D. Little's aviation field near Nogales, 1920. U.S. Air Service photo, public domain. This field predates today's SR 82 airport site by eight years.", "bw") +
       """<p>After World War I the Army Air Service flew the Mexican Border Air Patrol. The <b>12th Aero Squadron</b> moved its headquarters to “Nogales Field” on <b>April 12, 1920</b> and flew Dayton-Wright DH-4 patrols along the line. Headquarters shifted to Douglas in February 1921, a flight stayed on at Nogales, and the squadron regrouped in Texas that September.</p>
<p class="note-pro">This was the earlier military landing field near town, not the present airport.</p>"""),
      ("", "Founding", "1928", "The community buys an airfield",
       """<p>In <b>January 1928</b> the Santa Cruz County Chamber of Commerce bought land north of Nogales for a public airfield: the same property the airport occupies today. It opened in <b>March 1928</b> as a graded native-earth and grass rectangle, <b>1,980 by 4,180 feet</b>, where pilots could land in any direction.</p>
<p>The land was deeded to Santa Cruz County on <b>October 3, 1928</b>, and the county still owns it. The airport was officially dedicated in <b>September 1929</b>.</p>"""),
      ("", "Golden age", "1930s", "A short hop to the border",
       """<p>Tucson's Davis-Monthan pilot register (1925–1936) logs dozens of flights to and from Nogales, with pilots based here and plenty headed south. In the Prohibition years, the international line was only minutes away.</p>
<p>The county's 2015 Airport Master Plan identifies <b>Pickwick Airlines</b> as the field's first scheduled operator, with flights into Mexico. That service did not last.</p>"""),
      ("", "Gateway", "1937", "An international airport of entry",
       """<p>The federal government's 1937 airport handbook (Bureau of Air Commerce) already listed Nogales as an <b>international airport of entry</b>, then a gravel field. Nogales Municipal Airport appears on the 1946 U.S. Code list of airports of entry, and Nogales International Airport is still designated today under <b>19 CFR § 122.13</b>, with an on-field U.S. Customs and Border Protection port of entry.</p>"""),
      ("", "World War II", "1942–1945", "Federal funds pave the field",
       """<p>The remaining two parcels of land were deeded to the county in <b>December 1942</b>. The Master Plan records that the airport hosted a Navy V-5 training program and the Civil Air Patrol during the war.</p>
<p>On <b>March 31, 1944</b>, federally funded construction gave the airport its first paved runways:</p>
<ul><li>The original north–south grass strip was paved (500 × 2,500 ft).</li><li>A new <b>6,000-foot</b> northeast–southwest asphalt runway was built with a parallel taxiway and drainage. It is the backbone of today's Runway 04/22.</li></ul>
<p>A lighted apron followed in August 1944, and runway contact lights in June 1945.</p>"""),
      ("", "Airline era", "1946–1953", "DC-3s on the Nogales route",
       """<p><b>Arizona Airways</b>, flying Douglas DC-3s out of Phoenix, included Nogales on its route to Bisbee and Douglas from 1946 until statewide service ended on <b>March 1, 1948</b>.</p>
<p>On <b>June 1, 1950</b>, newly formed <b>Frontier Airlines</b> began DC-3 service on the Phoenix–Tucson–Nogales–Bisbee–Douglas route. The temporary route authority was not renewed in 1953.</p>"""),
      ("", "Mid-century", "1956–1981", "Fuel, a VOR and a small airline",
       """<ul><li><b>1956:</b> taxiway strips and tie-down hardstands.</li><li><b>1965:</b> the 6,000-foot runway is resurfaced and marked.</li><li><b>1967:</b> a fueling facility opens on the field.</li><li><b>1975:</b> a VOR/DME navigation aid, access road and power service are installed.</li></ul>
<p><b>Copper State Airlines</b> appears on an <b>April 1, 1981</b> timetable, flying a Piper Cherokee from Nogales to Sierra Vista/Fort Huachuca and Tucson.</p>"""),
      ("", "Modern field", "1984–1996", "Today's 7,200-foot runway",
       fig("kols-guide", "Runway 4-22 sign at Nogales International Airport today.") +
       """<p>The main runway was surfaced in 1984 and strengthened and repaved in 1989. Around 1988 the old north–south crosswind runway went out of use and has since disappeared. The current terminal building went up in <b>1993–94</b>.</p>
<p>In <b>1996</b> a 1,200-foot extension stretched the 1944 runway to today's <b>7,200 × 100 feet</b>, the runway pilots land on now.</p>"""),
      ("", "Modernization", "2002–2022", "Safety, lighting and guidance",
       fig("charter", "Runway lights at KOLS at dusk.") +
       """<p>From 2002 to 2011, nearly <b>$6 million</b> in FAA Airport Improvement Program grants funded perimeter fencing, guidance signs, runway and taxiway lighting, a runway rehabilitation, a new apron and taxiway work. Automated ASOS weather observations at the field are on record since at least 1999.</p>
<p>In <b>2022</b>, nearly <b>$2 million</b> in state grants funded a new LED rotating beacon, runway end identifier lights, runway edge lights, guidance signs and a new visual approach guidance system.</p>"""),
      ("now", "Today", "2024–present", "Copper Mountain Air at KOLS",
       fig("cargo", "The cargo sign on the field at KOLS today.") +
       f"""<p>In <b>2024</b>, Copper Mountain Air succeeded Tiffin Aviation as the full-service FBO at Nogales International Airport, bringing Phillips 66 fueling, flight training, and expedited cargo under one locally led roof on the field.</p>
<p>With Santa Cruz County investing in a new airport fuel farm and ongoing airfield upgrades, KOLS is heading into its second century ready for the next generation of Southern Arizona aviation.</p>
<p style="margin-top:1rem"><a class="btn btn-primary" href="{p}flight-training.html">Fly with us {ARROW}</a></p>"""),
    ]
    lis = "".join(f'<li class="{cls} reveal"><article class="tcard"><span class="era">{era}</span><span class="tyear">{yr}</span><h3>{h}</h3>{body}</article></li>' for cls, era, yr, h, body in items)
    srcs = "".join(f'<li>{t}. <a href="{u}" target="_blank" rel="noopener">Source</a></li>' for t, u in HISTORY_SOURCES)
    return f"""
<section class="heritage" id="history" aria-label="History of Nogales International Airport"><div class="wrap">
  <div class="lead-in">
    <div class="section-head reveal" style="margin:0"><p class="eyebrow">History of KOLS</p><h2>Nearly a century of border aviation.</h2></div>
    <p class="big reveal">Nogales International began in 1928 as a grass field the community bought for itself. It became a federal airport of entry, was paved in wartime, briefly saw airline DC-3s, and grew into the 7,200-foot border gateway pilots use today. And Nogales was flying even before that.</p>
  </div>
  <div class="hstats reveal">
    <div><b>1928</b><span>Today's field opened, March 1928</span></div>
    <div><b>1937</b><span>Listed as an international airport of entry</span></div>
    <div><b>1944</b><span>First paved runways, March 31</span></div>
    <div><b>7,200 ft</b><span>Runway 04/22 today, after the 1996 extension</span></div>
  </div>
  <ol class="tl">{lis}</ol>
  <div class="sources"><h3>Sources</h3><ol>{srcs}</ol>
    <p style="margin-top:.8rem">Dates follow the strongest primary record. Where sources conflict (for example, the first paved runway), we use the 2015 Master Plan's project table. Runway 04/22 was numbered 3/21 for most of its history.</p></div>
</div></section>"""

def about(p):
    hero = f"""
<section class="xhero about-hero" aria-label="About Copper Mountain Air" style="min-height:min(80vh,760px)">
  <div class="hero-media">{img("airfield", p, eager=True, sizes="full")}</div><div class="grid-lines" aria-hidden="true"></div>
  <div class="wrap">
    <div class="xhero-inner" style="grid-template-columns:1fr">
      <div>
        <ul class="chips" aria-label="At a glance"><li class="chip"><i></i>Santa Cruz County airport since 1928</li><li class="chip"><i></i>International airport of entry</li><li class="chip"><i></i>Full-service FBO since 2024</li></ul>
        <p class="eyebrow">About · Nogales International Airport · KOLS</p>
        <h1>Southern Arizona's <span class="cu">home field team.</span></h1>
        <p class="lede">Copper Mountain Air, LLC is the full-service FBO at Nogales International Airport (KOLS), a Santa Cruz County airport that has served this border community since 1928.</p>
        <div class="actions"><a class="btn btn-primary" href="#history">Nearly a century of KOLS history {ARROW}</a><a class="btn btn-glass" href="{p}contact.html">Contact us</a></div>
      </div>
    </div>
  </div>
</section>"""
    return hero + f"""
<section><div class="wrap split">
  <figure class="frame reveal">{img("training", p)}</figure>
  <div class="reveal"><p class="eyebrow">Our story</p><h2>Rooted at KOLS.</h2>
    <p>Since 2024, Copper Mountain Air has been the fixed-base operator at Nogales International Airport (KOLS) in Santa Cruz County, Arizona, just north of the U.S.–Mexico border.</p>
    <p>We provide full-service Jet A and 100LL fueling, FBO ground support on the field, FAA Part 61 single-engine flight training, and on-demand expedited cargo by ground. Multi-engine training is arriving shortly, and FAA Part 141 flight school certification is in process. On-demand charter is in development and is not yet offered.</p>
    <p><a class="btn btn-dark" href="#history">Read the airport's history {ARROW}</a></p></div>
</div></section>
{history(p)}
<section class="sand"><div class="wrap">
  <div class="section-head reveal"><p class="eyebrow">Team</p><h2>Direct, hands-on service at KOLS.</h2><p>A locally led operation you can reach by phone or email when you need fuel, a ramp spot, a hangar, or a freight move.</p></div>
  <div class="grid cards">
    <article class="card reveal"><div class="body"><h3>Seth Miller</h3><p>Principal</p><p>Leads Copper Mountain Air at Nogales International Airport, with a focus on dependable fuel, FBO service, flight training and on-demand cargo for the pilots and shippers who use KOLS.</p></div></article>
    <article class="card reveal"><div class="body"><h3>Operations at KOLS</h3><p>On the field every day</p><p>Our operations team handles fueling, ramp and hangar needs, and freight coordination. Call {PHONE_LINK} or email <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a>.</p></div></article>
  </div>
</div></section>
<section class="dark"><div class="wrap"><div class="section-head reveal"><p class="eyebrow">Where we are</p><h2>Nogales International Airport (KOLS)</h2><p>About 7 miles northeast of Nogales in Santa Cruz County, Arizona. Address: {STREET}, Nogales, AZ 85621.</p></div>{AIRPORT_FACTS}</div></section>
{cta(p)}"""

def trip_request(p):
    return page_hero("Request a quote", "Tell us about the trip.", "Send a cargo freight quote request, or a charter quote request for when that service becomes available. Our operations team at KOLS will follow up.") + f"""
<section><div class="wrap split" style="align-items:start">
  <form class="form reveal" id="trip-form" data-to="{CONTACT_TO}" data-endpoint="{TRIP_ENDPOINT}" action="{TRIP_ENDPOINT}" method="POST">
    <div class="row"><div class="field"><label for="name">Name</label><input id="name" name="name" autocomplete="name" required></div>
    <div class="field"><label for="company">Company <span class="hint">Optional</span></label><input id="company" name="company" autocomplete="organization"></div></div>
    <div class="row"><div class="field"><label for="phone">Phone</label><input id="phone" name="phone" type="tel" autocomplete="tel" required></div>
    <div class="field"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="email" required></div></div>
    <fieldset class="field">
      <legend>Service</legend>
      <div class="service-choices">
        <label class="choice"><input type="radio" name="serviceType" id="service-cargo" value="cargo" required> Cargo / freight</label>
        <label class="choice"><input type="radio" name="serviceType" id="service-charter" value="charter"> Charter quote request</label>
      </div>
      <p class="note charter-caveat">On-demand charter is in development and is not yet offered. A charter quote request is an interest form only — Copper Mountain Air cannot book charter flights today.</p>
    </fieldset>
    <div class="row"><div class="field"><label for="pickup">Pickup location</label><input id="pickup" name="pickup" required placeholder="City, airport, or address"></div>
    <div class="field"><label for="dropoff">Drop-off location</label><input id="dropoff" name="dropoff" required placeholder="City, airport, or address"></div></div>
    <div class="row"><div class="field"><label for="weight">Weight &amp; dimensions <span class="hint">Optional</span></label><input id="weight" name="weight" placeholder="e.g. 4,000 lbs, 4 pallets 48×40×48 in"></div>
    <div class="field"><label for="pieces">Pieces or passengers <span class="hint">Optional</span></label><input id="pieces" name="pieces" placeholder="e.g. 6 pieces, or 3 passengers"></div></div>
    <div class="field"><label for="dates">Preferred dates <span class="hint">Optional</span></label><input id="dates" name="dates" placeholder="Ready date and needed-by date"></div>
    <div class="field"><label for="notes">Notes <span class="hint">Optional</span></label><textarea id="notes" name="notes" placeholder="Dock or liftgate needs, hazmat, special handling, or anything else we should know"></textarea></div>
    <input type="text" name="_honey" id="form-honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
    <div><button class="btn btn-primary" type="submit" id="trip-submit">Request a quote {ARROW}</button></div>
    <p class="note" id="form-status" role="status" aria-live="polite"></p>
    <p class="note">Requests go directly to <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a>. For immediate dispatch, call {PHONE_LINK}.</p>
  </form>
  <div class="contact-cards reveal">
    <div class="contact-card"><h3>Cargo ground fleet</h3><p>Ford E-150 cargo van for hot-shot and smaller loads, and a 26-ft Hino 268 box truck with liftgate for dock-height freight.</p></div>
    <div class="contact-card"><h3>Charter</h3><p>FAA Part 135 on-demand charter is in development and is not yet offered. Submit a quote request and we'll follow up when the service opens.</p></div>
    <div class="contact-card"><h3>Phone</h3><p>{PHONE_LINK}</p></div>
    <div class="contact-card"><h3>Hours</h3><p>{HOURS_HTML}</p></div>
  </div>
</div></section>"""

def contact(p):
    opts = ["Fuel", "FBO / ramp / hangar", "Cargo / freight", "Flight training", "Charter interest", "Billing / payment", "Other"]
    return page_hero("Contact", "Let's talk.", "Fuel, ramp space, a freight quote, or a question: send us a note.") + f"""
<section><div class="wrap split" style="align-items:start">
  <form class="form reveal" id="contact-form" data-to="{CONTACT_TO}" data-endpoint="{CONTACT_ENDPOINT}" action="{CONTACT_ENDPOINT}" method="POST">
    <div class="row"><div class="field"><label for="name">Name</label><input id="name" name="name" autocomplete="name" required></div>
    <div class="field"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="email" required></div></div>
    <div class="row"><div class="field"><label for="phone">Phone <span class="hint">Optional</span></label><input id="phone" name="phone" type="tel" autocomplete="tel"></div>
    <div class="field"><label for="company">Company <span class="hint">Optional</span></label><input id="company" name="company" autocomplete="organization"></div></div>
    <div class="field"><label for="topic">What can we help with?</label><select id="topic" name="topic" required>{''.join(f'<option>{html.escape(o)}</option>' for o in opts)}</select></div>
    <div class="field"><label for="message">Message</label><textarea id="message" name="message" required placeholder="Tail number and ETA, fuel needs, or shipment details (pickup, delivery, pieces, weight)"></textarea></div>
    <input type="text" name="_honey" id="form-honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
    <input type="hidden" name="_template" value="table"><input type="hidden" name="_captcha" value="false"><input type="hidden" name="_subject" value="Website inquiry — Copper Mountain Air">
    <div><button class="btn btn-primary" type="submit" id="contact-submit">Send message {ARROW}</button></div>
    <p class="note" id="form-status" role="status" aria-live="polite"></p>
    <p class="note">Messages go directly to <a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a>. For immediate ramp or fuel needs, call {PHONE_LINK}.</p>
  </form>
  <div class="contact-cards reveal">
    <div class="contact-card"><h3>Phone</h3><p>{PHONE_LINK}</p></div>
    <div class="contact-card"><h3>Email</h3><p><a href="mailto:{CONTACT_TO}">{CONTACT_TO}</a></p></div>
    <div class="contact-card"><h3>Hours</h3><p>{HOURS_HTML}</p></div>
    <div class="contact-card"><h3>Location</h3><p>Nogales International Airport (KOLS)<br>{STREET}<br>Nogales, AZ 85621</p></div>
    <div class="contact-card"><h3>Follow us</h3>{social_links()}</div>
  </div>
</div></section>"""

# ---------- BLOG ----------

def gallery_picture(item, p, sizes="(min-width: 900px) 33vw, (min-width: 600px) 50vw, 100vw", eager=False):
    widths = item["widths"]
    directory = item.get("dir", "assets/img/gallery")
    prefix = item.get("prefix", item["id"])
    mid = [w for w in widths if w >= 800] or widths[-1:]
    load = 'loading="eager"' if eager else 'loading="lazy"'
    return (
        f'<picture>'
        f'<source type="image/avif" srcset="{srcset_custom(p, directory, prefix, widths, "avif")}" sizes="{sizes}">'
        f'<source type="image/webp" srcset="{srcset_custom(p, directory, prefix, widths, "webp")}" sizes="{sizes}">'
        f'<img src="{p}{directory}/{prefix}-{mid[0]}.jpg" srcset="{srcset_custom(p, directory, prefix, widths, "jpg")}" sizes="{sizes}" '
        f'alt="{html.escape(gallery_copy(item, "alt"))}" width="{item["w"]}" height="{item["h"]}" {load} decoding="async">'
        f'</picture>'
    )

def gallery_items():
    items = list(GALLERY_MANIFEST["items"])
    aerial = CHARTS["airport-aerial"]
    items.append({
        "id": "aerial",
        "group": "At the field",
        "alt": aerial["alt"],
        "caption": "Aerial view of Nogales International Airport (KOLS), showing Runway 04/22, Taxiway A, and the ramp. USGS/NAIP imagery; not for navigation.",
        "dir": "assets/img/charts",
        "prefix": aerial["file"],
        "widths": aerial["widths"],
        "w": aerial["w"],
        "h": aerial["h"],
        "full": "assets/img/charts/kols-aerial.jpg",
    })
    return items

def gallery_full_url(item, p):
    if item.get("full"):
        return p + item["full"]
    directory = item.get("dir", "assets/img/gallery")
    prefix = item.get("prefix", item["id"])
    w = item["widths"][-1]
    return f"{p}{directory}/{prefix}-{w}.jpg"

def gallery(p):
    items = gallery_items()
    if is_es():
        groups = [("Wings & Wheels", "Wings & Wheels"), ("At the field", "En el campo")]
        intro = {
            "Wings & Wheels": "El primer Wings &amp; Wheels de Copper Mountain Air se celebró en el Aeropuerto Internacional de Nogales el 8 de noviembre de 2026.",
            "At the field": "Letreros de calles de rodaje, iluminación nocturna y una vista del campo en KOLS.",
        }
        hero = page_hero("Galería · KOLS", "En el campo de Nogales.",
                         "Fotografías del Aeropuerto Internacional de Nogales y del primer Wings &amp; Wheels de Copper Mountain Air, el 8 de noviembre de 2026.")
        help_txt = "La galería abre una imagen más grande en un cuadro de diálogo. Use las flechas para pasar de una foto a otra y Escape para cerrar."
        eyebrow = "Galería"
    else:
        groups = [("Wings & Wheels", "Wings & Wheels"), ("At the field", "At the field")]
        intro = {
            "Wings & Wheels": "Copper Mountain Air's first Wings &amp; Wheels was held at Nogales International Airport on November 8, 2026.",
            "At the field": "Taxiway signs, night lighting, and an aerial view of the field at KOLS.",
        }
        hero = page_hero("Gallery · KOLS", "On the field at Nogales.",
                         "Photographs from Nogales International Airport and Copper Mountain Air's first Wings &amp; Wheels on November 8, 2026.")
        help_txt = "The gallery opens a larger image in a dialog. Use the arrow keys to move between photos, and Escape to close."
        eyebrow = "Gallery"
    sections = []
    for i, (group, heading) in enumerate(groups):
        subset = [x for x in items if x["group"] == group]
        figures = []
        for j, item in enumerate(subset):
            full = gallery_full_url(item, p)
            eager = i == 0 and j < 3
            cap = gallery_copy(item, "caption")
            alt = gallery_copy(item, "alt")
            figures.append(
                f'<li><a class="gallery-item" href="{full}" data-caption="{html.escape(cap)}" data-alt="{html.escape(alt)}">'
                f'{gallery_picture(item, p, eager=eager)}'
                f'<span class="gallery-cap">{html.escape(cap)}</span></a></li>'
            )
        sections.append(
            f'<section class="{"sand" if i else ""}" id="{ "wings-and-wheels" if group == "Wings & Wheels" else "at-the-field" }">'
            f'<div class="wrap">'
            f'<div class="section-head reveal"><p class="eyebrow">{eyebrow}</p><h2>{html.escape(heading)}</h2><p>{intro[group]}</p></div>'
            f'<ul class="photo-grid" data-gallery>{"".join(figures)}</ul>'
            f'</div></section>'
        )
    return hero + "".join(sections) + f"""
<p class="sr-only" id="gallery-help">{help_txt}</p>
"""

# hook used below — gallery.ld is set when gallery() is first called; main() will call a wrapper.

def gallery_schema():
    images = []
    for x in gallery_items():
        images.append({
            "@type": "ImageObject",
            "contentUrl": SITE_URL + gallery_full_url(x, ""),
            "caption": gallery_copy(x, "caption"),
            "name": gallery_copy(x, "alt"),
        })
    return {
        "@context": "https://schema.org",
        "@type": "ImageGallery",
        "name": ("Galería fotográfica | Copper Mountain Air en el Aeropuerto Internacional de Nogales (KOLS)" if is_es()
                 else "Photo gallery | Copper Mountain Air at Nogales International Airport (KOLS)"),
        "url": SITE_URL + ("es/gallery.html" if is_es() else "gallery.html"),
        "isPartOf": {"@id": SITE_URL + "#business"},
        "associatedMedia": images,
    }

def gallery_page(p):
    return gallery(p)

def load_posts():
    posts = []
    d = os.path.join(ROOT, "posts")
    for fn in sorted(os.listdir(d), key=lambda n: n.replace("DRAFT-", ""), reverse=True):
        if not fn.endswith(".md") or fn.startswith("_"): continue
        raw = open(os.path.join(d, fn)).read()
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        fm = {}
        for line in m.group(1).splitlines():
            if not line.strip() or line.lstrip().startswith("#"): continue
            k, v = line.split(":", 1); v = re.sub(r"\s+#.*$", "", v.strip()) if not v.strip().startswith('"') else v.strip()
            fm[k.strip()] = v.strip().strip('"')
        body = markdown.markdown(m.group(2), extensions=["tables"])
        body = re.sub(r"<p>\{\{gallery:([^}]*)\}\}</p>", lambda mm: "{{GALLERY:" + mm.group(1).strip() + "}}", body)
        body = re.sub(r"<p>\{\{figure:([^|}]*)\|([^}]*)\}\}</p>", lambda mm: "{{FIGURE:" + mm.group(1).strip() + "|" + mm.group(2).strip() + "}}", body)
        body = re.sub(r"<p>\{\{chart:([^|}]*)\|([^}]*)\}\}</p>", lambda mm: "{{CHART:" + mm.group(1).strip() + "|" + mm.group(2).strip() + "}}", body)
        body = re.sub(r"<p>\{\{charts:([^}]*)\}\}</p>", lambda mm: "{{CHARTS:" + mm.group(1).strip() + "}}", body)
        fm["body"] = re.sub(r"\[([A-Z0-9][^\]<]*)\]", lambda mm: ph(mm.group(1)), body)  # highlight [PLACEHOLDERS]
        fm["source"] = "posts/" + fn
        fm["draft"] = fm.get("published", "false").lower() != "true"
        if fm.get("unlisted", "false").lower() == "true":
            # Unlisted: rendered only at preview/<token>/<file>.html, never in any list, sitemap or nav; always noindex.
            assert re.fullmatch(r"[a-z0-9]{10,}", fm.get("unlisted_token", "")), "unlisted posts need a random unlisted_token"
            UNLISTED.append(fm); continue
        if fm["draft"] and not SHOW_DRAFTS:
            print("  skipping unpublished post:", fn); continue
        posts.append(fm)
    return posts

def blog_index(posts):
    def f(p):
        if is_es():
            read_draft, read_more = "Leer el borrador", "Leer más"
            draft_badge = "Borrador · no publicado"
            hero = page_hero("Blog", "Desde la rampa.", "Noticias del aeropuerto, información para pilotos y consejos de flete desde el Aeropuerto Internacional de Nogales (KOLS) y el condado de Santa Cruz.")
            banner = '<div class="draft-banner">COMPILACIÓN LOCAL DE REVISIÓN: las notas marcadas como Borrador no están en el sitio en vivo.</div>'
        else:
            read_draft, read_more = "Read the draft", "Read more"
            draft_badge = "Draft · not published"
            hero = page_hero("Blog", "From the ramp.", "Airport news, pilot info and freight tips from Nogales International Airport (KOLS) and Santa Cruz County.")
            banner = '<div class="draft-banner">LOCAL DRAFT REVIEW BUILD: posts marked Draft are not on the live site.</div>'
        cards = "".join(f"""<article class="card post-card reveal"><div class="media">{img(x["image"], p, sizes="card")}</div><div class="body">
{'<span class="badge draft">' + draft_badge + '</span>' if x["draft"] else ''}{f'<p class="meta">{html.escape(fmt_date(x["date"]))}</p>' if x.get("date") and not x["date"].startswith("[") else ''}
<h3><a href="{LP}blog/{x["slug"]}.html" style="color:inherit;text-decoration:none">{html.escape(x["title"])}</a></h3><p>{html.escape(x["description"])}</p>
<a class="more" href="{LP}blog/{x["slug"]}.html">{read_draft if x["draft"] else read_more} {ARROW}</a></div></article>""" for x in posts)
        return hero + f"""
<section><div class="wrap">{banner if SHOW_DRAFTS else ''}{f'<div class="post-list">{cards}</div>' if posts else EMPTY_BLOG(p)}</div></section>"""
    return f

def EMPTY_BLOG(p):
    if is_es():
        return f"""<div class="split reveal"><div class="frame">{img("kols-guide", p)}</div><div><span class="badge soon">La primera nota, pronto</span>
<h2>Notas nuevas cada mes.</h2><p>Publicamos una nota cada mes: actualizaciones del aeropuerto KOLS, información para pilotos y consejos de flete para el condado de Santa Cruz. Vuelva pronto.</p>
<a class="btn btn-dark" href="{LP}fuel-fbo.html">Información de combustible y FBO {ARROW}</a></div></div>"""
    return f"""<div class="split reveal"><div class="frame">{img("kols-guide", p)}</div><div><span class="badge soon">First post coming soon</span>
<h2>New posts every month.</h2><p>We publish a new post each month: KOLS airport updates, pilot info, and freight tips for Santa Cruz County. Check back soon.</p>
<a class="btn btn-dark" href="{p}fuel-fbo.html">Fuel &amp; FBO info {ARROW}</a></div></div>"""

def chart_fig(cid, cap, p):
    meta = CHARTS[cid.strip()]
    src = f'{p}assets/img/charts/{meta["file"]}'
    if meta.get("widths"):
        widths = meta["widths"]
        d, prefix = "assets/img/charts", meta["file"]
        sz = SIZES["article"]
        mid = [w for w in widths if w >= 1200] or widths[-1:]
        full = f'{src}.{meta.get("full_ext", "jpg")}'
        picture = (
            f'<picture>'
            f'<source type="image/avif" srcset="{srcset_custom(p, d, prefix, widths, "avif")}" sizes="{sz}">'
            f'<source type="image/webp" srcset="{srcset_custom(p, d, prefix, widths, "webp")}" sizes="{sz}">'
            f'<img src="{p}{d}/{prefix}-{mid[0]}.jpg" srcset="{srcset_custom(p, d, prefix, widths, "jpg")}" sizes="{sz}" '
            f'alt="{html.escape(slot_alt(cid.strip(), meta["alt"]))}" width="{meta["w"]}" height="{meta["h"]}" loading="lazy" decoding="async">'
            f'</picture>'
        )
        cls = "article-fig" if meta.get("kind") == "photo" else "chart-fig"
        return (f'<figure class="{cls}">'
                f'<a href="{full}" target="_blank" rel="noopener">{picture}</a>'
                f'<figcaption>{cap.strip()}</figcaption></figure>')
    return (f'<figure class="chart-fig">'
            f'<a href="{src}.png" target="_blank" rel="noopener">'
            f'<picture><source type="image/webp" srcset="{src}.webp">'
            f'<img src="{src}.png" alt="{html.escape(slot_alt(cid.strip(), meta["alt"]))}" width="{meta["w"]}" height="{meta["h"]}" loading="lazy" decoding="async">'
            f'</picture></a><figcaption>{cap.strip()}</figcaption></figure>')

def expand(body, p):
    body = re.sub(r"\{\{GALLERY:([^}]*)\}\}", lambda m: '<div class="gallery">' + "".join(f'<figure>{img(s.strip(), p, sizes="third")}</figure>' for s in m.group(1).split(",")) + "</div>", body)
    body = re.sub(r"\{\{FIGURE:([^|]*)\|([^}]*)\}\}", lambda m: f'<figure class="article-fig">{img(m.group(1), p, sizes="article")}<figcaption>{m.group(2)}</figcaption></figure>', body)
    body = re.sub(r"\{\{CHART:([^|]*)\|([^}]*)\}\}", lambda m: chart_fig(m.group(1), m.group(2), p), body)
    def grid(m):
        items = [part.strip() for part in m.group(1).split(";;") if part.strip()]
        figs = []
        for item in items:
            cid, cap = item.split("|", 1)
            figs.append(chart_fig(cid, cap, p))
        return '<div class="article-charts">' + "".join(figs) + "</div>"
    return re.sub(r"\{\{CHARTS:([^}]*)\}\}", grid, body)

def fmt_date(d):
    """'2026-11-19' -> 'November 19, 2026' (or Spanish equivalent); anything else passes through."""
    import datetime
    try:
        dt = datetime.date.fromisoformat(d)
    except (ValueError, TypeError):
        return d
    if is_es():
        months = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
        return f"{dt.day} de {months[dt.month-1]} de {dt.year}"
    return dt.strftime("%B %-d, %Y")

def blog_post(x):
    def f(p):
        if is_es():
            eyebrow = f'<p class="eyebrow"><a href="{LP}blog/index.html" style="color:inherit">Blog</a></p>'
            draft = "Borrador · para revisión"
            unlisted_banner = "VISTA PREVIA NO LISTADA — no está enlazada en ninguna parte del sitio y está oculta para los buscadores. Comparta este enlace solo con quienes revisan la nota."
            draft_banner = f'BORRADOR — no publicada. Seth debe revisar y aprobar antes de que se publique. Archivo fuente: <code>{x["source"]}</code>'
            back = "← Todas las notas"
            untranslated = '<div class="draft-banner">Esta nota está disponible por ahora en inglés.</div>' if x.get("untranslated") else ""
        else:
            eyebrow = f'<p class="eyebrow"><a href="{p}blog/index.html" style="color:inherit">Blog</a></p>'
            draft = "Draft · for review"
            unlisted_banner = "UNLISTED PREVIEW — not linked anywhere on the site and hidden from search engines. Share this link only with people reviewing the post."
            draft_banner = f'DRAFT — not published. Seth to review and approve before this goes live. Source file: <code>{x["source"]}</code>'
            back = "← All posts"
            untranslated = ""
        return f"""<div class="page-hero"><div class="wrap">{'<span class="badge draft">' + draft + '</span>' if x["draft"] else ''}{eyebrow}<h1 style="text-transform:none;font-size:clamp(2rem,5vw,3.4rem)">{html.escape(x["title"])}</h1><p class="post-meta">Copper Mountain Air{" · " + html.escape(fmt_date(x["date"])) if x.get("date") and not x["date"].startswith("[") else ""}</p></div></div>
<section style="padding-top:0"><div class="wrap"><article class="article">
<div class="article-hero">{img(x["image"], p, eager=True, sizes="article")}</div>
{untranslated}{'<div class="draft-banner">' + unlisted_banner + '</div>' if x.get("unlisted") == "true" else ''}{f'<div class="draft-banner">{draft_banner}</div>' if x["draft"] else ''}
{expand(x["body"], p)}
<p style="margin-top:2.5rem"><a class="btn btn-dark" href="{LP}blog/index.html">{back}</a></p>
</article></div></section>"""
    return f


def parse_post_file(path, source):
    raw = open(path).read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    fm = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"): continue
        k, v = line.split(":", 1); v = re.sub(r"\s+#.*$", "", v.strip()) if not v.strip().startswith('"') else v.strip()
        fm[k.strip()] = v.strip().strip('"')
    body = markdown.markdown(m.group(2), extensions=["tables"])
    body = re.sub(r"<p>\{\{gallery:([^}]*)\}\}</p>", lambda mm: "{{GALLERY:" + mm.group(1).strip() + "}}", body)
    body = re.sub(r"<p>\{\{figure:([^|}]*)\|([^}]*)\}\}</p>", lambda mm: "{{FIGURE:" + mm.group(1).strip() + "|" + mm.group(2).strip() + "}}", body)
    body = re.sub(r"<p>\{\{chart:([^|}]*)\|([^}]*)\}\}</p>", lambda mm: "{{CHART:" + mm.group(1).strip() + "|" + mm.group(2).strip() + "}}", body)
    body = re.sub(r"<p>\{\{charts:([^}]*)\}\}</p>", lambda mm: "{{CHARTS:" + mm.group(1).strip() + "}}", body)
    fm["body"] = re.sub(r"\[([A-Z0-9][^\]<]*)\]", lambda mm: ph(mm.group(1)), body)
    fm["source"] = source
    fm["draft"] = fm.get("published", "false").lower() != "true"
    return fm

def load_translated_posts(posts):
    """Match published English posts to posts/es translations; fall back to English with a notice."""
    es_dir = os.path.join(ROOT, "posts", "es")
    by_slug = {}
    if os.path.isdir(es_dir):
        for fn in os.listdir(es_dir):
            if not fn.endswith(".md") or fn.startswith("_"): continue
            fm = parse_post_file(os.path.join(es_dir, fn), "posts/es/" + fn)
            by_slug[fm["slug"]] = fm
    out = []
    for x in posts:
        if x["slug"] in by_slug:
            tr = dict(by_slug[x["slug"]])
            tr["draft"] = x["draft"]
            tr["date"] = x.get("date") or tr.get("date")
            tr["image"] = tr.get("image") or x.get("image")
            tr["unlisted"] = x.get("unlisted")
            out.append(tr)
        else:
            y = dict(x)
            y["untranslated"] = True
            out.append(y)
    return out

# Merch catalog lives in tools/store_catalog.py so yearly lineups can be swapped in one place.
STORE_IMG_WIDTHS = storecat.STORE_IMG_WIDTHS
STORE_PRICES = storecat.STORE_PRICE_LABELS
STORE_SUPPLIES = storecat.STORE_SUPPLIES

def store_image_rel(slug, w, ext):
    """Versioned filename: slug-width.<contenthash>.ext — a new file when the mockup changes."""
    src = f"assets/img/store/{slug}-{w}.{ext}"
    ver = asset_ver(src)
    return f"assets/img/store/{slug}-{w}.{ver}.{ext}"


def store_image_sources(slug, p, hashed=True):
    """Store image URLs use a content-hash filename so caches cannot keep an old mockup.
    The staff catalog is sealed in tools/staff_merch_vault.json and is not rebuilt on
    deploy, so staff URLs keep the stable filename plus a query hash. A later mockup
    refresh then still resolves even if the vault is not resealed."""
    widths = STORE_IMG_WIDTHS
    sizes = "(max-width: 640px) 100vw, (max-width: 980px) 45vw, 30vw"
    mid = widths[-1]
    def href(w, ext):
        if hashed:
            return f"{p}{store_image_rel(slug, w, ext)}"
        rel = f"assets/img/store/{slug}-{w}.{ext}"
        return f"{p}{rel}?v={asset_ver(rel)}"
    def ss(ext):
        return ", ".join(f"{href(w, ext)} {w}w" for w in widths)
    return {
        "slug": slug,
        "full": href(mid, "jpg"),
        "sizes": sizes,
        "avif": ss("avif"),
        "webp": ss("webp"),
        "jpg": ss("jpg"),
        "width": mid,
        "height": mid,
    }


def staff_simple_sources(rel, p):
    """One 640px JPEG (staff-page Printful mockups). Every srcset points at it so the
    <picture> sources stay valid."""
    href = f"{p}{rel}?v={asset_ver(rel)}"
    one = f"{href} 640w"
    return {"slug": rel, "full": href, "sizes": "(max-width: 640px) 100vw, (max-width: 980px) 45vw, 30vw",
            "avif": one, "webp": one, "jpg": one, "width": 640, "height": 640}


def store_picture_html(src, alt, p, eager=False):
    alt = html.escape(alt)
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    zoom = "Ampliar imagen" if is_es() else "Click to enlarge"
    picture = (
        f'<picture>'
        f'<source type="image/avif" srcset="{src["avif"]}" sizes="{src["sizes"]}">'
        f'<source type="image/webp" srcset="{src["webp"]}" sizes="{src["sizes"]}">'
        f'<img src="{src["full"]}" srcset="{src["jpg"]}" sizes="{src["sizes"]}" '
        f'alt="{alt}" {load} decoding="async" width="{src["width"]}" height="{src["height"]}">'
        f'</picture>'
    )
    return (
        f'<button type="button" class="zoom-media" data-lightbox data-full="{html.escape(src["full"], quote=True)}" '
        f'data-alt="{alt}" aria-label="{zoom}">'
        f'{picture}'
        f'</button>'
    )


def store_product_picture(slug, alt, p, eager=False, hashed=True):
    return store_picture_html(store_image_sources(slug, p, hashed=hashed), alt, p, eager=eager)


HAT_VIEW_KEYS = {
    ("dad-hat", "black"): "dad-black", ("dad-hat", "khaki"): "dad-khaki", ("dad-hat", "navy"): "dad-navy",
    ("dad-hat", "spruce"): "dad-spruce",
    ("trucker", "black"): "trucker-black", ("trucker", "charcoal"): "trucker-charcoal",
    ("trucker", "navy-white"): "trucker-navy",
    ("structured", "black"): "structured-black", ("structured", "white"): "structured-white",
    # Nov 27, 2026 Printful colors (arched design)
    ("dad-hat", "cranberry"): "dad-cranberry", ("dad-hat", "dark-grey"): "dad-dark-grey",
    ("dad-hat", "green-camo"): "dad-green-camo",
    ("trucker", "cranberry"): "trucker-cranberry", ("trucker", "red"): "trucker-red",
    ("trucker", "dark-heather-gray"): "trucker-dark-heather-gray", ("trucker", "evergreen"): "trucker-evergreen",
}


def hat_views(item, sid, col, p, es, hashed=True):
    """Front (the embroidered design) plus side and back photos of the same blank."""
    key = HAT_VIEW_KEYS.get((item.get("hat") or sid, col["id"]))
    if not key or not col["image"].startswith("hat-pf-"):
        return None
    base = col["alt_es"] if es else col["alt"]
    out = [{"label": "Frente" if es else "Front", "alt": base, **store_image_sources(col["image"], p, hashed=hashed)}]
    for view, en, sp in (("side", "Side", "Lado"), ("back", "Back", "Atrás")):
        out.append({
            "label": sp if es else en,
            "alt": f"{base} — {'vista ' + ('lateral' if view == 'side' else 'trasera') if es else view + ' view'}",
            **store_image_sources(f"hat-view-{key}-{view}", p, hashed=hashed),
        })
    return out


def runway_views(item, sid, col, p, es, hashed=True):
    """Front left-chest crest plus the back poster, when both flats were refreshed."""
    if item.get("id") != "runway-approach":
        return None
    front_src = None
    back_src = None
    if col.get("image") == "runway-approach-navy-tee-front":
        front_src = store_image_sources("runway-approach-navy-tee-front", p, hashed=hashed)
        back_src = store_image_sources("v2-back-print-navy-tee", p, hashed=hashed)
    elif col.get("simple_img", "").endswith("-front-640.jpg"):
        front_rel = col["simple_img"]
        back_rel = front_rel.replace("-front-640.jpg", "-640.jpg")
        if not os.path.exists(os.path.join(ROOT, back_rel)):
            return None
        front_src = staff_simple_sources(front_rel, p)
        back_src = staff_simple_sources(back_rel, p)
    if not front_src or not back_src:
        return None
    base = col["alt_es"] if es else col["alt"]
    return [
        {"label": "Frente" if es else "Front",
         "alt": base if es else base,
         **front_src},
        {"label": "Atrás" if es else "Back",
         "alt": (base + " — vista trasera con el cartel de la pista") if es else (base + " — back view with the runway poster"),
         **back_src},
    ]


def polo_views(sid, col, p, es, hashed=True):
    """Full polo (front) plus an embroidery close-up of the crest."""
    if sid not in ("polo", "womens-polo"):
        return None
    base = col["alt_es"] if es else col["alt"]
    if not os.path.exists(os.path.join(ROOT, "assets", "img", "store", f'{col["image"]}-closeup-1024.jpg')):
        # Printful's own photo only (no embroidery close-up exists for this color): single view
        return None
    return [
        {"label": "Polo" if es else "Polo", "alt": base, **store_image_sources(col["image"], p, hashed=hashed)},
        {"label": "Bordado" if es else "Embroidery",
         "alt": base + (" — primer plano del bordado" if es else " — embroidery close-up"),
         **store_image_sources(col["image"] + "-closeup", p, hashed=hashed)},
    ]


def checkout_links():
    """{ "product|style|color|size": url } from tools/checkout_links.json (empty when missing)."""
    if not CHECKOUT_ENABLED:
        return {}
    try:
        with open(CHECKOUT_LINKS_FILE, encoding="utf-8") as fh:
            return {k: v for k, v in json.load(fh).items() if v and not k.startswith("_")}
    except (OSError, ValueError):
        return {}


def checkout_key(product, style, color, size=""):
    return "|".join([product, style, color, size or ""])


def store_variant_payload(item, p, es, staff=False):
    """JSON for the garment picker: every style/color carries its mockup URLs."""
    if item.get("picker") != "apparel":
        return None
    styles = {}
    hashed = not staff
    for sid, data in item["styles"].items():
        label = (item.get("style_labels", {}).get(sid) or storecat.STYLE_LABELS[sid])[1 if es else 0]
        colors = []
        for col in data["colors"]:
            src = staff_simple_sources(col["simple_img"], p) if col.get("simple_img") else store_image_sources(col["image"], p, hashed=hashed)
            entry = {
                "id": col["id"],
                "label": (col["label"][1 if es else 0] if col.get("label") else
                          storecat.COLOR_LABELS.get(col["id"], (col["id"], col["id"]))[1 if es else 0]),
                "alt": col["alt_es"] if es else col["alt"],
                **src,
            }
            views = (hat_views(item, sid, col, p, es, hashed=hashed)
                     or polo_views(sid, col, p, es, hashed=hashed)
                     or runway_views(item, sid, col, p, es, hashed=hashed))
            if views:
                entry["views"] = views
            if col.get("staffFile"):
                entry["staffFile"] = col["staffFile"]
            if "sizes" in col:
                entry["sizes"] = col["sizes"]
            if "buySizes" in col:
                entry["buySizes"] = col["buySizes"]
            if col.get("pf"):
                entry["pf"] = col["pf"]
            colors.append(entry)
        sizes = data.get("sizes") or item.get("sizes") or []
        styles[sid] = {
            "id": sid,
            "label": label,
            "price": f"${item['price']}" if item.get("price") else STORE_PRICES[sid],
            "sizes": sizes,
            "sizeLabels": data.get("size_labels_es" if es else "size_labels_en") or {},
            "colors": colors,
        }
        if item.get("price_by_size"):
            styles[sid]["priceBySize"] = dict(item["price_by_size"])
        if CHECKOUT_ENABLED:
            links = checkout_links()
            styles[sid]["links"] = {
                f"{col['id']}|{sz}": links[checkout_key(item["id"], sid, col["id"], sz)]
                for col in data["colors"] for sz in (sizes or [""])
                if checkout_key(item["id"], sid, col["id"], sz) in links
            }
    style, color = storecat.product_default(item)
    return {
        "id": item["id"],
        "defaultStyle": style,
        "defaultColor": color["id"],
        "hideColor": bool(item.get("hide_color")),
        "sizes": styles[style]["sizes"],
        "note": item.get("note_es") if es else item.get("note"),
        "styles": styles,
        "labels": {
            "style": (item["style_label"][1 if es else 0] if item.get("style_label") else ("Estilo" if es else "Style")),
            "color": "Color" if es else "Color",
            "size": "Talla" if es else "Size",
        },
    }


def default_size(sizes):
    """M when offered, else the second size, else the only size."""
    if "M" in sizes:
        return "M"
    return sizes[1] if len(sizes) > 1 else (sizes[0] if sizes else "")


def store_picker_html(payload, es):
    if not payload:
        return ""
    style0 = payload["defaultStyle"]
    color0 = payload["defaultColor"]
    styles = payload["styles"]
    labels = payload["labels"]
    def opts(pairs, selected):
        out = []
        for value, label in pairs:
            sel = " selected" if value == selected else ""
            out.append(f'<option value="{html.escape(value, quote=True)}"{sel}>{html.escape(label)}</option>')
        return "".join(out)
    style_opts = opts([(sid, styles[sid]["label"]) for sid in styles], style0)
    color_opts = opts([(c["id"], c["label"]) for c in styles[style0]["colors"]], color0)
    size_labels = styles[style0].get("sizeLabels") or {}
    size_opts = opts([(sz, size_labels.get(sz, sz)) for sz in payload["sizes"]], default_size(payload["sizes"]))
    style_row = ""
    if len(styles) > 1:
        style_row = (
            f'            <label class="opt">{html.escape(labels["style"])}'
            f'<select class="opt-style" data-opt="style" aria-label="{html.escape(labels["style"], quote=True)}">{style_opts}</select></label>\n'
        )
    color_row = ""
    if not payload.get("hideColor") and (len(styles[style0]["colors"]) or any(len(st["colors"]) > 0 for st in styles.values())):
        color_row = (
            f'            <label class="opt">{html.escape(labels["color"])}'
            f'<select class="opt-color" data-opt="color" aria-label="{html.escape(labels["color"], quote=True)}">{color_opts}</select></label>\n'
        )
    size_row = ""
    if payload["sizes"]:
        size_row = (
            f'            <label class="opt{" opt-wide" if size_labels and max(len(v) for v in size_labels.values()) > 14 else ""}">{html.escape(labels["size"])}'
            f'<select class="opt-size" data-opt="size" aria-label="{html.escape(labels["size"], quote=True)}">{size_opts}</select></label>\n'
        )
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return (
        f'            <script type="application/json" class="product-data">{data}</script>\n'
        f'            <div class="product-opts">\n'
        f'{style_row}{color_row}{size_row}'
        f'            </div>\n'
    )


def store_buy_html(item, style, color, payload, buy_label, buy_note, es):
    """Buy control. Flag off: the disabled placeholder. Flag on: a link to the checkout for the selection."""
    placeholder = (
        f"            <button type=\"button\" class=\"btn btn-primary buy-placeholder\" disabled aria-disabled=\"true\">{buy_label}</button>\n"
        f"            <p class=\"buy-note\">{buy_note}</p>\n"
    )
    if not CHECKOUT_ENABLED:
        return placeholder
    links = checkout_links()
    if payload:
        sizes = payload["styles"][style]["sizes"]
        key = checkout_key(item["id"], style, color["id"], default_size(sizes))
    else:
        key = checkout_key(item["id"], item["kind"], "", "")
    url = links.get(key)
    if not url:   # no checkout link configured for this item yet: keep it honest
        return placeholder
    label = "Comprar" if es else "Buy now"
    note = ("Se imprime bajo pedido. Solo envíos en EE. UU.; el envío y el impuesto se suman en la caja segura de Printful."
            if es else "Printed to order. US shipping only; shipping and tax are added at Printful’s secure checkout.")
    return (
        f"            <a class=\"btn btn-primary buy-link\" data-buy href=\"{html.escape(url, quote=True)}\" target=\"_blank\" rel=\"noopener\">{label}</a>\n"
        f"            <p class=\"buy-note\">{note}</p>\n"
    )


def _staff_payload(item, payload, es):
    """Add CMA cost fields. Only used for the unlisted staff page."""
    name = item["name_es"] if es else item["name"]
    if payload:
        payload = json.loads(json.dumps(payload))
        payload["name"] = name
        for sid, st in payload["styles"].items():
            spec = staffcost.COSTS[staffcost.cost_key(item, sid)]
            st["costKind"] = spec["kind"]
            st["costCents"] = spec["sizes"]
            if spec.get("by_color"):
                st["costByColor"] = spec["by_color"]
            own = (item.get("styles", {}).get(sid) or {}).get("cost_by_color")
            if own is not None:
                st["costByColor"] = own
            if spec.get("note"):
                st["costNote"] = spec["note"]
        return payload
    spec = staffcost.COSTS[staffcost.cost_key(item, item.get("kind"))]
    return {
        "id": item["id"],
        "name": name,
        "simple": True,
        "costKind": spec["kind"],
        "costCents": spec["sizes"],
        "costNote": spec.get("note") or "",
        "styles": {},
    }


def staff_add_html():
    return (
        '            <div class="staff-add">\n'
        '              <label class="qty">Qty'
        '<input class="opt-qty" type="number" inputmode="numeric" min="1" max="20" value="1" aria-label="Quantity"></label>\n'
        '              <button type="button" class="btn btn-primary staff-add-btn">Add to request</button>\n'
        '            </div>\n'
    )


def _check_staff_costs(items):
    for item in items:
        if item.get("picker") != "apparel":
            staffcost.unit(item["kind"], "", "")
            continue
        for sid, data in item["styles"].items():
            key = staffcost.cost_key(item, sid)
            sizes = data.get("sizes") or item.get("sizes") or [""]
            if not sizes:
                sizes = [""]
            for col in data["colors"]:
                csizes = col.get("sizes") if "sizes" in col else sizes
                for sz in (csizes or [""]):
                    got = _staff_unit(item, sid, sz, col["id"])
                    if not isinstance(got["cents"], int) or got["cents"] <= 0:
                        raise ValueError(f"bad CMA cost {item['id']} {sid} {col['id']} {sz}")


def store_cards_html(items, p, es, buy_label, buy_note, eager_count=0, staff=False):
    cards = []
    for i, item in enumerate(items):
        style, color = storecat.product_default(item)
        price = f"${item['price']}" if item.get("price") else STORE_PRICES[style if item.get("picker") == "apparel" else item["kind"]]
        name = item["name_es"] if es else item["name"]
        eyebrow = storecat.product_eyebrow(item, style, color["id"], es=es)
        desc = item["desc_es"] if es else item["desc"]
        alt = color["alt_es"] if es else color["alt"]
        pic = (store_picture_html(staff_simple_sources(color["simple_img"], p), alt, p, eager=i < eager_count)
               if color.get("simple_img") else
               store_product_picture(color["image"], alt, p, eager=i < eager_count, hashed=not staff))
        payload = store_variant_payload(item, p, es, staff=staff)
        if staff:
            payload = _staff_payload(item, payload, es)
        picker_payload = payload if payload and payload.get("styles") else None
        picker = store_picker_html(picker_payload, es)
        if staff and payload and not payload.get("styles"):
            raw = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
            picker = f'            <script type="application/json" class="product-data">{raw}</script>\n' + picker
        if staff:
            sizes = []
            if payload and payload.get("styles"):
                sizes = payload["styles"][style]["sizes"]
            info = _staff_unit(
                item, style if item.get("picker") == "apparel" else item.get("kind"),
                default_size(sizes) if sizes else "",
                color["id"] if item.get("picker") == "apparel" else "",
            )
            price_html = (
                f'            <p class="price"><span data-price>{staffcost.money(info["cents"])}</span> '
                f'<span class="cost-tag">CMA cost</span></p>\n'
            )
            hidden_flag = "" if info["kind"] == "retail_placeholder" else " hidden"
            flag = (
                f'            <p class="staff-cost-flag" data-cost-flag{hidden_flag}>'
                'Retail price. Printful’s public catalog does not list a wholesale cost for this item.'
                '</p>\n'
            )
            action_html = staff_add_html() + flag
        else:
            price_html = f"            <p class=\"price\" data-price>{price}</p>\n"
            action_html = store_buy_html(item, style, color, payload, buy_label, buy_note, es)
        has_views = bool(payload and any(c.get("views") for st in payload["styles"].values() for c in st["colors"]))
        views_label = ("Vistas del producto" if es else "Product views") if item["id"].endswith("polo") or item["id"] == "runway-approach" else ("Vistas de la gorra" if es else "Cap views")
        thumbs = (
            f'          <div class="media-thumbs" role="group" aria-label="{views_label}"></div>\n'
            if has_views else ""
        )
        cards.append(
            "        <article class=\"product-card\""
            + f" id=\"p-{html.escape(item['id'], quote=True)}\""
            + (f" data-product=\"{html.escape(item['id'], quote=True)}\"" if payload else "")
            + ">\n"
            f"          <div class=\"media\">{pic}</div>\n"
            f"{thumbs}"
            "          <div class=\"body\">\n"
            + ("" if item.get("no_eyebrow") else f"            <p class=\"eyebrow\">{eyebrow}</p>\n") +
            f"            <h3>{name}</h3>\n"
            f"            <p>{desc}</p>\n"
            f"{picker}"
            f"{price_html}"
            f"{action_html}"
            "          </div>\n"
            "        </article>"
        )
    return "\n".join(cards)


def _public_all_combos(items):
    """Public store: same styles and colors as the staff page (Seth, Dec 16), without the STAFF polo
    cards. Wholesale costs and Printful IDs stay off the public page; retail prices still come from
    STORE_PRICES, and checkout links from tools/checkout_links.json."""
    out = _add_all_combos(_add_womens_long_sleeve(items))
    for item in out:
        for data in (item.get("styles") or {}).values():
            data.pop("cost_by_color", None)
            for col in data.get("colors", []):
                if col.get("simple_img") and col["id"] in storecat.COLOR_LABELS:
                    col["label"] = (col["label"][0], storecat.COLOR_LABELS[col["id"]][1])
                col.pop("pf", None)
                col.pop("staffFile", None)
    return _public_buyable_only(out)


def _public_buyable_only(items):
    """Public store shows only what can be bought (Seth, Dec 16): keep a size only when
    tools/checkout_links.json has a link for it, drop colors with no buyable size, styles with no
    buyable color, and cards with no buyable style. Per-color buyable sizes go to the picker as
    "buySizes". With checkout off, nothing is filtered."""
    if not CHECKOUT_ENABLED:
        return items
    links = checkout_links()
    out = []
    for item in items:
        if item.get("picker") != "apparel":
            out.append(item)
            continue
        styles = {}
        for sid, data in item["styles"].items():
            style_sizes = list(data.get("sizes") or item.get("sizes") or [])
            cols = []
            for col in data.get("colors", []):
                own = col.pop("sizes", None)
                cand = [z for z in (own if own else style_sizes) if z in style_sizes or not style_sizes] or [""]
                if not style_sizes:
                    cand = [""]
                buy = [z for z in cand if checkout_key(item["id"], sid, col["id"], z) in links]
                if not buy:
                    continue
                col["buySizes"] = [z for z in buy if z]
                cols.append(col)
            if not cols:
                continue
            data = dict(data)
            data["colors"] = cols
            if style_sizes:
                data["sizes"] = [z for z in style_sizes if any(z in c["buySizes"] for c in cols)]
            styles[sid] = data
        if not styles:
            continue
        item = dict(item)
        item["styles"] = styles
        if item.get("default_style") not in styles:
            item.pop("default_style", None)
        out.append(item)
    return out


def store(p):
    es = is_es()
    featured = dict(storecat.featured_collection())
    featured["products"] = _public_all_combos(featured["products"])
    past = []
    for coll in storecat.past_collections():
        coll = dict(coll)
        coll["products"] = _public_all_combos(coll["products"])
        past.append(coll)
    tagline = storecat.collection_tagline(featured, es=es)
    if es:
        hero_eyebrow, hero_h1 = "Mercancía oficial · KOLS", "Lleva KOLS. Representa Nogales."
        hero_lede = "Equipo de Copper Mountain Air, el FBO y operador de carga en el Aeropuerto Internacional de Nogales. Camisetas suaves, una sudadera pesada, gorras bordadas y esenciales de hangar, impresos bajo pedido. La compra en línea aún no está abierta."
        hero_note = "El pago en línea estará disponible pronto. Hasta entonces, cada botón dice Próximamente."
        buy_label, buy_note = "Próximamente", "La compra en línea aún no está abierta."
        supplies_eyebrow, supplies_h2 = "Artículos para pilotos", "Cartas, plotters y bitácoras en el mostrador."
        supplies_lede = (
            f"Cartas, plotters, computadoras de vuelo E6B, bitácoras y otros artículos para pilotos están disponibles en el mostrador del FBO en el Aeropuerto Internacional de Nogales (KOLS). "
            f"Pase durante el horario de atención o llame al {PHONE_LINK} para ver lo que hay en existencia. También puede <a href=\"{LP}contact.html\">enviarnos un mensaje</a>."
        )
        notes_eyebrow, notes_h2 = "En el FBO", "Pase a ver las muestras."
        notes_lede = (
            f"Habrá muestras de la mercancía en el FBO de KOLS. Para artículos de piloto, llame al {PHONE_LINK} o deténgase en {STREET}, Nogales, AZ. "
            f"Horario: {hours_text()}."
        )
        lineup_h = f"Toda la mercancía · {featured['title_es']}"
        past_eyebrow, past_intro_h, past_lede = (
            "Colecciones anteriores",
            "Siguen en la tienda.",
            "Las líneas de años anteriores se pueden seguir pidiendo. No se retiran cuando sale una colección nueva.",
        )
    else:
        hero_eyebrow, hero_h1 = "Official merch · KOLS", "Wear KOLS. Rep Nogales."
        hero_lede = "Field-ready gear from Copper Mountain Air — the FBO and cargo operator at Nogales International. Soft tees, a heavyweight hoodie, embroidered caps, and a few hangar essentials, printed to order. Online checkout is not open yet."
        hero_note = "Online checkout is coming soon. Until then, items can’t be ordered from this page."
        buy_label, buy_note = "Coming soon", "Online checkout is not open yet."
        supplies_eyebrow, supplies_h2 = "Pilot Supplies", "Charts, plotters and logbooks at the counter."
        supplies_lede = (
            f"Charts, plotters, E6B flight computers, logbooks and other pilot supplies are available at the FBO counter at Nogales International Airport (KOLS). "
            f"Stop by during business hours or call {PHONE_LINK} to see what we have on hand. You can also <a href=\"{LP}contact.html\">send a message</a>."
        )
        notes_eyebrow, notes_h2 = "At the FBO", "Come see the samples."
        notes_lede = (
            f"Merch samples will be on display at the FBO at KOLS. For pilot supplies, call {PHONE_LINK} or stop by at {STREET}, Nogales, AZ. "
            f"Hours: {HOURS}."
        )
        lineup_h = f"All merch · {featured['title']}"
        past_eyebrow, past_intro_h, past_lede = (
            "Past Collections",
            "Still available.",
            "Earlier lineups stay in the shop — you can still order them when a new collection drops.",
        )

    if CHECKOUT_ENABLED:
        if es:
            hero_lede = hero_lede.replace(" La compra en línea aún no está abierta.", " Pida en línea.")
            hero_note = "Se imprime bajo pedido. Elija estilo, color y talla y pague en un pago seguro."
        else:
            hero_lede = hero_lede.replace(" Online checkout is not open yet.", " Order online.")
            hero_note = "Printed to order. Choose a style, color and size, then check out securely."
    gear_eyebrow = featured["title_es"] if es else featured["title"]
    gear_h2 = featured["h2_es"] if es else featured["h2"]
    gear_lede = featured["lede_es"] if es else featured["lede"]
    if CHECKOUT_ENABLED:
        gear_lede = (gear_lede.replace(" Los botones de compra se activarán cuando esté conectado el pago.", "")
                     if es else gear_lede.replace(" Buy buttons will go live once checkout is connected.", ""))

    card_html = store_cards_html(featured["products"], p, es, buy_label, buy_note, eager_count=3)

    past_html = ""
    if past:
        blocks = []
        for coll in past:
            title = coll["title_es"] if es else coll["title"]
            cards = store_cards_html(coll["products"], p, es, buy_label, buy_note)
            blocks.append(
                '      <div class="past-collection" id="collection-' + str(coll["year"]) + '">\n'
                '        <h3 class="past-collection-title">' + title + '</h3>\n'
                '        <div class="store-grid">\n' + cards + '\n        </div>\n'
                '      </div>'
            )
        past_html = (
            '\n  <section class="store-grid-section store-past" id="past-collections" aria-labelledby="past-heading">\n'
            '    <div class="wrap">\n'
            '      <div class="section-head">\n'
            '        <p class="eyebrow">' + past_eyebrow + '</p>\n'
            '        <h2 id="past-heading">' + past_intro_h + '</h2>\n'
            '        <p>' + past_lede + '</p>\n'
            '      </div>\n'
            + "\n".join(blocks) +
            '\n    </div>\n'
            '  </section>\n'
        )

    supplies = []
    for item in STORE_SUPPLIES:
        name = item["name_es"] if es else item["name"]
        desc = item["desc_es"] if es else item["desc"]
        supplies.append(
            "        <article class=\"supply-card\">\n"
            f"          <span class=\"ic\">{ico(item['icon'])}</span>\n"
            f"          <h3>{name}</h3>\n"
            f"          <p>{desc}</p>\n"
            "        </article>"
        )
    supply_html = "\n".join(supplies)
    return f"""
  <section class="page-hero store-hero">
    <div class="wrap">
      <p class="eyebrow">{hero_eyebrow}</p>
      <h1>{hero_h1}</h1>
      <p>{hero_lede}</p>
      <p class="hero-ship">{hero_note}</p>
    </div>
  </section>

  <section class="store-intro" id="gear">
    <div class="wrap section-head">
      <p class="eyebrow">{gear_eyebrow}</p>
      <h2>{gear_h2}</h2>
      <p>{gear_lede}</p>
      <p class="collection-note">{tagline}</p>
    </div>
  </section>

  <section class="store-grid-section" aria-labelledby="lineup-heading">
    <div class="wrap">
      <h2 id="lineup-heading" class="visually-hidden">{lineup_h}</h2>
      <div class="store-grid">
{card_html}
      </div>
    </div>
  </section>
{past_html}
  <section class="store-supplies" id="pilot-supplies" aria-labelledby="supplies-heading">
    <div class="wrap">
      <div class="section-head">
        <p class="eyebrow">{supplies_eyebrow}</p>
        <h2 id="supplies-heading">{supplies_h2}</h2>
        <p>{supplies_lede}</p>
      </div>
      <div class="supply-grid">
{supply_html}
      </div>
    </div>
  </section>

  <section class="sand store-notes">
    <div class="wrap">
      <div class="section-head">
        <p class="eyebrow">{notes_eyebrow}</p>
        <h2>{notes_h2}</h2>
        <p>{notes_lede}</p>
      </div>
    </div>
  </section>
"""

# Staff-only STAFF polo cards: same blanks, colors, sizes and CMA cost as the regular polos,
# with "STAFF" stitched under the left-chest crest. Not shown on the public store.
STAFF_POLO_FILES = {
    # color id -> Printful file library id. Light thread on dark shirts, dark thread on light shirts.
    "dark": "1146718844",
    "light": "1146718906",
}
STAFF_POLO_LIGHT_THREAD_COLORS = {"navy", "black", "red", "steel"}


def _staff_polo_cards(items):
    import copy
    out = []
    for item in items:
        out.append(item)
        if item["id"] not in ("cma-polo", "cma-womens-polo"):
            continue
        card = copy.deepcopy(item)
        women = item["id"] == "cma-womens-polo"
        card["id"] = "cma-staff-womens-polo" if women else "cma-staff-polo"
        card["name"] = "CMA Staff Polo (Women's) - STAFF version" if women else "CMA Staff Polo - STAFF version"
        card["name_es"] = card["name"]
        card["desc"] = ("The Copper Mountain Air crest with STAFF stitched underneath, embroidered on the left chest of a "
                        + ("soft Gildan piqué polo." if women else "premium Port Authority polo.")
                        + " Staff page only.")
        card["desc_es"] = card["desc"]
        style = "womens-polo" if women else "polo"
        for col in card["styles"][style]["colors"]:
            col["image"] = ("staff-polo-womens-" if women else "staff-polo-k500-") + col["id"]
            col.pop("views", None)
            fid = STAFF_POLO_FILES["dark" if col["id"] in STAFF_POLO_LIGHT_THREAD_COLORS else "light"]
            col["staffFile"] = fid
        out.append(card)
    return out


# Staff-only "Women's long sleeve" style, added next to each unisex "Long sleeve" option.
# Blank: Bella + Canvas 3501 (Printful catalog 356). Printful's women's long-sleeve category lists no
# women's-cut long-sleeve tee (Bella + Canvas 6500 is not offered), and the 3501 is the closest fitted
# long sleeve; it comes in women's-friendly XS-2XL. Same print files, ink and placement as the unisex
# long sleeve of that design. Mockups: Printful's own flat front photos of the 3501
# (cma-merch/womens-ls/build_wls.py). Not shown on the public store.
WLS_STYLE = "womens-long-sleeve"
WLS_SIZES = ["XS", "S", "M", "L", "XL", "2XL"]
WLS_MULTI = ["navy", "black", "maroon", "forest-green", "red", "royal", "military-green"]
WLS_COLORS = {
    "ridgeline": ["white"],
    "left-chest": WLS_MULTI,
    "collegiate": ["navy"],
    "greetings": ["white"],
    "lousy": ["white"],
    "crosswind": ["navy"],
    "runway-0422": ["navy"],
    "sectional": ["white"],
    "topo": ["navy"],
    "luggage-tag-tee": ["white"],
    "line-crew": WLS_MULTI,
}
WLS_PHRASE = {
    "ridgeline": ("printed with a wide mountain ridgeline and the Copper Mountain Air wordmark", "con una línea de montañas y el logotipo de Copper Mountain Air"),
    "left-chest": ("with a small left-chest Copper Mountain Air crest", "con un pequeño emblema de Copper Mountain Air en el pecho izquierdo"),
    "collegiate": ("printed with arched NOGALES, ARIZONA and a big KOLS", "con NOGALES en arco, ARIZONA y un KOLS grande"),
    "greetings": ("printed with the Greetings from Nogales postcard", "con la postal Greetings from Nogales"),
    "lousy": ("printed with the Nogales lousy t-shirt souvenir stack", "con el clásico recuerdo de Nogales y la camiseta"),
    "crosswind": ("printed with I survived the Nogales crosswind and a windsock", "con I survived the Nogales crosswind y una manga de viento"),
    "runway-0422": ("printed with big 04/22 runway numerals and threshold stripes", "con los números de pista 04/22 y franjas de umbral"),
    "sectional": ("printed with a stylized KOLS sectional chart", "con una carta seccional estilizada de KOLS"),
    "topo": ("printed with topographic contours around the CMA peak", "con curvas topográficas alrededor de la cumbre de CMA"),
    "luggage-tag-tee": ("printed with a vintage Nogales airline luggage tag", "con una etiqueta de equipaje antigua de Nogales"),
    "line-crew": ("with a left-chest Copper Mountain Air Line Crew crest", "con el emblema Line Crew de Copper Mountain Air en el pecho izquierdo"),
}


def _add_womens_long_sleeve(items):
    import copy
    out = []
    for item in items:
        cols = WLS_COLORS.get(item["id"])
        if not cols or "long-sleeve" not in item.get("styles", {}):
            out.append(item)
            continue
        item = copy.deepcopy(item)
        en, es = WLS_PHRASE[item["id"]]
        colors = []
        for cid in cols:
            cen, ces = storecat.COLOR_LABELS[cid]
            colors.append(storecat.c(
                cid, f"wls-{item['id']}-{cid}",
                f"{cen} Bella+Canvas women's long sleeve tee {en}",
                f"Camiseta de manga larga de mujer Bella+Canvas {ces.lower()} {es}"))
        new_styles = {}
        for sid, data in item["styles"].items():
            new_styles[sid] = data
            if sid == "long-sleeve":
                new_styles[WLS_STYLE] = {
                    "colors": colors, "sizes": WLS_SIZES,
                    "size_labels_en": {z: f"Women's {z}" for z in WLS_SIZES},
                    "size_labels_es": {z: f"Mujer {z}" for z in WLS_SIZES},
                }
        item["styles"] = new_styles
        labels = dict(item.get("style_labels", {}))
        labels[WLS_STYLE] = ("Women's long sleeve", "Manga larga de mujer")
        item["style_labels"] = labels
        out.append(item)
    return out


# Staff page: every Printful style and in-stock color for each design (Seth, Dec 15: "As many options as
# possible"). Data comes from tools/staff_allcombos.json, written by /workspace/cma-merch/allcombos/integrate.py.
# Existing colors keep their mockups; new colors use Printful's own mockup of that exact variant with the
# matching light or dark ink/thread file. Prices are Printful wholesale per color and size; an existing
# page price is never raised (lower of the two). Every color carries its Printful product, variant IDs
# and print file ID so the request email can list them.
STAFF_ALLCOMBOS_FILE = os.path.join(ROOT, "tools", "staff_allcombos.json")
STAFF_STYLE_ORDER = ["tee", "long-sleeve", "womens-long-sleeve", "hoodie", "quarter-zip", "jacket", "polo",
                     "womens-polo", "womens-tee", "womens-hoodie", "youth-tee", "youth-hoodie"]
STAFF_SIZE_ORDER = ["XS", "S", "M", "L", "XL", "2XL", "3XL", "4XL", "5XL"]
STAFF_STYLE_WORD = {"tee": "tee", "long-sleeve": "long sleeve tee", "womens-long-sleeve": "women's long sleeve tee",
                    "hoodie": "hoodie", "quarter-zip": "quarter zip", "jacket": "windbreaker", "polo": "polo",
                    "womens-polo": "women's polo", "womens-tee": "women's tee", "womens-hoodie": "women's hoodie",
                    "youth-tee": "youth tee", "youth-hoodie": "youth hoodie"}


def _norm_size(z):
    return "" if z == "One size" else z


def _extend_labels(base, sizes):
    if not base:
        return {}
    out = dict(base)
    prefix = None
    for z, lab in base.items():
        if lab.endswith(z) and lab != z:
            prefix = lab[: -len(z)]
            break
    for z in sizes:
        if z not in out and prefix is not None:
            out[z] = prefix + z
    return out


def _add_all_combos(items):
    import copy
    try:
        with open(STAFF_ALLCOMBOS_FILE, encoding="utf-8") as fh:
            ac = json.load(fh)
    except OSError:
        return items
    lab_en, lab_es = {}, {}
    for it in items:
        for sid, d in (it.get("styles") or {}).items():
            if d.get("size_labels_en") and len(d["size_labels_en"]) >= len(lab_en.get(sid, {})):
                lab_en[sid] = d["size_labels_en"]
                lab_es[sid] = d.get("size_labels_es") or {}
    out = []
    for item in items:
        spec = ac.get(item["id"])
        if not spec or item.get("picker") != "apparel":
            out.append(item)
            continue
        item = copy.deepcopy(item)
        styles = dict(item["styles"])
        labels = dict(item.get("style_labels", {}))
        for sid, s in spec.items():
            data = dict(styles.get(sid) or {})
            old_cols = {c["id"]: c for c in data.get("colors", [])}
            old_sizes = list(data.get("sizes") or item.get("sizes") or [])
            cols, cbc = [], {}
            word = STAFF_STYLE_WORD.get(sid) or (storecat.STYLE_LABELS.get(item.get("hat") or "", ("cap",))[0].lower())
            for c in s["colors"]:
                pf = dict(c["pf"])
                pf["variants"] = {_norm_size(z): v for z, v in pf["variants"].items()}
                if c["existing"]:
                    col = dict(old_cols[c["id"]])
                    if c.get("unmatched"):
                        sizes = old_sizes
                        cbc[c["id"]] = {z: staffcost.unit(s["costKey"], z, c["id"])["cents"] for z in (sizes or [""])}
                    else:
                        sizes = [_norm_size(z) for z in c["sizes"]]
                        cbc[c["id"]] = {_norm_size(z): v for z, v in c["cost"].items()}
                else:
                    sizes = [_norm_size(z) for z in c["sizes"]]
                    alt = f'{c["label"]} {pf["blank"]} {word}, {item["name"]}'
                    col = {"id": c["id"], "image": "", "simple_img": c["image"],
                           "label": (c["label"], c["label"]), "alt": alt, "alt_es": alt}
                    cbc[c["id"]] = {_norm_size(z): v for z, v in c["cost"].items()}
                col["sizes"] = [z for z in sizes if z]
                col["pf"] = pf
                cols.append(col)
            union = [z for z in STAFF_SIZE_ORDER if any(z in col["sizes"] for col in cols)]
            data["colors"] = cols
            data["sizes"] = union
            data["cost_by_color"] = cbc
            if sid in lab_en or data.get("size_labels_en"):
                data["size_labels_en"] = _extend_labels(data.get("size_labels_en") or lab_en.get(sid), union)
                data["size_labels_es"] = _extend_labels(data.get("size_labels_es") or lab_es.get(sid), union)
            styles[sid] = data
            if s.get("newStyle") and sid == "womens-polo":
                item["desc"] = item["desc"].rstrip() + " Also comes as a Gildan women's piqué polo."
                item["desc_es"] = item["desc_es"].rstrip() + " También en polo piqué de mujer Gildan."
            if sid == WLS_STYLE:
                labels[sid] = ("Women's long sleeve", "Manga larga de mujer")
        order = {sid: i for i, sid in enumerate(STAFF_STYLE_ORDER)}
        keys = list(styles)
        if all(k in order for k in keys):
            keys.sort(key=lambda k: order[k])
        item["styles"] = {k: styles[k] for k in keys}
        item["style_labels"] = labels
        out.append(item)
    return out


def _staff_unit(item, sid, size, color):
    """CMA cost of one variant: per-color Printful table when present, else staff_merch_costs."""
    if item.get("picker") == "apparel":
        cbc = item["styles"][sid].get("cost_by_color")
        if cbc is not None:
            table = cbc.get(color)
            if table is None or (size or "") not in table:
                raise KeyError(f"no CMA cost for {item['id']} {sid} {color!r} {size!r}")
            return {"cents": table[size or ""], "kind": "printful_base"}
        return staffcost.unit(staffcost.cost_key(item, sid), size, color)
    return staffcost.unit(item.get("kind"), "", "")


def _align_staff_items_to_public_store(staff_items, public_items):
    """Shared staff products use the public store's current colors and buyable sizes.
    Staff-only STAFF polo cards follow the matching public polo. Printful IDs and
    CMA costs stay on the staff items."""
    import copy
    public = {item["id"]: item for item in public_items}
    staff_to_public = {
        "cma-staff-polo": "cma-polo",
        "cma-staff-womens-polo": "cma-womens-polo",
    }
    out = []
    for item in staff_items:
        pub = public.get(staff_to_public.get(item["id"], item["id"]))
        if not pub or item.get("picker") != "apparel" or pub.get("picker") != "apparel":
            out.append(item)
            continue
        item = copy.deepcopy(item)
        styles = {}
        for sid, data in item["styles"].items():
            pub_style = (pub.get("styles") or {}).get(sid)
            if not pub_style:
                continue
            pub_colors = {col["id"]: col for col in pub_style.get("colors", [])}
            colors = []
            for col in data.get("colors", []):
                pub_col = pub_colors.get(col["id"])
                if not pub_col:
                    continue
                col = dict(col)
                buy = pub_col.get("buySizes")
                if buy is not None:
                    col["sizes"] = list(buy)
                colors.append(col)
            if not colors:
                continue
            data = dict(data)
            data["colors"] = colors
            if pub_style.get("sizes"):
                data["sizes"] = list(pub_style["sizes"])
            if data.get("cost_by_color"):
                kept = {}
                for col in colors:
                    table = data["cost_by_color"].get(col["id"])
                    if table is None:
                        continue
                    allowed = set(col.get("sizes") or data.get("sizes") or [])
                    kept[col["id"]] = {
                        size: cents for size, cents in table.items()
                        if not allowed or size in allowed or size == ""
                    }
                data["cost_by_color"] = kept
            styles[sid] = data
        if not styles:
            continue
        item["styles"] = styles
        if item.get("default_style") not in styles:
            item.pop("default_style", None)
        default_style = item.get("default_style") or next(iter(styles))
        color_ids = {col["id"] for col in styles[default_style]["colors"]}
        if item.get("default_color") not in color_ids:
            item["default_color"] = styles[default_style]["colors"][0]["id"]
        out.append(item)
    return out


def staff_merch_items():
    items = []
    items.extend(storecat.featured_collection()["products"])
    for coll in storecat.past_collections():
        items.extend(coll["products"])
    public_items = _public_all_combos(items)
    staff_items = _add_all_combos(_add_womens_long_sleeve(_staff_polo_cards(items)))
    return _align_staff_items_to_public_store(staff_items, public_items)


def staff_merch_plain(p):
    """Catalog HTML. Sealed before it is written; never emitted in the clear."""
    items = staff_merch_items()
    _check_staff_costs(items)
    cards = store_cards_html(items, p, False, "", "", eager_count=2, staff=True)
    names = "".join(
        f'<option value="{html.escape(n, quote=True)}">{html.escape(n)}</option>'
        for n in STAFF_NAMES
    )
    allowance = staffcost.money(staffcost.ALLOWANCE_CENTS)
    return f"""
  <section class="page-hero store-hero staff-hero">
    <div class="wrap">
      <p class="eyebrow">Staff only · Not listed</p>
      <h1>Your $200 in CMA merch.</h1>
      <p class="lede">Each person can request up to $200 a year in Copper Mountain Air gear, at what CMA pays Printful. Pick any design, size, and color in the store, then send the list to Seth for approval.</p>
      <p class="staff-allowance">Prices are Printful’s base cost, not the store price. A request has to total $200 or less before it can be sent.</p>
    </div>
  </section>
  <div id="staff-merch" data-allowance="{staffcost.ALLOWANCE_CENTS}" data-endpoint="{CONTACT_ENDPOINT}" data-to="{STAFF_MERCH_TO}">
    <div class="staff-confirm wrap" id="staff-confirm" hidden>
      <h2>Request sent.</h2>
      <p>Thanks, <span data-confirm-name></span>. Seth has your list.</p>
    </div>
    <div class="staff-summary" id="staff-summary">
      <div class="wrap staff-summary-inner">
        <div class="staff-summary-totals">
          <span class="sum" data-staff-total>$0.00</span>
          <span class="of">of {allowance} · <span data-staff-count>0 items</span> · <span data-staff-remain>{allowance} left</span></span>
        </div>
        <button type="button" class="btn btn-primary" data-staff-review>Review request</button>
        <p class="staff-warn" data-staff-warn hidden></p>
      </div>
    </div>
    <section class="store-grid-section staff-grid-section" aria-labelledby="staff-lineup">
      <div class="wrap">
        <h2 id="staff-lineup" class="visually-hidden">All store merch at CMA cost</h2>
        <div class="store-grid">
{cards}
        </div>
      </div>
    </section>
    <dialog class="staff-dialog" id="staff-review" aria-labelledby="staff-review-title">
      <form class="form staff-dialog-body" id="staff-merch-form" method="POST" action="{CONTACT_ENDPOINT}">
        <div class="staff-dialog-scroll">
          <div class="staff-dialog-head">
            <h2 id="staff-review-title">Your request</h2>
            <button type="button" class="staff-close" data-staff-close aria-label="Close">×</button>
          </div>
          <ul class="staff-lines" id="staff-lines"></ul>
          <div class="staff-total-row"><span>Total at CMA cost</span><strong data-staff-total>$0.00</strong></div>
          <p class="of" data-staff-remain>{allowance} left</p>
          <p class="staff-warn" data-staff-warn hidden></p>
          <div class="field">
            <label for="staff-name">Your name</label>
            <select id="staff-name" name="name" required>
              <option value="" selected disabled>Choose your name</option>
              {names}
            </select>
          </div>
          <div class="field">
            <label for="staff-email">Email <span class="hint">Optional, so Seth can reply</span></label>
            <input id="staff-email" name="email" type="email" autocomplete="email" inputmode="email">
          </div>
          <div class="field">
            <label for="staff-notes">Notes <span class="hint">Optional</span></label>
            <textarea id="staff-notes" name="notes" placeholder="Size help, a deadline, or anything Seth should know"></textarea>
          </div>
          <input type="text" name="_honey" id="staff-honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">
        </div>
        <div class="staff-dialog-foot">
          <button class="btn btn-primary" type="submit" id="staff-submit">Send request to Seth</button>
          <p class="note" id="staff-form-status" role="status" aria-live="polite"></p>
          <p class="note">This sends your list for Seth to approve. It does not place a Printful order.</p>
        </div>
      </form>
    </dialog>
  </div>
"""


def staff_vault_for(html):
    """Seal with STAFF_MERCH_CODE when it is set; otherwise use the committed vault."""
    code = os.environ.get("STAFF_MERCH_CODE", "").strip()
    if code:
        vault = staffseal.seal(html, code)
        staffseal.write_vault(ROOT, vault)
        return vault
    return staffseal.load_vault(ROOT)


def staff_merch(p):
    """Unlisted page. The public file is a name and 4-digit code prompt plus ciphertext."""
    vault = staff_vault_for(staff_merch_plain(p))
    blob = json.dumps(vault, separators=(",", ":")).replace("<", "\\u003c")
    return f"""
  <section class="page-hero staff-hero staff-gate-hero">
    <div class="wrap">
      <p class="eyebrow">Staff access</p>
      <h1>Enter your first name and 4-digit code.</h1>
    </div>
  </section>
  <section class="staff-gate-section" id="staff-gate-section">
    <div class="wrap">
      <form class="form staff-gate" id="staff-gate" autocomplete="off">
        <div class="field">
          <label for="staff-name-gate">First name</label>
          <input id="staff-name-gate" name="staff-name-gate" type="text" autocomplete="given-name" autocapitalize="words" autocorrect="off" spellcheck="false" required>
        </div>
        <div class="field">
          <label for="staff-code">4-digit code</label>
          <input id="staff-code" name="staff-code" type="password" inputmode="numeric" pattern="[0-9]{{4}}" maxlength="4" autocomplete="off" required>
        </div>
        <button class="btn btn-primary" type="submit" id="staff-gate-submit">Continue</button>
        <p class="note" id="staff-gate-status" role="status" aria-live="polite"></p>
      </form>
    </div>
  </section>
  <div id="staff-app" hidden></div>
  <script type="application/json" id="staff-vault">{blob}</script>
"""

def main():
    global POSTS
    import pages_es
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"), ignore=shutil.ignore_patterns("README.md", "manifest.json"))
    # Publish content-hashed filenames for every Store mockup (jpg/webp/avif).
    store_out = os.path.join(OUT, "assets", "img", "store")
    if os.path.isdir(store_out):
        for fn in os.listdir(store_out):
            if not fn.endswith((".jpg", ".jpeg", ".webp", ".avif", ".png")):
                continue
            if re.search(r"\.[0-9a-f]{10}\.(jpg|jpeg|webp|avif|png)$", fn, re.I):
                continue
            src = os.path.join(store_out, fn)
            ver = hashlib.sha256(open(src, "rb").read()).hexdigest()[:10]
            base, ext = fn.rsplit(".", 1)
            dest = os.path.join(store_out, f"{base}.{ver}.{ext}")
            if not os.path.exists(dest):
                shutil.copy2(src, dest)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    POSTS = load_posts()
    page("index.html", "Copper Mountain Air | Fuel, FBO, Flight Training & Cargo at Nogales International Airport (KOLS)",
         "Jet A and 100LL fuel, FBO services, FAA Part 61 flight training, and air and ground cargo at Nogales International Airport (KOLS) in Nogales, Santa Cruz County, Arizona.", home)
    page("services.html", "Services | Cargo, Fuel, FBO & Flight Training in Nogales, AZ | Copper Mountain Air",
         "Air and ground cargo, Jet A and 100LL fuel, FBO services, and FAA Part 61 flight training at Nogales International Airport (KOLS), serving Santa Cruz County, Arizona.", services)
    page("fuel-fbo.html", "Jet A & 100LL Fuel and FBO at KOLS | Copper Mountain Air",
         "Jet A and 100LL Avgas, ramp and tie-down parking, hangars and ground handling at Nogales International Airport (KOLS), Nogales, AZ.", fuel_fbo)
    page("flight-training.html", "Flight Training in Nogales, AZ | Copper Mountain Air",
         "FAA Part 61 single-engine flight training at Nogales International Airport (KOLS), with an FAA sectional training map and FlightCircle scheduling. Multi-engine arriving shortly; Part 141 in process.", flight_training)
    page("weather.html", "KOLS Weather at Nogales International Airport | Copper Mountain Air",
         "Live KOLS ASOS weather, radar, runway wind components, density altitude and VFR climatology at Nogales International Airport (KOLS) in Nogales, Arizona.", weather)
    page("notams.html", "KOLS NOTAMs at Nogales International Airport | Copper Mountain Air",
         "Live KOLS Notices to Airmen (NOTAMs) at Nogales International Airport (KOLS) in Nogales, Arizona.", notams)
    page("cargo.html", "Cargo & Expedited Freight from Nogales, AZ (KOLS) | Copper Mountain Air",
         "Expedited ground and air-to-ground cargo from Nogales International Airport (KOLS): a 26-ft dock-height Hino 268 box truck with liftgate, a Ford E-150 cargo van, and ramp-to-truck transfers.", cargo)
    page("charter.html", "Charter from Nogales, AZ (Coming Soon) | Copper Mountain Air",
         "On-demand charter from Nogales International Airport (KOLS) is coming soon. Join the interest list.", coming_soon_charter)
    page("about.html", "About Copper Mountain Air | Nogales International Airport (KOLS)",
         "Copper Mountain Air, LLC provides fuel, FBO services, FAA Part 61 flight training and cargo at Nogales International Airport in Santa Cruz County, Arizona.", about)
    page("trip-request.html", "Request a Trip or Quote | Copper Mountain Air, Nogales (KOLS)",
         "Request a cargo freight quote or a charter quote from Copper Mountain Air at Nogales International Airport (KOLS). Charter service is not yet offered.", trip_request)
    page("contact.html", "Contact Copper Mountain Air | Nogales, AZ (KOLS)",
         "Contact Copper Mountain Air at Nogales International Airport (KOLS) for fuel, ramp space, hangars, flight training and freight quotes.", contact)
    page("privacy.html", "Privacy | Copper Mountain Air",
         "How Copper Mountain Air uses cookies and Google Analytics on coppermountainair.com, and how to contact us about this notice.", privacy)
    page("store.html", "Store | Copper Mountain Air — Wear KOLS. Rep Nogales.",
         "Official Copper Mountain Air merch and pilot supplies at Nogales International Airport (KOLS). Tees, hoodies, caps, stickers and FBO-counter charts, plotters and logbooks.",
         store)
    page(f"{STAFF_MERCH_SLUG}/index.html", "Staff access | Copper Mountain Air",
         "Staff access code.",
         staff_merch)
    page("gallery.html", "Photo Gallery | Copper Mountain Air at Nogales International Airport (KOLS)",
         "Photos from Nogales International Airport (KOLS) and Copper Mountain Air's first Wings & Wheels on November 8, 2026.",
         gallery_page, gallery_schema(), "website")
    posts = POSTS
    page("blog/index.html", "Blog | Copper Mountain Air, Nogales International Airport (KOLS)",
         "Airport news, pilot info and freight tips from Copper Mountain Air at Nogales International Airport (KOLS), Arizona.", blog_index(posts))
    for x in posts:
        og_img, og_w, og_h = None, 1200, 630
        slot = x.get("image")
        if slot in MANIFEST:
            m = MANIFEST[slot]
            og_w = min(m["widths"], key=lambda n: abs(n-1200))
            og_h = round(m["h"] * og_w / m["w"])
            og_img = f"photos/{slot}-{og_w}.jpg"
        elif slot in IMG and isinstance(IMG[slot], dict) and IMG[slot].get("chart_dir"):
            v = IMG[slot]
            og_w = min(v["widths"], key=lambda n: abs(n-1200))
            og_h = round(v["h"] * og_w / v["w"])
            og_img = f"charts/{v['prefix']}-{og_w}.jpg"
        image_url = SITE_URL + "assets/img/" + (og_img or "og-image.jpg")
        post_url = SITE_URL + "blog/" + x["slug"] + ".html"
        ld = {"@context":"https://schema.org","@type":"BlogPosting","headline":x["title"],"description":x["description"],
              "author":{"@type":"Organization","name":"Copper Mountain Air, LLC"},"publisher":{"@id":SITE_URL+"#business"},
              "datePublished":"" if x["draft"] else x["date"],
              "dateModified":"" if x["draft"] else x["date"],
              "image": image_url,
              "url": post_url,
              "mainEntityOfPage": {"@type":"WebPage","@id": post_url}}
        page(f"blog/{x['slug']}.html", f"{'DRAFT: ' if x['draft'] else ''}{x['title']} | Copper Mountain Air", x["description"], blog_post(x), ld, "article", og_img, og_w, og_h)
    for x in UNLISTED:
        page(f"preview/{x['unlisted_token']}/{x.get('unlisted_file') or x['slug']}.html",
             f"PREVIEW: {x['title']} | Copper Mountain Air", x["description"], blog_post(x), None, "article")
    # Spanish pages
    es_posts = load_translated_posts(posts)
    page("index.html", "Copper Mountain Air | Combustible, FBO, instrucción de vuelo y carga en el Aeropuerto Internacional de Nogales (KOLS)",
         "Combustible Jet A y 100LL, servicios de FBO, instrucción de vuelo FAA Part 61, y carga aérea y terrestre en el Aeropuerto Internacional de Nogales (KOLS) en Nogales, condado de Santa Cruz, Arizona.", pages_es.home, lang="es")
    page("services.html", "Servicios | Carga, combustible, FBO e instrucción de vuelo en Nogales, AZ | Copper Mountain Air",
         "Carga aérea y terrestre, combustible Jet A y 100LL, servicios de FBO e instrucción de vuelo FAA Part 61 en el Aeropuerto Internacional de Nogales (KOLS), al servicio del condado de Santa Cruz, Arizona.", pages_es.services, lang="es")
    page("fuel-fbo.html", "Combustible Jet A y 100LL y FBO en KOLS | Copper Mountain Air",
         "Jet A y 100LL Avgas, rampa y amarre, hangares y atención en tierra en el Aeropuerto Internacional de Nogales (KOLS), Nogales, AZ.", pages_es.fuel_fbo, lang="es")
    page("flight-training.html", "Instrucción de vuelo en Nogales, AZ | Copper Mountain Air",
         "Instrucción de vuelo monomotor FAA Part 61 en el Aeropuerto Internacional de Nogales (KOLS), con un mapa de instrucción en la seccional de la FAA y programación en FlightCircle. Multimotor en breve; Part 141 en proceso.", pages_es.flight_training, lang="es")
    page("weather.html", "Clima en KOLS en el Aeropuerto Internacional de Nogales | Copper Mountain Air",
         "Clima en vivo del ASOS de KOLS, radar, componentes de viento en pista, altitud de densidad y climatología VFR en el Aeropuerto Internacional de Nogales (KOLS) en Nogales, Arizona.", pages_es.weather, lang="es")
    page("notams.html", "NOTAM de KOLS en el Aeropuerto Internacional de Nogales | Copper Mountain Air",
         "NOTAM en vivo del Aeropuerto Internacional de Nogales (KOLS) en Nogales, Arizona.", pages_es.notams, lang="es")
    page("cargo.html", "Carga y flete expedito desde Nogales, AZ (KOLS) | Copper Mountain Air",
         "Carga expedita terrestre y de aire a tierra desde el Aeropuerto Internacional de Nogales (KOLS): un camión de caja Hino 268 de 26 ft a altura de andén con elevador, una van Ford E-150 y transferencias de rampa a camión.", pages_es.cargo, lang="es")
    page("charter.html", "Chárter desde Nogales, AZ (próximamente) | Copper Mountain Air",
         "El chárter bajo demanda desde el Aeropuerto Internacional de Nogales (KOLS) estará disponible pronto. Únase a la lista de interés.", pages_es.coming_soon_charter, lang="es")
    page("about.html", "Nosotros | Copper Mountain Air | Aeropuerto Internacional de Nogales (KOLS)",
         "Copper Mountain Air, LLC ofrece combustible, servicios de FBO, instrucción de vuelo FAA Part 61 y carga en el Aeropuerto Internacional de Nogales, en el condado de Santa Cruz, Arizona.", pages_es.about, lang="es")
    page("trip-request.html", "Solicite un viaje o cotización | Copper Mountain Air, Nogales (KOLS)",
         "Solicite una cotización de flete o de chárter a Copper Mountain Air en el Aeropuerto Internacional de Nogales (KOLS). El servicio de chárter aún no se ofrece.", pages_es.trip_request, lang="es")
    page("contact.html", "Contacto | Copper Mountain Air | Nogales, AZ (KOLS)",
         "Contacte a Copper Mountain Air en el Aeropuerto Internacional de Nogales (KOLS) para combustible, rampa, hangares, instrucción de vuelo y cotizaciones de flete.", pages_es.contact, lang="es")
    page("privacy.html", "Privacidad | Copper Mountain Air",
         "Cómo Copper Mountain Air usa cookies y Google Analytics en coppermountainair.com, y cómo contactarnos sobre este aviso.", pages_es.privacy, lang="es")
    page("store.html", "Tienda | Copper Mountain Air — Lleva KOLS. Representa Nogales.",
         "Mercancía oficial de Copper Mountain Air y artículos para pilotos en el Aeropuerto Internacional de Nogales (KOLS). Camisetas, sudaderas, una gorra, calcomanías, y cartas, plotters y bitácoras en el mostrador del FBO.",
         store, lang="es")
    page("gallery.html", "Galería fotográfica | Copper Mountain Air en el Aeropuerto Internacional de Nogales (KOLS)",
         "Fotografías del Aeropuerto Internacional de Nogales (KOLS) y del primer Wings & Wheels de Copper Mountain Air, el 8 de noviembre de 2026.",
         gallery_page, gallery_schema(), "website", lang="es")
    page("blog/index.html", "Blog | Copper Mountain Air, Aeropuerto Internacional de Nogales (KOLS)",
         "Noticias del aeropuerto, información para pilotos y consejos de flete de Copper Mountain Air en el Aeropuerto Internacional de Nogales (KOLS), Arizona.", blog_index(es_posts), lang="es")
    for x in es_posts:
        og_img, og_w, og_h = None, 1200, 630
        slot = x.get("image")
        if slot in MANIFEST:
            m = MANIFEST[slot]
            og_w = min(m["widths"], key=lambda n: abs(n-1200))
            og_h = round(m["h"] * og_w / m["w"])
            og_img = f"photos/{slot}-{og_w}.jpg"
        elif slot in IMG and isinstance(IMG[slot], dict) and IMG[slot].get("chart_dir"):
            v = IMG[slot]
            og_w = min(v["widths"], key=lambda n: abs(n-1200))
            og_h = round(v["h"] * og_w / v["w"])
            og_img = f"charts/{v['prefix']}-{og_w}.jpg"
        image_url = SITE_URL + "assets/img/" + (og_img or "og-image.jpg")
        post_url = SITE_URL + "es/blog/" + x["slug"] + ".html"
        ld = {"@context":"https://schema.org","@type":"BlogPosting","headline":x["title"],"description":x["description"],
              "inLanguage":"es-MX",
              "author":{"@type":"Organization","name":"Copper Mountain Air, LLC"},"publisher":{"@id":SITE_URL+"#business"},
              "datePublished":"" if x["draft"] else x["date"],
              "dateModified":"" if x["draft"] else x["date"],
              "image": image_url,
              "url": post_url,
              "mainEntityOfPage": {"@type":"WebPage","@id": post_url}}
        prefix = "BORRADOR: " if x["draft"] else ""
        page(f"blog/{x['slug']}.html", f"{prefix}{x['title']} | Copper Mountain Air", x["description"], blog_post(x), ld, "article", og_img, og_w, og_h, lang="es")
    # 404 (GitHub Pages always serves the root 404.html; keep it bilingual)
    def not_found(p):
        return (
            page_hero("404", "Off the chart. / Fuera de carta.", "That page isn't here. / Esa página no está aquí.")
            + f'<section><div class="wrap" style="display:flex;gap:.8rem;flex-wrap:wrap">'
              f'<a class="btn btn-dark" href="{SITE_URL}">Back to home</a>'
              f'<a class="btn btn-ghost" href="{SITE_URL}es/">Volver al inicio</a>'
              f'</div></section>'
        )
    page("404.html", "Page not found | Copper Mountain Air", "Page not found. / Página no encontrada.", not_found)
    f404 = os.path.join(OUT, "404.html"); t = open(f404).read()
    open(f404, "w").write(t.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<base href="{SITE_URL}">', 1))
    # sitemap + robots, with hreflang alternates
    urls = [u for u in PAGES if u != "404.html" and not u.startswith("preview/") and not is_staff_merch(u)]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for u in urls:
        loc = canonical_url(u)
        sm.append(f"  <url>")
        sm.append(f"    <loc>{loc}</loc>")
        ep = en_path(u)
        en_url = SITE_URL if ep == "index.html" else SITE_URL + ep
        es_url = SITE_URL + "es/" if ep == "index.html" else SITE_URL + "es/" + ep
        sm.append(f'    <xhtml:link rel="alternate" hreflang="en" href="{en_url}"/>')
        sm.append(f'    <xhtml:link rel="alternate" hreflang="es" href="{es_url}"/>')
        sm.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{en_url}"/>')
        sm.append(f"  </url>")
    sm.append("</urlset>")
    open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    robots = ("# PREVIEW: block all crawlers until launch. Remove the Disallow line at launch.\nUser-agent: *\nDisallow: /\n" if PREVIEW
              else "User-agent: *\nAllow: /\nDisallow: /preview/\n"
                   f"Disallow: /{STAFF_MERCH_SLUG}/\n") + f"\nSitemap: {SITE_URL}sitemap.xml\n"
    open(os.path.join(OUT, "robots.txt"), "w").write(robots)
    # Custom domain for GitHub Pages (workflow deploy uses the artifact, not the repo root).
    if not PREVIEW:
        open(os.path.join(OUT, "CNAME"), "w").write("coppermountainair.com\n")
    print("built", len(PAGES), "pages")

if __name__ == "__main__":
    main()
