"""Check every store variant has a CMA cost and that sample totals use integer cents."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import staff_merch_costs as costs
import store_catalog as storecat


def all_items():
    items = list(storecat.featured_collection()["products"])
    for coll in storecat.past_collections():
        items.extend(coll["products"])
    return items


def variants(item):
    if item.get("picker") != "apparel":
        yield item["kind"], "", ""
        return
    for sid, data in item["styles"].items():
        key = costs.cost_key(item, sid)
        sizes = data.get("sizes") or item.get("sizes") or [""]
        if not sizes:
            sizes = [""]
        for col in data["colors"]:
            for sz in sizes:
                yield key, sz, col["id"]


def test_every_variant_priced():
    n = 0
    for item in all_items():
        for key, size, color in variants(item):
            got = costs.unit(key, size, color)
            assert isinstance(got["cents"], int) and got["cents"] > 0, (item["id"], key, size, color)
            n += 1
    assert n > 100, n
    print(f"priced {n} variants")


def test_known_bases():
    # Figures already written in store_catalog.py, confirmed on the public catalog.
    assert costs.unit("womens-tee", "M", "natural")["cents"] == 1783
    assert costs.unit("womens-hoodie", "M", "black")["cents"] == 3519
    assert costs.unit("youth-tee", "M", "white")["cents"] == 1363
    assert costs.unit("youth-hoodie", "M", "ivory")["cents"] == 2545
    assert costs.unit("jacket", "M", "navy")["cents"] == 2076
    assert costs.unit("tee", "M", "natural")["cents"] == 963
    assert costs.unit("tee", "2XL", "navy")["cents"] == 1163
    # Long-sleeve "natural" is Gildan 2400 Sand; navy costs more, and maroon 2XL drops.
    assert costs.unit("long-sleeve", "M", "natural")["cents"] == 1509
    assert costs.unit("long-sleeve", "M", "navy")["cents"] == 1795
    assert costs.unit("long-sleeve", "2XL", "navy")["cents"] == 1950
    assert costs.unit("long-sleeve", "2XL", "maroon")["cents"] == 1709
    assert costs.unit("womens-tee", "2XL", "black")["cents"] == 2031
    assert costs.unit("dad-hat", "", "spruce")["cents"] == 1494
    assert costs.unit("sticker", "", "")["cents"] == 250
    assert costs.unit("ornament-porcelain", "", "full-color")["cents"] == 634
    glass = costs.unit("ornament-glass", "", "full-color")
    assert glass["cents"] == 2200 and glass["kind"] == "retail_placeholder"


def test_cart_total_and_allowance():
    # 2 × natural tee M, 1 × navy long sleeve 2XL, 1 × dad hat.
    total = 963 * 2 + 1950 + 1494
    assert total == 5370
    assert costs.money(total) == "$53.70"
    # 6 × women's hoodie M is over the $200 allowance.
    over = 3519 * 6
    assert over == 21114
    assert over > costs.ALLOWANCE_CENTS
    assert costs.money(over) == "$211.14"
    assert costs.money(costs.ALLOWANCE_CENTS) == "$200.00"


if __name__ == "__main__":
    test_known_bases()
    test_cart_total_and_allowance()
    test_every_variant_priced()
    print("ok")
