"""CMA cost for the private staff merch request page.

Prices are Printful catalog variant base prices (the default technique on that
blank), in US cents. They were read on 2026-12-15 from the public catalog,
which answers without an API key:

    https://api.printful.com/products/{id}

The blank id is the printfulProductId on each Copper Mountain Air Quick Store
product (https://coppermountainair.printful.me). These base figures match the
ones already noted in store_catalog.py: Bella+Canvas 6110 size M $17.83,
AS Colour 4161 $35.19, Gildan 64000B $13.63, Comfort Colors 1467Y $25.45,
and SOL'S 32000 $20.76.

Not included, because the public catalog does not tie them to a specific CMA
design: shipping, tax, extra print placements, unlimited-color embroidery, and
3D puff.

The crystal-glass ornament (Quick Store printfulProductId 1729) is not in the
public catalog (HTTP 404). Its 2200 cents is the retail price already in
STORE_PRICES and on the Quick Store, flagged kind "retail_placeholder".
"""

from __future__ import annotations

ALLOWANCE_CENTS = 20000
FETCHED = "2026-12-15"
SOURCE = "https://api.printful.com/products/{id}"

# size -> cents. "" means the product has no size choice.
# by_color is keyed by the store catalog color id, not the Printful color name.
# Long-sleeve "natural" is Gildan 2400 Sand on the Quick Store.

_LS_SAND = {"S": 1509, "M": 1509, "L": 1509, "XL": 1509, "2XL": 1709}
_LS_RED = {"S": 1595, "M": 1595, "L": 1595, "XL": 1595, "2XL": 1709}
_LS_NAVY = {"S": 1795, "M": 1795, "L": 1795, "XL": 1795, "2XL": 1950}
_LS_MAROON = {"S": 1795, "M": 1795, "L": 1795, "XL": 1795, "2XL": 1709}

