"""Copper Mountain Air merch catalog.

All collection and product data lives here so a new yearly lineup can be
added in one place. featured_collection() picks the latest collection whose
drop date has arrived and that has products. Older collections automatically
move to Past Collections and stay listed and purchasable.

Apparel designs are one card with Style / Size / Color selectors. Add a
style by appending to the design's ``styles`` dict and dropping a matching
mockup in assets/img/store/. Hard goods (cap, sticker, koozie) stay simple
single-image cards.

To ship the 2027 Collection on January 1:
  1. Add a 2027 entry to STORE_COLLECTIONS (drop=date(2027, 1, 1)) with its products.
  2. Set next_year / next_drop on that entry (2028, January 1).
  3. Deploy. On or after 1 Jan 2027, 2027 becomes the featured section and
     2026 appears under Past Collections. No other code change is required.
"""
from __future__ import annotations

from datetime import date

STORE_IMG_WIDTHS = [640, 1024]

# Retail prices set by Seth on Nov 25, 2026. Do not copy Freedom Aviation pricing.
# Jacket is the Printful SOL'S 32000 embroidered unisex windbreaker (base ~$20.76).
STORE_PRICES = {
    "tee": 28,
    "long-sleeve": 34,
    "hoodie": 55,
    "quarter-zip": 58,
    "jacket": 52,
    "cap": 28,
    "snapback": 32,
    "dad-hat": 30,
    "structured": 32,
    "polo": 38,
    "womens-polo": 38,
    "trucker": 30,
    "camp-cap": 36,
    "rope-cap": 34,
    "corduroy": 36,
    "washed-cap": 34,
    "suede-bill": 38,
    "sticker": 4,
    "ornament-porcelain": 20,
    "ornament-glass": 22,
    "koozie": 10,
    "luggage-tag": 14,
    # Women's + youth (Printful base, size M: Bella+Canvas 6110 $17.83, AS Colour 4161 $35.19,
    # Gildan 64000B $13.63, Comfort Colors 1467Y $25.45)
    "womens-tee": 30,
    "womens-long-sleeve": 34,
    "womens-hoodie": 58,
    "youth-tee": 22,
    "youth-hoodie": 40,
}

STORE_PRICE_LABELS = {k: f"${v}" for k, v in STORE_PRICES.items()}

APPAREL_SIZES = ["S", "M", "L", "XL", "2XL"]

STYLE_LABELS = {
    "tee": ("Tee", "Camiseta"),
    "ornament-porcelain": ("Porcelain · 2.75 in", "Porcelana · 2.75 pulg"),
    "ornament-glass": ("Crystal Glass · 3.5 in round", "Cristal · 3.5 pulg redondo"),
    "long-sleeve": ("Long sleeve", "Manga larga"),
    "hoodie": ("Hoodie", "Sudadera"),
    "quarter-zip": ("Quarter-zip", "Quarter-zip"),
    "jacket": ("Jacket", "Chaqueta"),
    "soft-shell": ("Jacket", "Chaqueta"),
    "polo": ("Polo", "Polo"),
    "womens-polo": ("Women's polo", "Polo de mujer"),
    "snapback": ("Snapback", "Snapback"),
    "dad-hat": ("Dad hat", "Gorra dad"),
    "structured": ("Structured cap", "Gorra estructurada"),
    "trucker": ("Trucker", "Trucker"),
    "camp-cap": ("Camp cap", "Gorra camp"),
    "rope-cap": ("Rope cap", "Gorra de cuerda"),
    "corduroy": ("Corduroy", "Pana"),
    "washed-cap": ("Washed cap", "Gorra lavada"),
    "suede-bill": ("Suede-bill cap", "Gorra de visera de ante"),
    "womens-tee": ("Women's tee", "Camiseta de mujer"),
    "womens-hoodie": ("Women's hoodie", "Sudadera de mujer"),
    "youth-tee": ("Youth tee", "Camiseta juvenil"),
    "youth-hoodie": ("Youth hoodie", "Sudadera juvenil"),
}

COLOR_LABELS = {
    "natural": ("Natural", "Natural"),
    "full-color": ("Full color", "Todo color"),
    "navy": ("Navy", "Navy"),
    "sand": ("Sand", "Arena"),
    "black": ("Black", "Negro"),
    "bone": ("Bone", "Hueso"),
    "vintage-black": ("Vintage black", "Negro vintage"),
    "asphalt": ("Asphalt", "Asfalto"),
    "ivory": ("Ivory", "Marfil"),
    "olive": ("Desert olive", "Olivo desértico"),
    "heather": ("Heather grey", "Gris jaspeado"),
    "navy-white": ("Navy / white", "Navy / blanca"),
    "white": ("White", "Blanco"),
    "khaki": ("Khaki", "Khaki"),
    "steel": ("Steel grey", "Gris acero"),
    "brown": ("Brown", "Marrón"),
    "evergreen": ("Evergreen", "Verde bosque"),
    "oak": ("Oak", "Roble"),
    "light-blue": ("Light blue", "Azul claro"),
    "black-white": ("Black / white", "Negro / blanca"),
    "brown-khaki": ("Brown / khaki", "Marrón / khaki"),
    "olive-green": ("Olive", "Olivo"),
    "charcoal": ("Charcoal", "Carbón"),
    "spruce": ("Spruce", "Verde abeto"),
    "red": ("Red", "Rojo"),
    "stone": ("Stone", "Piedra"),
    "sport-grey": ("Sport grey", "Gris deportivo"),
    "athletic-heather": ("Athletic heather", "Gris jaspeado"),
    # Colors added to the Printful Quick Store on Nov 27, 2026
    "maroon": ("Maroon", "Granate"),
    "forest-green": ("Forest green", "Verde bosque"),
    "forest": ("Forest", "Verde bosque"),
    "dark-heather": ("Dark heather", "Gris jaspeado oscuro"),
    "dark-heather-gray": ("Dark heather grey", "Gris jaspeado oscuro"),
    "royal": ("Royal blue", "Azul rey"),
    "military-green": ("Military green", "Verde militar"),
    "dark-chocolate": ("Dark chocolate", "Chocolate oscuro"),
    "purple": ("Purple", "Morado"),
    "dark-grey": ("Dark grey", "Gris oscuro"),
    "collegiate-navy": ("Collegiate navy", "Navy universitario"),
    "graphite": ("Graphite", "Grafito"),
    "vintage-navy": ("Vintage navy", "Navy vintage"),
    "vintage-brown": ("Vintage brown", "Marrón vintage"),
    "cranberry": ("Cranberry", "Arándano"),
    "green-camo": ("Green camo", "Camuflaje verde"),
    # Bella+Canvas 6400 / 3001Y colors on the Fuel. Freight. Flight. women's and youth tees
    "dark-grey-heather": ("Dark grey heather", "Gris jaspeado oscuro"),
    "heather-navy": ("Heather navy", "Navy jaspeado"),
    "heather-deep-teal": ("Heather deep teal", "Verde azulado jaspeado"),
    "heather-true-royal": ("Heather true royal", "Azul rey jaspeado"),
    "heather-red": ("Heather red", "Rojo jaspeado"),
    "mauve": ("Mauve", "Malva"),
    "heather-mauve": ("Heather mauve", "Malva jaspeado"),
    "leaf": ("Leaf", "Hoja"),
    "heather-blue-lagoon": ("Heather blue lagoon", "Laguna azul jaspeado"),
    "sage": ("Sage", "Salvia"),
    "heather-stone": ("Heather stone", "Piedra jaspeado"),
    "light-violet": ("Light violet", "Violeta claro"),
    "pink": ("Pink", "Rosa"),
    "vintage-white": ("Vintage white", "Blanco vintage"),
    "berry": ("Berry", "Baya"),
    "heather-forest": ("Heather forest", "Verde bosque jaspeado"),
    "kelly": ("Kelly", "Verde kelly"),
    "heather-columbia-blue": ("Heather Columbia blue", "Azul Columbia jaspeado"),
    "mustard": ("Mustard", "Mostaza"),
    "heather-dust": ("Heather dust", "Polvo jaspeado"),
}


def c(cid, image, alt, alt_es):
    return {"id": cid, "image": image, "alt": alt, "alt_es": alt_es}


def _columbia_soft_shell_color(cid, en, es, sizes, variants):
    """One Columbia Ascender color. Collegiate navy omits supplier-unavailable sizes."""
    col = c(
        cid,
        f"cma-crest-columbia-soft-shell-{cid}",
        f"{en} Columbia soft shell jacket with an embroidered Copper Mountain Air crest on the right chest",
        f"Chaqueta soft shell Columbia {es} con un emblema bordado de Copper Mountain Air en el pecho derecho",
    )
    col["sizes"] = list(sizes)
    col["pf"] = {
        "product": 790,
        "blank": "Columbia Ascender",
        "file": 1123461428,
        "placement": "embroidery_chest_right",
        "technique": "embroidery",
        "thread": ["#FFFFFF", "#FFCC00"],
        "variants": dict(variants),
    }
    return col


def styles(**kwargs):
    return {sid: {"colors": colors} for sid, colors in kwargs.items()}


PRODUCTS_2026 = [
    {"id": "ridgeline", "picker": "apparel", "default_style": "tee", "default_color": "white",
     "sizes": APPAREL_SIZES,
     "name": "Ridgeline Wordmark", "name_es": "Ridgeline Wordmark",
     "desc": "A wide horizontal mountain and saguaro line, with the CMA mark as the peak and Copper Mountain Air set cleanly beneath.",
     "desc_es": "Una línea horizontal de montañas y saguaros, con la marca de CMA en la cumbre y Copper Mountain Air debajo.",
     "styles": styles(
         tee=[c("natural", "v2-ridgeline-natural-tee",
                "Natural tee printed with a wide mountain ridgeline and the Copper Mountain Air wordmark",
                "Camiseta natural con una línea de montañas y el logotipo de Copper Mountain Air")],
         **{"long-sleeve": []},
         hoodie=[c("sand", "ridgeline-sand-hoodie",
                "Sand hoodie printed with a wide mountain ridgeline and the Copper Mountain Air wordmark",
                "Sudadera color arena con una línea de montañas y el logotipo de Copper Mountain Air")],
     )},
    {"id": "left-chest", "picker": "apparel", "default_style": "tee", "default_color": "navy",
     "sizes": APPAREL_SIZES, "note": "Left chest", "note_es": "Pecho izquierdo",
     "name": "Left-Chest Crest", "name_es": "Emblema al pecho",
     "desc": "A small CMA mark and stacked wordmark on the left chest — the quiet everyday shirt. On the quarter-zip and jacket the crest is embroidered; the polos have their own cards. Pairs with the runway back print.",
     "desc_es": "Una marca pequeña de CMA y el nombre apilado en el pecho izquierdo: la camiseta discreta para todos los días. En el quarter-zip y la chaqueta el emblema va bordado; los polos tienen sus propias tarjetas. Combina con el estampado de pista en la espalda.",
     "styles": styles(
         tee=[c("navy", "v2-left-chest-navy-tee",
                "Navy tee with a small left-chest Copper Mountain Air crest and KOLS wordmark",
                "Camiseta navy con un pequeño emblema de Copper Mountain Air y KOLS en el pecho izquierdo")],
         **{"long-sleeve": [c("navy", "left-chest-navy-ls",
                "Navy long-sleeve shirt with a small left-chest Copper Mountain Air crest and KOLS wordmark",
                "Camiseta de manga larga navy con un pequeño emblema de Copper Mountain Air y KOLS en el pecho izquierdo")]},
         hoodie=[c("black", "left-chest-black-hoodie",
                "Black hoodie with a small left-chest Copper Mountain Air crest and KOLS wordmark",
                "Sudadera negra con un pequeño emblema de Copper Mountain Air y KOLS en el pecho izquierdo")],
         **{"quarter-zip": [c("navy", "left-chest-navy-qz",
                "Navy quarter-zip with an embroidered Copper Mountain Air crest on the left chest",
                "Quarter-zip navy con un emblema bordado de Copper Mountain Air en el pecho izquierdo")]},
         jacket=[c("navy", "left-chest-navy-jacket",
                "Navy SOL'S windbreaker with an embroidered Copper Mountain Air crest on the left chest",
                "Cortavientos navy SOL'S con un emblema bordado de Copper Mountain Air en el pecho izquierdo")],
         polo=[
            c("navy", "left-chest-k500-polo-navy",
              "Navy Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo navy Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
            c("black", "left-chest-k500-polo-black",
              "Black Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo negro Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
            c("white", "left-chest-k500-polo-white",
              "White Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo blanco Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
            c("heather", "left-chest-k500-polo-heather",
              "Heather grey Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo gris jaspeado Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
            c("red", "left-chest-k500-polo-red",
              "Red Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo rojo Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
            c("stone", "left-chest-k500-polo-stone",
              "Stone Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
              "Polo piedra Port Authority con un emblema bordado de Copper Mountain Air en el pecho izquierdo"),
         ],
     )},
    {"id": "runway-approach", "picker": "apparel", "default_style": "tee", "default_color": "navy",
     "sizes": APPAREL_SIZES, "note": "Back print", "note_es": "Estampado en la espalda",
     "name": "Runway Approach", "name_es": "Aproximación a pista",
     "desc": "A tall desert-sunset poster on the back: a perspective runway aimed at the CMA peak, with “Elevate your approach” at the footer.",
     "desc_es": "Un cartel alto de atardecer desértico en la espalda: una pista en perspectiva dirigida a la cumbre de CMA, con “Elevate your approach” al pie.",
     "styles": styles(
         tee=[c("navy", "runway-approach-navy-tee-front",
                "Navy tee with the three-line Copper Mountain Air crest on the left chest",
                "Camiseta navy con el emblema de tres líneas de Copper Mountain Air en el pecho izquierdo")],
     )},
    {"id": "collegiate", "picker": "apparel", "default_style": "tee", "default_color": "vintage-black",
     "sizes": APPAREL_SIZES,
     "name": "Nogales Collegiate", "name_es": "Collegiate de Nogales",
     "desc": "Arched NOGALES, straight ARIZONA, and a big athletic KOLS — no enclosing frame, faded three-color ink with a light screen-print distress.",
     "desc_es": "NOGALES en arco, ARIZONA en línea recta y un KOLS grande de estilo atlético, sin marco, en tres colores desgastados.",
     "styles": styles(
         tee=[c("vintage-black", "v2-collegiate-vintage-black-tee",
                "Washed vintage black tee with arched NOGALES, ARIZONA and a large KOLS in collegiate lettering",
                "Camiseta negra vintage con NOGALES, ARIZONA en arco y un KOLS grande de estilo universitario")],
         **{"long-sleeve": [c("navy", "collegiate-navy-ls",
                "Navy long-sleeve shirt with arched NOGALES, ARIZONA and a large KOLS in collegiate lettering",
                "Camiseta de manga larga navy con NOGALES, ARIZONA en arco y un KOLS grande de estilo universitario")]},
         hoodie=[c("black", "collegiate-black-hoodie",
                "Black hoodie with arched NOGALES, ARIZONA and a large KOLS in collegiate lettering",
                "Sudadera negra con NOGALES, ARIZONA en arco y un KOLS grande de estilo universitario")],
     )},
    {"id": "greetings", "picker": "apparel", "default_style": "tee", "default_color": "bone",
     "sizes": APPAREL_SIZES,
     "name": "Greetings from Nogales", "name_es": "Greetings from Nogales",
     "desc": "A rectangular travel postcard — saguaros, a setting sun, and Greetings from Nogales across the sky. The tee is a faded three-color vintage print; the hoodie and long sleeve use the full-color postcard.",
     "desc_es": "Una postal de viaje rectangular, con saguaros, un sol poniente y Greetings from Nogales en el cielo. La camiseta es una impresión vintage en tres colores; la sudadera y la manga larga usan la postal a todo color.",
     "styles": styles(
         tee=[c("bone", "v2-postcard-vintage-bone-tee",
                "Bone tee printed with a distressed Greetings from Nogales travel postcard",
                "Camiseta color hueso con una postal desgastada de Greetings from Nogales")],
         **{"long-sleeve": [c("natural", "postcard-natural-ls",
                "Natural long-sleeve shirt printed with a Greetings from Nogales travel postcard",
                "Camiseta de manga larga natural con una postal de Greetings from Nogales")]},
         hoodie=[c("sand", "v2-postcard-sand-hoodie",
                "Sand hoodie printed with a full-color Greetings from Nogales travel postcard",
                "Sudadera color arena con una postal a color de Greetings from Nogales")],
     )},
    {"id": "lousy", "picker": "apparel", "default_style": "tee", "default_color": "sand",
     "sizes": APPAREL_SIZES,
     "name": "Lousy T-Shirt", "name_es": "Lousy T-Shirt",
     "desc": "“I came all the way to Nogales and all I got was this lousy t-shirt.” Classic centered souvenir stack, half-sun and saguaros up top.",
     "desc_es": "“I came all the way to Nogales and all I got was this lousy t-shirt.” El clásico recuerdito centrado, con un medio sol y saguaros arriba.",
     "styles": styles(
         tee=[c("sand", "v2-lousy-tshirt-sand-tee",
                "Sand tee with a souvenir-stack slogan: I came all the way to Nogales and all I got was this lousy t-shirt",
                "Camiseta color arena con el eslogan de recuerdo: I came all the way to Nogales and all I got was this lousy t-shirt")],
         **{"long-sleeve": [c("natural", "lousy-natural-ls",
                "Natural long-sleeve shirt with a souvenir-stack slogan: I came all the way to Nogales and all I got was this lousy t-shirt",
                "Camiseta de manga larga natural con el eslogan de recuerdo: I came all the way to Nogales and all I got was this lousy t-shirt")]},
         hoodie=[c("sand", "lousy-sand-hoodie",
                "Sand hoodie with a souvenir-stack slogan: I came all the way to Nogales and all I got was this lousy t-shirt",
                "Sudadera color arena con el eslogan de recuerdo: I came all the way to Nogales and all I got was this lousy t-shirt")],
     )},
    {"id": "crosswind", "picker": "apparel", "default_style": "tee", "default_color": "navy",
     "sizes": APPAREL_SIZES,
     "name": "Nogales Crosswind", "name_es": "Viento cruzado de Nogales",
     "desc": "“I survived the Nogales crosswind.” Left-aligned field-report layout with a five-band windsock and a dashed runway footer.",
     "desc_es": "“I survived the Nogales crosswind.” Composición alineada a la izquierda, con una manga de viento de cinco bandas y una pista punteada al pie.",
     "styles": styles(
         tee=[c("navy", "v2-crosswind-navy-folded",
                "Navy tee with a left-aligned aviation layout and a windsock, reading I survived the Nogales crosswind",
                "Camiseta navy con una composición aeronáutica y una manga de viento que dice I survived the Nogales crosswind")],
         **{"long-sleeve": [c("navy", "crosswind-navy-ls",
                "Navy long-sleeve shirt with a left-aligned aviation layout and a windsock, reading I survived the Nogales crosswind",
                "Camiseta de manga larga navy con una composición aeronáutica y una manga de viento que dice I survived the Nogales crosswind")]},
         hoodie=[c("black", "crosswind-black-hoodie",
                "Black hoodie with a left-aligned aviation layout and a windsock, reading I survived the Nogales crosswind",
                "Sudadera negra con una composición aeronáutica y una manga de viento que dice I survived the Nogales crosswind")],
     )},
    {"id": "runway-0422", "picker": "apparel", "default_style": "tee", "default_color": "asphalt",
     "sizes": APPAREL_SIZES,
     "name": "Runway 04/22", "name_es": "Runway 04/22",
     "desc": "Big runway numerals in asphalt-paint stencil, with threshold stripes and verified KOLS data: 7,200 × 100 ft, elev. 3,955 ft, CTAF 122.8.",
     "desc_es": "Números grandes de pista en plantilla de pintura de asfalto, con franjas de umbral y datos verificados de KOLS: 7,200 × 100 ft, elev. 3,955 ft, CTAF 122.8.",
     "styles": styles(
         tee=[c("asphalt", "v3-runway-04-22-asphalt-tee",
                "Washed asphalt-grey tee printed with large runway numerals 04/22, threshold stripes, and verified KOLS airfield data",
                "Camiseta gris asfalto con los números de pista 04/22, franjas de umbral y datos verificados del aeródromo KOLS")],
         **{"long-sleeve": [c("navy", "runway-0422-navy-ls",
                "Navy long-sleeve shirt printed with large runway numerals 04/22, threshold stripes, and verified KOLS airfield data",
                "Camiseta de manga larga navy con los números de pista 04/22, franjas de umbral y datos verificados del aeródromo KOLS")]},
         hoodie=[c("black", "runway-0422-black-hoodie",
                "Black hoodie printed with large runway numerals 04/22, threshold stripes, and verified KOLS airfield data",
                "Sudadera negra con los números de pista 04/22, franjas de umbral y datos verificados del aeródromo KOLS")],
     )},
    {"id": "sectional", "picker": "apparel", "default_style": "tee", "default_color": "ivory",
     "sizes": APPAREL_SIZES,
     "name": "KOLS Sectional Chart", "name_es": "Carta seccional de KOLS",
     "desc": "A stylized Phoenix Sectional of the KOLS area — VOR rose, runway heading, and an FAA-style data block. Not a copy of a real chart, and not for navigation.",
     "desc_es": "Una seccional estilizada de Phoenix de la zona de KOLS: rosa VOR, rumbo de pista y un bloque de datos al estilo FAA. No es copia de una carta real ni sirve para navegación.",
     "styles": styles(
         tee=[c("ivory", "v3-sectional-chart-ivory-tee",
                "Ivory tee printed with a stylized Phoenix sectional chart of the KOLS area",
                "Camiseta marfil con una carta seccional estilizada de Phoenix de la zona de KOLS")],
         **{"long-sleeve": [c("natural", "sectional-natural-ls",
                "Natural long-sleeve shirt printed with a stylized Phoenix sectional chart of the KOLS area",
                "Camiseta de manga larga natural con una carta seccional estilizada de Phoenix de la zona de KOLS")]},
         hoodie=[c("sand", "sectional-sand-hoodie",
                "Sand hoodie printed with a stylized Phoenix sectional chart of the KOLS area",
                "Sudadera color arena con una carta seccional estilizada de Phoenix de la zona de KOLS")],
     )},
    {"id": "topo", "picker": "apparel", "default_style": "tee", "default_color": "olive",
     "sizes": APPAREL_SIZES,
     "name": "Patagonia &amp; Santa Rita Topo", "name_es": "Topo de Patagonia y Santa Rita",
     "desc": "Unframed topographic contours of the ranges around the field, parting around the CMA peak. Elevation and coordinates underneath.",
     "desc_es": "Curvas de nivel de las sierras alrededor del campo, abriéndose en la cumbre de CMA, sin marco. Elevación y coordenadas debajo.",
     "styles": styles(
         tee=[c("olive", "v3-topo-contours-olive-tee",
                "Desert olive tee printed with topographic contour lines parting around the Copper Mountain Air mark",
                "Camiseta olivo desértico con curvas de nivel que se abren alrededor de la marca de Copper Mountain Air")],
         **{"long-sleeve": [c("navy", "topo-navy-ls",
                "Navy long-sleeve shirt printed with topographic contour lines parting around the Copper Mountain Air mark",
                "Camiseta de manga larga navy con curvas de nivel que se abren alrededor de la marca de Copper Mountain Air")]},
         hoodie=[c("black", "topo-black-hoodie",
                "Black hoodie printed with topographic contour lines parting around the Copper Mountain Air mark",
                "Sudadera negra con curvas de nivel que se abren alrededor de la marca de Copper Mountain Air")],
     )},
    {"id": "luggage-tag-tee", "picker": "apparel", "default_style": "tee", "default_color": "heather",
     "sizes": APPAREL_SIZES,
     "name": "Nogales Intl Luggage Tag", "name_es": "Etiqueta de equipaje Nogales Intl",
     "desc": "A vintage airline claim tag for destination Arizona: OLS, Nogales Intl, Runway 04/22, field elev. 3,955 ft MSL, and a barcode stub.",
     "desc_es": "Una etiqueta vintage de equipaje con destino a Arizona: OLS, Nogales Intl, pista 04/22, elev. 3,955 ft MSL, y un talón con código de barras.",
     "styles": styles(
         tee=[c("heather", "v3-luggage-tag-heather-tee",
                "Heather grey tee printed with a vintage airline luggage tag reading OLS / Nogales Intl",
                "Camiseta gris jaspeado con una etiqueta vintage de equipaje que dice OLS / Nogales Intl")],
         **{"long-sleeve": [c("natural", "luggage-tag-natural-ls",
                "Natural long-sleeve shirt printed with a vintage airline luggage tag reading OLS / Nogales Intl",
                "Camiseta de manga larga natural con una etiqueta vintage de equipaje que dice OLS / Nogales Intl")]},
         hoodie=[c("sand", "luggage-tag-sand-hoodie",
                "Sand hoodie printed with a vintage airline luggage tag reading OLS / Nogales Intl",
                "Sudadera color arena con una etiqueta vintage de equipaje que dice OLS / Nogales Intl")],
     )},
    {"id": "tonal-hoodie", "picker": "apparel", "default_style": "hoodie", "default_color": "black",
     "sizes": APPAREL_SIZES,
     "name": "Fuel. Freight. Flight.", "name_es": "Fuel. Freight. Flight.",
     "desc": "The CMA mark, Copper Mountain Air, and Fuel. Freight. Flight. on heavyweight fleece. Black, charcoal, and dark heather use a ghosted gray print; brighter dark colors use white ink; light colors use dark ink. The tee has its own card.",
     "desc_es": "La marca de CMA, Copper Mountain Air y Fuel. Freight. Flight. sobre felpa de peso pesado. El negro, el carbón y el gris jaspeado oscuro usan un estampado gris tenue; los colores oscuros más vivos usan tinta blanca; los colores claros usan tinta oscura. La camiseta tiene su propia tarjeta.",
     "styles": styles(
         hoodie=[c("black", "v3-monochrome-tonal-hoodie",
                "Black hoodie with a light Copper Mountain Air mark and the line Fuel. Freight. Flight.",
                "Sudadera negra con la marca clara de Copper Mountain Air y la línea Fuel. Freight. Flight.")],
     )},
    {"id": "tonal-tee", "picker": "apparel", "default_style": "tee", "default_color": "black",
     "sizes": APPAREL_SIZES,
     "name": "Fuel. Freight. Flight.", "name_es": "Fuel. Freight. Flight.",
     "desc": "The same CMA mark, Copper Mountain Air, and Fuel. Freight. Flight. line as the hoodie. Black, charcoal, and dark heather use a ghosted gray print; brighter dark colors use white ink; light colors use dark ink.",
     "desc_es": "La misma marca de CMA, Copper Mountain Air y la línea Fuel. Freight. Flight. de la sudadera. El negro, el carbón y el gris jaspeado oscuro usan un estampado gris tenue; los colores oscuros más vivos usan tinta blanca; los colores claros usan tinta oscura.",
     "styles": styles(
         tee=[c("black", "fuel-freight-flight-tee-black",
                "Black tee with a light Copper Mountain Air mark and the line Fuel. Freight. Flight.",
                "Camiseta negra con la marca clara de Copper Mountain Air y la línea Fuel. Freight. Flight.")],
     )},
    {"id": "line-crew", "picker": "apparel", "default_style": "quarter-zip", "default_color": "navy",
     "sizes": APPAREL_SIZES, "note": "Line crew", "note_es": "Line crew",
     "name": "Line Crew", "name_es": "Line Crew",
     "desc": "A small left-chest crest — Copper Mountain Air, KOLS, Line Crew. Embroidered on the navy quarter-zip and the SOL’S 32000 windbreaker (the Line Crew polo has its own card); printed on the tee and long sleeve.",
     "desc_es": "Un pequeño emblema al pecho izquierdo — Copper Mountain Air, KOLS, Line Crew. Bordado en el quarter-zip navy y el cortavientos SOL’S 32000 (el polo Line Crew tiene su propia tarjeta); impreso en la camiseta y la manga larga.",
     "styles": styles(
         tee=[c("navy", "line-crew-navy-tee",
                "Navy tee with a small left-chest Copper Mountain Air Line Crew crest",
                "Camiseta navy con un pequeño emblema Line Crew de Copper Mountain Air en el pecho izquierdo")],
         **{"long-sleeve": [c("navy", "line-crew-navy-ls",
                "Navy long-sleeve shirt with a small left-chest Copper Mountain Air Line Crew crest",
                "Camiseta de manga larga navy con un pequeño emblema Line Crew de Copper Mountain Air en el pecho izquierdo")]},
         **{"quarter-zip": [c("navy", "v3-fbo-crew-quarter-zip",
                "Navy quarter-zip pullover with a small embroidered Copper Mountain Air crest on the left chest",
                "Sudadera navy con cierre de un cuarto y un pequeño emblema bordado de Copper Mountain Air en el pecho izquierdo")]},
         jacket=[c("navy", "line-crew-navy-jacket",
                "Navy SOL'S windbreaker with an embroidered Copper Mountain Air Line Crew crest on the left chest",
                "Cortavientos navy SOL'S con un emblema bordado Line Crew de Copper Mountain Air en el pecho izquierdo")],
         polo=[
            c("navy", "line-crew-k500-polo-navy",
              "Navy Port Authority polo with an embroidered Copper Mountain Air Line Crew crest on the left chest",
              "Polo navy Port Authority con un emblema bordado Line Crew de Copper Mountain Air en el pecho izquierdo"),
            c("black", "line-crew-k500-polo-black",
              "Black Port Authority polo with an embroidered Copper Mountain Air Line Crew crest on the left chest",
              "Polo negro Port Authority con un emblema bordado Line Crew de Copper Mountain Air en el pecho izquierdo"),
         ],
     )},


    {"id": "columbia-soft-shell", "picker": "apparel", "default_style": "soft-shell", "default_color": "black",
     "sizes": ["S", "M", "L", "XL", "2XL", "3XL", "4XL"],
     "price": "108.99",
     "price_by_size": {"S": "108.99", "M": "108.99", "L": "108.99", "XL": "108.99", "2XL": "110.99", "3XL": "112.99", "4XL": "114.99"},
     "note": "Embroidered right chest", "note_es": "Bordado en el pecho derecho",
     "name": "CMA Crest Columbia Soft Shell Jacket", "name_es": "Chaqueta soft shell Columbia con emblema CMA",
     "desc": "The Copper Mountain Air crest, embroidered in white and gold on the right chest of a Columbia Ascender soft shell. Water-resistant and wind-resistant.",
     "desc_es": "El emblema de Copper Mountain Air, bordado en blanco y dorado en el pecho derecho de una soft shell Columbia Ascender. Resistente al agua y al viento.",
     "styles": {"soft-shell": {"colors": [
         _columbia_soft_shell_color("black", "Black", "negra",
             ["S", "M", "L", "XL", "2XL", "3XL", "4XL"],
             {"S": 21806131, "M": 21806132, "L": 21806133, "XL": 21806134, "2XL": 21806135, "3XL": 21806136, "4XL": 21806137}),
         _columbia_soft_shell_color("collegiate-navy", "Collegiate navy", "navy universitario",
             ["M", "L", "XL", "2XL", "4XL"],
             {"M": 21806139, "L": 21806140, "XL": 21806141, "2XL": 21806142, "4XL": 21806143}),
         _columbia_soft_shell_color("graphite", "Graphite", "grafito",
             ["S", "M", "L", "XL", "2XL", "3XL", "4XL"],
             {"S": 21806144, "M": 21806145, "L": 21806146, "XL": 21806147, "2XL": 21806148, "3XL": 21806149, "4XL": 21806150}),
     ], "sizes": ["S", "M", "L", "XL", "2XL", "3XL", "4XL"],
        "cost_by_color": {
            "black": {"S": 9952, "M": 9952, "L": 9952, "XL": 9952, "2XL": 10152, "3XL": 10352, "4XL": 10552},
            "collegiate-navy": {"M": 9952, "L": 9952, "XL": 9952, "2XL": 10152, "4XL": 10552},
            "graphite": {"S": 9952, "M": 9952, "L": 9952, "XL": 9952, "2XL": 10152, "3XL": 10352, "4XL": 10552},
        }}}},

    {"id": 'ridgeline-cap', "picker": "apparel", "default_style": "dad-hat", "default_color": 'khaki',
     "sizes": [],
     "name": 'Ridgeline Cap', "name_es": 'Gorra Ridgeline',
     "desc": 'The Ridgeline, embroidered: saguaros, the mountain line, and the CMA mountain mark at the peak, with Copper Mountain Air® and Nogales, Arizona beneath.' + " Choose a Yupoong dad hat, a Yupoong mesh-back trucker, or an Otto structured cap. One size, adjustable.",
     "desc_es": 'Ridgeline bordada: saguaros, la línea de montañas y la marca de montaña de CMA en la cumbre, con Copper Mountain Air® y Nogales, Arizona debajo.' + " Elige gorra dad Yupoong, trucker Yupoong con malla o gorra estructurada Otto. Talla única, ajustable.",
     "styles": styles(
         **{'dad-hat': [
            c('black', "hat-pf-ridgeline-dad-black",
              'Black Yupoong 6245CM dad hat embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Gorra dad Yupoong 6245CM negra, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
            c('khaki', "hat-pf-ridgeline-dad-khaki",
              'Khaki Yupoong 6245CM dad hat embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Gorra dad Yupoong 6245CM khaki, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
            c('navy', "hat-pf-ridgeline-dad-navy",
              'Navy Yupoong 6245CM dad hat embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Gorra dad Yupoong 6245CM navy, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
         ]},
         **{'trucker': [
            c('black', "hat-pf-ridgeline-trucker-black",
              'Black Yupoong 6606 trucker embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Trucker Yupoong 6606 negra, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
            c('charcoal', "hat-pf-ridgeline-trucker-charcoal",
              'Charcoal Yupoong 6606 trucker embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Trucker Yupoong 6606 carbón, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
            c('navy-white', "hat-pf-ridgeline-trucker-navy",
              'Navy and white Yupoong 6606 trucker embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Trucker Yupoong 6606 navy y blanca, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
         ]},
         **{'structured': [
            c('black', "hat-pf-ridgeline-structured-black",
              'Black Otto Cap 31-069 structured cap embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Gorra estructurada Otto Cap 31-069 negra, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
            c('white', "hat-pf-ridgeline-structured-white",
              'White Otto Cap 31-069 structured cap embroidered with the Ridgeline: saguaros, the mountain line, and the CMA mark at the peak over COPPER MOUNTAIN AIR',
              'Gorra estructurada Otto Cap 31-069 blanca, bordada con Ridgeline: saguaros, la línea de montañas y la marca de CMA en la cumbre sobre COPPER MOUNTAIN AIR'),
         ]},
     )},
    {"id": 'runway-0422-cap', "picker": "apparel", "default_style": "dad-hat", "default_color": 'navy',
     "sizes": [],
     "name": 'Runway 04/22 Cap', "name_es": 'Gorra Runway 04/22',
     "desc": 'Our runway, stitched big: RWY 04/22 over a rule line and KOLS · Nogales, Arizona.' + " Choose a Yupoong dad hat, a Yupoong mesh-back trucker, or an Otto structured cap. One size, adjustable.",
     "desc_es": 'Nuestra pista, bordada en grande: RWY 04/22 sobre una línea y KOLS · Nogales, Arizona.' + " Elige gorra dad Yupoong, trucker Yupoong con malla o gorra estructurada Otto. Talla única, ajustable.",
     "styles": styles(
         **{'dad-hat': [
            c('black', "hat-pf-runway-dad-black",
              'Black Yupoong 6245CM dad hat embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Gorra dad Yupoong 6245CM negra, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
            c('khaki', "hat-pf-runway-dad-khaki",
              'Khaki Yupoong 6245CM dad hat embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Gorra dad Yupoong 6245CM khaki, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
            c('navy', "hat-pf-runway-dad-navy",
              'Navy Yupoong 6245CM dad hat embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Gorra dad Yupoong 6245CM navy, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
         ]},
         **{'trucker': [
            c('black', "hat-pf-runway-trucker-black",
              'Black Yupoong 6606 trucker embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Trucker Yupoong 6606 negra, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
            c('charcoal', "hat-pf-runway-trucker-charcoal",
              'Charcoal Yupoong 6606 trucker embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Trucker Yupoong 6606 carbón, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
            c('navy-white', "hat-pf-runway-trucker-navy",
              'Navy and white Yupoong 6606 trucker embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Trucker Yupoong 6606 navy y blanca, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
         ]},
         **{'structured': [
            c('black', "hat-pf-runway-structured-black",
              'Black Otto Cap 31-069 structured cap embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Gorra estructurada Otto Cap 31-069 negra, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
            c('white', "hat-pf-runway-structured-white",
              'White Otto Cap 31-069 structured cap embroidered RWY 04/22 over KOLS · Nogales, Arizona',
              'Gorra estructurada Otto Cap 31-069 blanca, bordada con RWY 04/22 sobre KOLS · Nogales, Arizona'),
         ]},
     )},
    {"id": 'nogales-kols-cap', "picker": "apparel", "default_style": "dad-hat", "default_color": 'black',
     "sizes": [],
     "name": 'Nogales KOLS Cap', "name_es": 'Gorra Nogales KOLS',
     "desc": 'Collegiate-style embroidery for the home field: NOGALES over ARIZONA, a small Copper Mountain Air® mark on the rule, and KOLS.' + " Choose a Yupoong dad hat, a Yupoong mesh-back trucker, or an Otto structured cap. One size, adjustable.",
     "desc_es": 'Bordado estilo universitario para nuestro aeropuerto: NOGALES sobre ARIZONA, la marca Copper Mountain Air® en la línea y KOLS.' + " Elige gorra dad Yupoong, trucker Yupoong con malla o gorra estructurada Otto. Talla única, ajustable.",
     "styles": styles(
         **{'dad-hat': [
            c('black', "hat-pf-nogales-dad-black",
              'Black Yupoong 6245CM dad hat embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Gorra dad Yupoong 6245CM negra, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
            c('khaki', "hat-pf-nogales-dad-khaki",
              'Khaki Yupoong 6245CM dad hat embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Gorra dad Yupoong 6245CM khaki, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
            c('navy', "hat-pf-nogales-dad-navy",
              'Navy Yupoong 6245CM dad hat embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Gorra dad Yupoong 6245CM navy, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
         ]},
         **{'trucker': [
            c('black', "hat-pf-nogales-trucker-black",
              'Black Yupoong 6606 trucker embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Trucker Yupoong 6606 negra, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
            c('charcoal', "hat-pf-nogales-trucker-charcoal",
              'Charcoal Yupoong 6606 trucker embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Trucker Yupoong 6606 carbón, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
            c('navy-white', "hat-pf-nogales-trucker-navy",
              'Navy and white Yupoong 6606 trucker embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Trucker Yupoong 6606 navy y blanca, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
         ]},
         **{'structured': [
            c('black', "hat-pf-nogales-structured-black",
              'Black Otto Cap 31-069 structured cap embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Gorra estructurada Otto Cap 31-069 negra, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
            c('white', "hat-pf-nogales-structured-white",
              'White Otto Cap 31-069 structured cap embroidered in collegiate letters: NOGALES, ARIZONA, the CMA mark, and KOLS',
              'Gorra estructurada Otto Cap 31-069 blanca, bordada con letras universitarias: NOGALES, ARIZONA, la marca de CMA y KOLS'),
         ]},
     )},
    {"id": 'arched-cap', "picker": "apparel", "default_style": "dad-hat", "default_color": 'khaki',
     "sizes": [],
     "name": 'Copper Mountain Air Arched Cap', "name_es": 'Gorra Copper Mountain Air en arco',
     "desc": 'Copper Mountain Air® arched over the mountain mark, embroidered in one color. Clean and easy to wear.' + " Choose a Yupoong dad hat, a Yupoong mesh-back trucker, or an Otto structured cap. One size, adjustable.",
     "desc_es": 'Copper Mountain Air® en arco sobre la marca de montaña, bordado en un color. Sencilla y fácil de usar.' + " Elige gorra dad Yupoong, trucker Yupoong con malla o gorra estructurada Otto. Talla única, ajustable.",
     "styles": styles(
         **{'dad-hat': [
            c('black', "hat-pf-arched-dad-black",
              'Black Yupoong 6245CM dad hat embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Gorra dad Yupoong 6245CM negra, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
            c('khaki', "hat-pf-arched-dad-khaki",
              'Khaki Yupoong 6245CM dad hat embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Gorra dad Yupoong 6245CM khaki, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
            c('navy', "hat-pf-arched-dad-navy",
              'Navy Yupoong 6245CM dad hat embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Gorra dad Yupoong 6245CM navy, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
         ]},
         **{'trucker': [
            c('black', "hat-pf-arched-trucker-black",
              'Black Yupoong 6606 trucker embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Trucker Yupoong 6606 negra, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
            c('charcoal', "hat-pf-arched-trucker-charcoal",
              'Charcoal Yupoong 6606 trucker embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Trucker Yupoong 6606 carbón, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
            c('navy-white', "hat-pf-arched-trucker-navy",
              'Navy and white Yupoong 6606 trucker embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Trucker Yupoong 6606 navy y blanca, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
         ]},
         **{'structured': [
            c('black', "hat-pf-arched-structured-black",
              'Black Otto Cap 31-069 structured cap embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Gorra estructurada Otto Cap 31-069 negra, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
            c('white', "hat-pf-arched-structured-white",
              'White Otto Cap 31-069 structured cap embroidered with COPPER MOUNTAIN AIR arched over the CMA mountain mark',
              'Gorra estructurada Otto Cap 31-069 blanca, bordada con COPPER MOUNTAIN AIR en arco sobre la marca de montaña de CMA'),
         ]},
     )},

    {"id": "saguaro-sticker", "picker": "simple", "kind": "sticker",
     "eyebrow": "Vinyl sticker · 4 × 4 in", "eyebrow_es": "Calcomanía de vinil · 4 × 4 pulg",
     "name": "Saguaro Patch Sticker", "name_es": "Calcomanía del parche de saguaro",
     "desc": "The same saguaro patch as a 4 × 4 in vinyl sticker — built to live on a toolbox, a flight bag, or a water bottle.",
     "desc_es": "El mismo parche de saguaro en una calcomanía de vinil de 4 × 4 pulgadas: pensada para una caja de herramientas, una bolsa de vuelo o una botella.",
     "image": "saguaro-sticker-closeup",
     "alt": "Round Copper Mountain Air saguaro patch sticker: two saguaros and the CMA mark on a setting sun, with KOLS and Nogales, Arizona, on a white border",
     "alt_es": "Calcomanía redonda del parche de saguaro de Copper Mountain Air: dos saguaros y la marca de CMA sobre un sol poniente, con KOLS y Nogales, Arizona, en un borde blanco"},
    {"id": "kols-aerial-ornament", "picker": "apparel", "default_style": "ornament-porcelain", "default_color": "full-color",
     "hide_color": True, "sizes": [],
     "name": "KOLS Aerial Ornament", "name_es": "Adorno aéreo KOLS",
     "desc": "Nogales International from above: runway 04/22, the ramp, high-desert grass and oak scrub, and the Patagonia Mountains on the skyline. Copper Mountain Air® and 2026. Choose a 2.75-inch porcelain circle with a gold cord, or a 3.5-inch beveled crystal-glass round with a hanging ribbon.",
     "desc_es": "Nogales International desde el aire: la pista 04/22, la rampa, pastizal y encinos del desierto alto y las montañas de Patagonia en el horizonte. Copper Mountain Air® y 2026. Elige un círculo de porcelana de 2.75 pulgadas con cordón dorado, o un redondo de cristal biselado de 3.5 pulgadas con listón para colgar.",
     "styles": styles(
         **{"ornament-porcelain": [c("full-color", "kols-aerial-ornament-porcelain",
              "Round porcelain ornament with a medallion aerial view of Nogales International Airport runway 04/22 and the Patagonia Mountains, Copper Mountain Air® and 2026",
              "Adorno redondo de porcelana con un medallón con vista aérea de la pista 04/22 del Aeropuerto Internacional de Nogales y las montañas de Patagonia, Copper Mountain Air® y 2026")],
            "ornament-glass": [c("full-color", "kols-aerial-ornament-glass",
              "Round beveled crystal-glass ornament with a hanging ribbon, printed with an aerial view of Nogales International Airport runway 04/22, the Patagonia Mountains, Copper Mountain Air® and 2026",
              "Adorno redondo de cristal biselado con listón para colgar, impreso con una vista aérea de la pista 04/22 del Aeropuerto Internacional de Nogales, las montañas de Patagonia, Copper Mountain Air® y 2026")]},
     )},
    {"id": "saguaro-koozie", "picker": "simple", "kind": "koozie",
     "eyebrow": "Koozie · Navy", "eyebrow_es": "Enfriador · Navy",
     "name": "Saguaro Patch Koozie", "name_es": "Enfriador del parche de saguaro",
     "desc": "The saguaro patch wrapped on a navy can cooler. A small, useful piece of the field to throw in a bag.",
     "desc_es": "El parche de saguaro en un enfriador de lata navy. Una pieza pequeña y útil del campo para llevar en la bolsa.",
     "image": "v2-saguaro-koozie-tailgate",
     "alt": "Navy can koozie printed with the circular saguaro and KOLS patch",
     "alt_es": "Enfriador de lata navy con el parche circular de saguaro y KOLS"},
]


# Women's and youth styles for each apparel design. Mockups are the design's print art
# placed on Printful's own flat product photos (no AI imagery); see
# cma-merch/source/build_womens_youth.py. Images: assets/img/store/wy-<design>-<style>-<color>.
WY_GARMENTS = {
    # style: (light blank, dark blank, sizes, EN garment, ES garment)
    "womens-tee": ("natural", "black", ["XS", "S", "M", "L", "XL", "2XL", "3XL"],
                   "Bella+Canvas 6110 women's heavyweight tee", "camiseta de mujer Bella+Canvas 6110"),
    "womens-hoodie": ("athletic-heather", "black", ["XS", "S", "M", "L", "XL", "2XL"],
                      "AS Colour 4161 women's relax hoodie", "sudadera de mujer AS Colour 4161"),
    "youth-tee": ("white", "navy", ["XS", "S", "M", "L", "XL"],
                  "Gildan 64000B youth softstyle tee", "camiseta juvenil Gildan 64000B"),
    "youth-hoodie": ("ivory", "black", ["XS", "S", "M", "L", "XL"],
                     "Comfort Colors 1467Y youth hoodie", "sudadera juvenil Comfort Colors 1467Y"),
}

# Size menu labels per women's/youth style. Values stay XS..XL (what the picker stores); the
# visible label says who the size is for. Youth ages are the manufacturers' own size charts:
# Gildan 64000B spec sheet (XS 4, S 6-8, M 10-12, L 14-16, XL 18-20) and Comfort Colors 1467Y
# spec sheet (XS 2-4, S 6-8, M 10-12, L 14-16, XL 18-20). Printful's own chart gives inches only.
WY_SIZE_LABELS = {
    "womens-tee": (
        {s: f"Women's {s}" for s in ["XS", "S", "M", "L", "XL", "2XL", "3XL"]},
        {s: f"Mujer {s}" for s in ["XS", "S", "M", "L", "XL", "2XL", "3XL"]},
    ),
    "womens-hoodie": (
        {s: f"Women's {s}" for s in ["XS", "S", "M", "L", "XL", "2XL"]},
        {s: f"Mujer {s}" for s in ["XS", "S", "M", "L", "XL", "2XL"]},
    ),
    "youth-tee": (
        {"XS": "Youth XS (4)", "S": "Youth S (6-8)", "M": "Youth M (10-12)",
         "L": "Youth L (14-16)", "XL": "Youth XL (18-20)"},
        {"XS": "Juvenil XS (4 años)", "S": "Juvenil S (6-8 años)", "M": "Juvenil M (10-12 años)",
         "L": "Juvenil L (14-16 años)", "XL": "Juvenil XL (18-20 años)"},
    ),
    "youth-hoodie": (
        {"XS": "Youth XS (2-4)", "S": "Youth S (6-8)", "M": "Youth M (10-12)",
         "L": "Youth L (14-16)", "XL": "Youth XL (18-20)"},
        {"XS": "Juvenil XS (2-4 años)", "S": "Juvenil S (6-8 años)", "M": "Juvenil M (10-12 años)",
         "L": "Juvenil L (14-16 años)", "XL": "Juvenil XL (18-20 años)"},
    ),
}

# product id: (image slug, garment sides, EN print phrase, ES print phrase)
WY_DESIGNS = {
    "ridgeline": ("ridgeline", ("light", "dark"),
                  "printed with a wide mountain ridgeline and the Copper Mountain Air wordmark",
                  "con una línea de montañas y el logotipo de Copper Mountain Air"),
    "left-chest": ("left-chest", ("dark", "light"),
                   "with a left-chest Copper Mountain Air crest",
                   "con el emblema de Copper Mountain Air en el pecho izquierdo"),
    "collegiate": ("collegiate", ("dark", "light"),
                   "printed with arched NOGALES, ARIZONA and a big KOLS",
                   "con NOGALES en arco, ARIZONA y un KOLS grande"),
    "greetings": ("greetings", ("light",),
                  "printed with the Greetings from Nogales postcard",
                  "con la postal Greetings from Nogales"),
    "lousy": ("lousy", ("light", "dark"),
              "printed with the Nogales lousy t-shirt souvenir stack",
              "con el clásico recuerdo de Nogales y la camiseta"),
    "crosswind": ("crosswind", ("dark", "light"),
                  "printed with I survived the Nogales crosswind and a windsock",
                  "con I survived the Nogales crosswind y una manga de viento"),
    "runway-0422": ("runway-0422", ("dark",),
                    "printed with big 04/22 runway numerals and threshold stripes",
                    "con los números de pista 04/22 y franjas de umbral"),
    "sectional": ("sectional", ("light",),
                  "printed with a stylized KOLS sectional chart",
                  "con una carta seccional estilizada de KOLS"),
    "topo": ("topo", ("dark",),
             "printed with topographic contours around the CMA peak",
             "con curvas topográficas alrededor de la cumbre de CMA"),
    "luggage-tag-tee": ("luggage-tag", ("light",),
                        "printed with a vintage Nogales airline luggage tag",
                        "con una etiqueta de equipaje antigua de Nogales"),
    "tonal-tee": ("fuel-freight-flight", ("dark",),
                  "printed with the Copper Mountain Air mark and Fuel. Freight. Flight.",
                  "con la marca de Copper Mountain Air y Fuel. Freight. Flight."),
    "line-crew": ("line-crew", ("dark",),
                  "with a left-chest Copper Mountain Air Line Crew crest",
                  "con el emblema Line Crew de Copper Mountain Air en el pecho izquierdo"),
}

_COLOR_WORDS = {
    "natural": ("Natural", "natural"), "black": ("Black", "negra"),
    "athletic-heather": ("Athletic heather", "gris jaspeado"), "white": ("White", "blanca"),
    "navy": ("Navy", "navy"), "ivory": ("Ivory", "marfil"),
}


def _add_womens_youth(products):
    for item in products:
        spec = WY_DESIGNS.get(item["id"])
        if not spec:
            continue
        slug, sides, en, es = spec
        for sid, (light, dark, sizes, g_en, g_es) in WY_GARMENTS.items():
            if item["id"] == "tonal-tee" and "hoodie" in sid:
                continue  # the tee card is tees only; the hoodie has its own card
            colors = []
            for side in sides:
                col = light if side == "light" else dark
                if item["id"] == "tonal-tee" and sid == "youth-tee":
                    col = "black"  # tonal slate on navy would not read; the youth tee comes in black
                cen, ces = _COLOR_WORDS[col]
                colors.append(c(col, f"wy-{slug}-{sid}-{col}",
                                f"{cen} {g_en} {en}",
                                f"{g_es[0].upper()}{g_es[1:]} {ces} {es}"))
            item["styles"][sid] = {"colors": colors, "sizes": sizes,
                                   "size_labels_en": WY_SIZE_LABELS[sid][0],
                                   "size_labels_es": WY_SIZE_LABELS[sid][1]}


WOMENS_POLO_SIZES = ["S", "M", "L", "XL", "2XL"]


def _split_polos(products):
    """Polos are their own store cards (not a Style option on the left-chest / Line Crew cards)."""
    by = {p_["id"]: p_ for p_ in products}
    lc, lcrew = by["left-chest"], by["line-crew"]
    men_cols = lc["styles"].pop("polo")["colors"]
    crew_cols = lcrew["styles"].pop("polo")["colors"]
    wcols = []
    for cid, slug, en, es in [("black", "black", "Black", "negro"), ("navy", "navy", "Navy", "navy"),
                              ("white", "white", "White", "blanco"), ("sport-grey", "sport-grey", "Sport grey", "gris deportivo")]:
        wcols.append(c(cid, f"wy-left-chest-womens-polo-{slug}",
                       f"{en} Gildan women's pique polo with an embroidered Copper Mountain Air crest on the left chest",
                       f"Polo de mujer Gildan de piqué {es} con un emblema bordado de Copper Mountain Air en el pecho izquierdo"))
    cards = [
        {"id": "cma-polo", "picker": "apparel", "default_style": "polo", "default_color": "navy",
         "no_eyebrow": True, "sizes": APPAREL_SIZES, "note": "Embroidered left chest", "note_es": "Bordado en el pecho izquierdo",
         "name": "CMA Polo", "name_es": "Polo CMA",
         "desc": "The Copper Mountain Air crest, embroidered on a premium Port Authority polo.",
         "desc_es": "El emblema de Copper Mountain Air, bordado en un polo premium Port Authority.",
         "styles": {"polo": {"colors": men_cols}}},
        {"id": "cma-womens-polo", "picker": "apparel", "default_style": "womens-polo", "default_color": "navy",
         "no_eyebrow": True, "sizes": WOMENS_POLO_SIZES, "note": "Embroidered left chest", "note_es": "Bordado en el pecho izquierdo",
         "name": "CMA Women’s Polo", "name_es": "Polo CMA de mujer",
         "desc": "The Copper Mountain Air crest, embroidered on a soft Gildan piqué polo.",
         "desc_es": "El emblema de Copper Mountain Air, bordado en un suave polo de piqué Gildan.",
         "styles": {"womens-polo": {"colors": wcols, "sizes": WOMENS_POLO_SIZES,
                                    "size_labels_en": {s_: f"Women's {s_}" for s_ in WOMENS_POLO_SIZES},
                                    "size_labels_es": {s_: f"Mujer {s_}" for s_ in WOMENS_POLO_SIZES}}}},
        {"id": "line-crew-polo", "picker": "apparel", "default_style": "polo", "default_color": "navy",
         "no_eyebrow": True, "sizes": APPAREL_SIZES, "note": "Line crew · Embroidered", "note_es": "Line crew · Bordado",
         "name": "Line Crew Polo", "name_es": "Polo Line Crew",
         "desc": "The Line Crew crest, embroidered on a premium Port Authority polo.",
         "desc_es": "El emblema Line Crew, bordado en un polo premium Port Authority.",
         "styles": {"polo": {"colors": crew_cols}}},
    ]
    at = [p_["id"] for p_ in products].index("left-chest") + 1
    products[at:at] = cards


_split_polos(PRODUCTS_2026)


HAT_DESIGNS = [  # (old card id, design id, EN label, ES label)
    ("ridgeline-cap", "ridgeline", "Ridgeline", "Ridgeline"),
    ("runway-0422-cap", "runway", "Runway 04/22", "Runway 04/22"),
    ("nogales-kols-cap", "nogales", "Nogales KOLS", "Nogales KOLS"),
    ("arched-cap", "arched", "Arched", "En arco"),
]

HAT_STYLES = [  # (style id, card id, EN name, ES name, EN desc, ES desc, color order)
    ("dad-hat", "dad-hat", "Dad Hat", "Gorra dad",
     "A soft, low-profile Yupoong dad hat, embroidered with the design you pick. One size, adjustable.",
     "Una gorra dad Yupoong suave y de perfil bajo, bordada con el diseño que elijas. Talla única, ajustable.",
     ["black", "navy", "spruce", "khaki"]),
    ("trucker", "trucker-hat", "Trucker Hat", "Gorra trucker",
     "A Yupoong mesh-back trucker, embroidered with the design you pick. One size, adjustable.",
     "Una trucker Yupoong con malla atrás, bordada con el diseño que elijas. Talla única, ajustable.",
     ["black", "navy-white", "charcoal"]),
    ("structured", "structured-cap", "Structured Cap", "Gorra estructurada",
     "A firm-front Otto structured cap, embroidered with the design you pick. One size, adjustable.",
     "Una gorra estructurada Otto de frente firme, bordada con el diseño que elijas. Talla única, ajustable.",
     ["black", "white"]),
]


def _hat_cards(products):
    """One card per hat style (Dad / Trucker / Structured); the Design picker lists the four designs."""
    by = {p_["id"]: p_ for p_ in products}
    # Spruce dad hat: same embroidery as the navy hat on the Spruce blank
    for old, did, den, des in HAT_DESIGNS:
        dad = by[old]["styles"]["dad-hat"]["colors"]
        nv = next(c_ for c_ in dad if c_["id"] == "navy")
        if not any(c_["id"] == "spruce" for c_ in dad):
            dad.append(c("spruce", f"hat-pf-{did}-dad-spruce",
                         nv["alt"].replace("Navy", "Spruce"),
                         nv["alt_es"].replace(" navy,", " verde abeto,")))
    cards = []
    for sid, cid, name, name_es, desc, desc_es, order in HAT_STYLES:
        styles_ = {}
        for old, did, den, des in HAT_DESIGNS:
            cols = {c_["id"]: c_ for c_ in by[old]["styles"][sid]["colors"]}
            styles_[did] = {"colors": [cols[k] for k in order]}
        cards.append({
            "id": cid, "picker": "apparel", "default_style": "ridgeline", "default_color": "black",
            "no_eyebrow": True, "sizes": [], "hat": sid, "price": STORE_PRICES[sid],
            "style_label": ("Design", "Diseño"),
            "style_labels": {did: (den, des) for _, did, den, des in HAT_DESIGNS},
            "name": name, "name_es": name_es, "desc": desc, "desc_es": desc_es,
            "styles": styles_,
        })
    idx = [p_["id"] for p_ in products].index("ridgeline-cap")
    drop = {o for o, *_ in HAT_DESIGNS}
    products[:] = [p_ for p_ in products if p_["id"] not in drop]
    products[idx:idx] = cards


_hat_cards(PRODUCTS_2026)

_add_womens_youth(PRODUCTS_2026)


# Colors Seth added to these products in the Printful Quick Store on Nov 27, 2026. Each image is
# Printful's own photo of that color (Quick Store variant mockup; trucker side/back = Printful's
# catalog photos of the blank), placed on the card ground by cma-merch/colors-nov30/build_colors.py.
# (product id, style id, image prefix, EN garment phrase, ES garment phrase, [color ids])
PRINTFUL_NOV27_COLORS = [
    ("left-chest", "tee", "pf-left-chest-tee",
     "tee with a small left-chest Copper Mountain Air crest",
     "Camiseta color {c} con un pequeño emblema de Copper Mountain Air en el pecho izquierdo",
     ["black", "maroon", "forest-green", "dark-heather", "red", "royal", "charcoal"]),
    ("left-chest", "long-sleeve", "pf-left-chest-ls",
     "long-sleeve shirt with a small left-chest Copper Mountain Air crest",
     "Camiseta de manga larga color {c} con un pequeño emblema de Copper Mountain Air en el pecho izquierdo",
     ["black", "maroon", "forest-green", "red", "royal", "military-green"]),
    ("cma-polo", "polo", "pf-left-chest-polo",
     "Port Authority polo with an embroidered Copper Mountain Air crest on the left chest",
     "Polo Port Authority color {c} con un emblema bordado de Copper Mountain Air en el pecho izquierdo",
     ["steel"]),
    ("line-crew", "tee", "pf-line-crew-tee",
     "tee with a left-chest Copper Mountain Air Line Crew crest",
     "Camiseta color {c} con el emblema Line Crew de Copper Mountain Air en el pecho izquierdo",
     ["black", "maroon", "forest-green", "dark-heather", "red", "royal", "charcoal"]),
    ("line-crew", "long-sleeve", "pf-line-crew-ls",
     "long-sleeve shirt with a left-chest Copper Mountain Air Line Crew crest",
     "Camiseta de manga larga color {c} con el emblema Line Crew de Copper Mountain Air en el pecho izquierdo",
     ["black", "maroon", "forest-green", "red", "royal", "military-green"]),
    ("line-crew-polo", "polo", "pf-line-crew-polo",
     "Port Authority polo with an embroidered Line Crew crest on the left chest",
     "Polo Port Authority color {c} con el emblema Line Crew bordado en el pecho izquierdo",
     ["red", "steel"]),
    ("tonal-tee", "tee", "pf-fff-tee",
     "tee printed with the Copper Mountain Air mark and Fuel. Freight. Flight.",
     "Camiseta color {c} con la marca de Copper Mountain Air y Fuel. Freight. Flight.",
     ["navy", "dark-chocolate", "purple", "maroon", "forest-green", "dark-heather"]),
    ("tonal-tee", "womens-tee", "pf-fff-womens-tee",
     "Bella+Canvas 6400 women's relaxed tee printed with the Copper Mountain Air mark and Fuel. Freight. Flight.",
     "Camiseta de mujer Bella+Canvas 6400 color {c} con la marca de Copper Mountain Air y Fuel. Freight. Flight.",
     ["navy", "forest", "maroon"]),
    ("tonal-tee", "youth-tee", "pf-fff-youth-tee",
     "Bella+Canvas 3001Y youth tee printed with the Copper Mountain Air mark and Fuel. Freight. Flight.",
     "Camiseta juvenil Bella+Canvas 3001Y color {c} con la marca de Copper Mountain Air y Fuel. Freight. Flight.",
     ["navy", "royal", "red"]),
    ("dad-hat", "arched", "hat-pf-arched-dad",
     "Yupoong dad hat, front, embroidered with the arched Copper Mountain Air wordmark and CMA mark",
     "Gorra dad Yupoong color {c}, de frente, bordada con Copper Mountain Air en arco y la marca de CMA",
     ["cranberry", "dark-grey", "green-camo"]),
    ("trucker-hat", "arched", "hat-pf-arched-trucker",
     "Yupoong trucker hat, front, embroidered with the arched Copper Mountain Air wordmark and CMA mark",
     "Gorra trucker Yupoong color {c}, de frente, bordada con Copper Mountain Air en arco y la marca de CMA",
     ["cranberry", "red", "dark-heather-gray", "evergreen"]),
]


def _add_printful_nov27_colors(products):
    by = {p_["id"]: p_ for p_ in products}
    for pid, sid, prefix, en, es, cids in PRINTFUL_NOV27_COLORS:
        cols = by[pid]["styles"][sid]["colors"]
        have = {c_["id"] for c_ in cols}
        for cid in cids:
            if cid in have:
                continue
            cen, ces = COLOR_LABELS[cid]
            cols.append(c(cid, f"{prefix}-{cid}", f"{cen} {en}", es.format(c=ces.lower())))


_add_printful_nov27_colors(PRODUCTS_2026)


def _retarget_fff_bella_tees(products):
    """Fuel. Freight. Flight. women's and youth tees moved to Bella+Canvas 6400 and 3001Y."""
    tee = next(p_ for p_ in products if p_["id"] == "tonal-tee")
    womens = tee["styles"]["womens-tee"]
    womens["sizes"] = ["S", "M", "L", "XL", "2XL", "3XL"]
    womens["size_labels_en"] = {s: f"Women's {s}" for s in womens["sizes"]}
    womens["size_labels_es"] = {s: f"Mujer {s}" for s in womens["sizes"]}
    for col in womens["colors"]:
        col["alt"] = col["alt"].replace(
            "Bella+Canvas 6110 women's heavyweight tee",
            "Bella+Canvas 6400 women's relaxed tee",
        )
        col["alt_es"] = col["alt_es"].replace(
            "Camiseta de mujer Bella+Canvas 6110",
            "Camiseta de mujer Bella+Canvas 6400",
        ).replace(
            "camiseta de mujer Bella+Canvas 6110",
            "camiseta de mujer Bella+Canvas 6400",
        )
    youth = tee["styles"]["youth-tee"]
    youth["sizes"] = ["S", "M", "L", "XL"]
    youth["size_labels_en"] = {
        "S": "Youth S (6-8)", "M": "Youth M (10-12)",
        "L": "Youth L (14-16)", "XL": "Youth XL (18-20)",
    }
    youth["size_labels_es"] = {
        "S": "Juvenil S (6-8 años)", "M": "Juvenil M (10-12 años)",
        "L": "Juvenil L (14-16 años)", "XL": "Juvenil XL (18-20 años)",
    }
    for col in youth["colors"]:
        col["alt"] = col["alt"].replace(
            "Gildan 64000B youth softstyle tee",
            "Bella+Canvas 3001Y youth tee",
        )
        col["alt_es"] = col["alt_es"].replace(
            "Camiseta juvenil Gildan 64000B",
            "Camiseta juvenil Bella+Canvas 3001Y",
        ).replace(
            "camiseta juvenil Gildan 64000B",
            "camiseta juvenil Bella+Canvas 3001Y",
        )


_retarget_fff_bella_tees(PRODUCTS_2026)


def product_default(item):
    """Return (style_id, color_dict) for the card's initial mockup and price."""
    if item.get("picker") != "apparel":
        return item.get("kind"), {
            "id": item.get("default_color") or item.get("kind"),
            "image": item["image"],
            "alt": item["alt"],
            "alt_es": item["alt_es"],
        }
    style = item.get("default_style") or next(iter(item["styles"]))
    colors = item["styles"][style]["colors"]
    want = item.get("default_color")
    color = next((c for c in colors if c["id"] == want), colors[0])
    return style, color


def product_eyebrow(item, style_id, color_id, es=False):
    if item.get("picker") != "apparel":
        return item["eyebrow_es"] if es else item["eyebrow"]
    style = (item.get("style_labels", {}).get(style_id) or STYLE_LABELS[style_id])[1 if es else 0]
    color = COLOR_LABELS.get(color_id, (color_id, color_id))[1 if es else 0]
    note = item.get("note_es" if es else "note")
    parts = ([style] if item.get("hide_color") else [style, color]) + ([note] if note else [])
    return " · ".join(parts)


def featured_collection(today=None):
    """Latest collection whose drop date has arrived and that has products."""
    today = today or date.today()
    ready = [c for c in STORE_COLLECTIONS if c.get("products") and c["drop"] <= today]
    if not ready:
        return STORE_COLLECTIONS[0]
    return max(ready, key=lambda c: c["year"])


def past_collections(today=None):
    """Older collections, still listed and purchasable. Empty until a newer year is featured."""
    feat = featured_collection(today)
    return [c for c in STORE_COLLECTIONS
            if c["year"] < feat["year"] and c.get("products")]


def collection_tagline(coll, es=False):
    if es:
        return (f"Una nueva línea cada año — la Colección {coll['next_year']} "
                f"sale {coll['next_drop_es']}.")
    return (f"A new lineup every year — the {coll['next_year']} Collection "
            f"drops {coll['next_drop']}.")


STORE_COLLECTIONS = [
    {
        "year": 2026,
        "drop": date(2026, 1, 1),
        "next_year": 2027,
        "next_drop": "January 1",
        "next_drop_es": "el 1 de enero",
        "title": "2026 Collection",
        "title_es": "Colección 2026",
        "h2": "From the ramp at 3,955 feet.",
        "h2_es": "Desde la rampa a 3,955 pies.",
        "lede": "Designs built around the field: Runway 04/22, the Patagonia and Santa Rita ranges, a vintage luggage tag, and a couple of slogan tees that only make sense if you’ve landed here. Buy buttons will go live once checkout is connected.",
        "lede_es": "Diseños inspirados en el campo: la pista 04/22, las sierras de Patagonia y Santa Rita, una etiqueta vintage de equipaje y un par de camisetas con frases que solo tienen sentido si ha aterrizado aquí. Los botones de compra se activarán cuando esté conectado el pago.",
        "products": PRODUCTS_2026,
    },
    # Add the 2027 Collection here (drop=date(2027, 1, 1), products=[...]) when that lineup is ready.
]

STORE_SUPPLIES = [
    {"icon": "map",
     "name": "Charts", "name_es": "Cartas",
     "desc": "Sectional charts and other current paper charts for the field and the surrounding airspace.",
     "desc_es": "Cartas seccionales y otras cartas actuales en papel para el campo y el espacio aéreo de la zona."},
    {"icon": "compass",
     "name": "Plotters &amp; E6Bs", "name_es": "Plotters y E6B",
     "desc": "Plotters and E6B flight computers for planning and training.",
     "desc_es": "Plotters y computadoras de vuelo E6B para planificación e instrucción."},
    {"icon": "book",
     "name": "Logbooks", "name_es": "Bitácoras",
     "desc": "Pilot and aircraft logbooks for students and certificated pilots.",
     "desc_es": "Bitácoras de piloto y de aeronave para estudiantes y pilotos certificados."},
    {"icon": "headset",
     "name": "Headsets &amp; accessories", "name_es": "Audífonos y accesorios",
     "desc": "Headsets and small cockpit accessories when we have them in stock.",
     "desc_es": "Audífonos y accesorios pequeños de cabina cuando hay existencia."},
]