COSTS = {
    "tee": {
        "printful_id": 12,
        "blank": "Gildan 64000 Unisex Basic Softstyle T-Shirt",
        "kind": "printful_base",
        "sizes": {"S": 963, "M": 963, "L": 963, "XL": 963, "2XL": 1163},
    },
    "long-sleeve": {
        "printful_id": 57,
        "blank": "Gildan 2400 Unisex Long Sleeve Shirt",
        "kind": "printful_base",
        "sizes": _LS_SAND,
        "by_color": {
            "natural": _LS_SAND,       # Quick Store color is Sand
            "forest-green": _LS_SAND,
            "military-green": _LS_SAND,
            "red": _LS_RED,
            "royal": _LS_RED,
            "black": _LS_NAVY,
            "navy": _LS_NAVY,
            "maroon": _LS_MAROON,
        },
    },
    # Bella + Canvas 3501 (catalog 356): XS-XL $18.66, 2XL $20.66, every color, read 2026-12-15.
    # Printful base price includes the front print; left-chest prints are the front placement.
    "womens-long-sleeve": {
        "printful_id": 356,
        "blank": "Bella + Canvas 3501 Unisex Long Sleeve Tee (fitted)",
        "kind": "printful_base",
        "sizes": {"XS": 1866, "S": 1866, "M": 1866, "L": 1866, "XL": 1866, "2XL": 2066},
    },
    "hoodie": {
        "printful_id": 146,
        "blank": "Gildan 18500 Unisex Heavy Blend Hoodie",
        "kind": "printful_base",
        "sizes": {"S": 2263, "M": 2263, "L": 2263, "XL": 2263, "2XL": 2463},
    },
    "quarter-zip": {
        "printful_id": 1473,
        "blank": "Lane Seven LS14014 Unisex Premium Quarter Zip",
        "kind": "printful_base",
        "sizes": {"S": 2524, "M": 2524, "L": 2524, "XL": 2524, "2XL": 2724},
    },
    "jacket": {
        "printful_id": 661,
        "blank": "SOL'S 32000 Unisex Basic Windbreaker",
        "kind": "printful_base",
        "sizes": {"S": 2076, "M": 2076, "L": 2076, "XL": 2076, "2XL": 2276},
    },
    # Columbia Ascender 212483 (Printful catalog 790). Owner costs 2026-12-30:
    # S–XL $96.57, 2XL $98.57, 3XL $100.57, 4XL $102.57, plus $2.95 embroidery.
    "soft-shell": {
        "printful_id": 790,
        "blank": "Men's Columbia Soft Shell Jacket | Ascender 212483",
        "kind": "printful_base",
        "sizes": {"S": 9952, "M": 9952, "L": 9952, "XL": 9952, "2XL": 10152, "3XL": 10352, "4XL": 10552},
    },
    "polo": {
        "printful_id": 340,
        "blank": "Port Authority K500 Premium Polo",
        "kind": "printful_base",
        "sizes": {"S": 2076, "M": 2076, "L": 2076, "XL": 2076, "2XL": 2276},
    },
    "womens-polo": {
        "printful_id": 664,
        "blank": "Gildan 64800L Women's Pique Polo",
        "kind": "printful_base",
        "sizes": {"S": 1764, "M": 1764, "L": 1764, "XL": 1764, "2XL": 1964},
    },
    "womens-tee": {
        "printful_id": 1715,
        "blank": "Bella + Canvas 6110 Women's Heavyweight Tee",
        "kind": "printful_base",
        "sizes": {"XS": 1783, "S": 1783, "M": 1783, "L": 1783, "XL": 1783, "2XL": 2031, "3XL": 2278},
    },
    "womens-hoodie": {
        "printful_id": 1412,
        "blank": "AS Colour 4161 Women's Relax Hoodie",
        "kind": "printful_base",
        "sizes": {"XS": 3519, "S": 3519, "M": 3519, "L": 3519, "XL": 3519, "2XL": 3719},
    },
    "youth-tee": {
        "printful_id": 1725,
        "blank": "Gildan 64000B Kids Softstyle Tee",
        "kind": "printful_base",
        "sizes": {"XS": 1363, "S": 1363, "M": 1363, "L": 1363, "XL": 1363},
    },
    "youth-hoodie": {
        "printful_id": 1411,
        "blank": "Comfort Colors 1467Y Youth Hoodie",
        "kind": "printful_base",
        "sizes": {"XS": 2545, "S": 2545, "M": 2545, "L": 2545, "XL": 2545},
    },
    "dad-hat": {
        "printful_id": 206,
        "blank": "Yupoong 6245CM Classic Dad Hat",
        "kind": "printful_base",
        "sizes": {"": 1494},
    },
    "trucker": {
        "printful_id": 252,
        "blank": "Yupoong 6606 Retro Trucker Hat",
        "kind": "printful_base",
        "sizes": {"": 1356},
    },
    "structured": {
        "printful_id": 952,
        "blank": "Otto Cap 31-069 Structured Cap",
        "kind": "printful_base",
        "sizes": {"": 1256},
    },
    "sticker": {
        "printful_id": 358,
        "blank": "Kiss-Cut Stickers 4×4 in",
        "kind": "printful_base",
        "sizes": {"": 250},
    },
    "koozie": {
        "printful_id": 764,
        "blank": "Can Cooler, regular 12 oz",
        "kind": "printful_base",
        "sizes": {"": 349},
    },
    "ornament-porcelain": {
        "printful_id": 881,
        "blank": "Ceramic Ornament, circle 2.76 in",
        "kind": "printful_base",
        "sizes": {"": 634},
    },
    "ornament-glass": {
        "printful_id": 1729,
        "blank": "Crystal glass ornament, 3.5 in round",
        "kind": "retail_placeholder",
        "note": "Public catalog returns 404 for product 1729. $22.00 is the retail price in STORE_PRICES and on the Quick Store, not a wholesale cost.",
        "sizes": {"": 2200},
    },
}


def cost_key(item, style_id):
    """Blank key for a store product. Hats share one blank across designs."""
    if item.get("picker") != "apparel":
        return item.get("kind") or style_id
    return item.get("hat") or style_id


def unit(key, size, color):
    """Return {cents, kind, blank, printful_id} for one variant.

    Raises KeyError if this catalog variant has no recorded cost, so a new
    color or size cannot ship with a silent guessed price.
    """
    if key not in COSTS:
        raise KeyError(f"no CMA cost for {key!r}")
    spec = COSTS[key]
    size_key = size or ""
    table = spec["sizes"]
    if spec.get("by_color"):
        if color not in spec["by_color"]:
            raise KeyError(f"no CMA cost for {key} color {color!r}")
        table = spec["by_color"][color]
    if size_key not in table:
        raise KeyError(f"no CMA cost for {key} size {size_key!r} color {color!r}")
    return {
        "cents": table[size_key],
        "kind": spec["kind"],
        "blank": spec["blank"],
        "printful_id": spec["printful_id"],
        "note": spec.get("note") or "",
    }


def money(cents):
    sign = "-" if cents < 0 else ""
    n = abs(int(cents))
    return f"{sign}${n // 100}.{n % 100:02d}"
