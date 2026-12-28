#!/usr/bin/env python3
"""Refresh CMA store mockups from the live Printful Quick Store.

Pulls each public-store style/color from https://coppermountainair.printful.me/,
keeps the straight upright front studio mockup, composites it onto the cream
#F1EDE4 canvas, and writes the catalog + all-combo assets the store page uses.
"""
from __future__ import annotations

import html
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import store_catalog as storecat  # noqa: E402

STORE_DIR = os.path.join(ROOT, "assets", "img", "store")
AC_DIR = os.path.join(STORE_DIR, "ac")
CACHE_DIR = os.environ.get("CMA_PF_CACHE", "/tmp/cma-printful-cache")
CREAM = (241, 237, 228)
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
WIDTHS = [640, 1024]
MAX_BYTES = 300 * 1024
WORKERS = 10

# Catalog color ids whose Printful variant name differs from the store label.
COLOR_ALIASES = {
    "vintage-black": ["Black", "Vintage Black"],
    "bone": ["Natural", "Bone"],
    "asphalt": ["Charcoal", "Asphalt"],
    "ivory": ["Natural", "Ivory", "White"],
    "olive": ["Military Green", "Olive"],
    "navy-white": ["Navy", "Navy/White", "Navy / White"],
    "heather": ["Sport Grey", "Cool Heather", "Heather Grey", "Athletic Heather"],
    "sport-grey": ["Sport Grey", "Heather Grey"],
    "athletic-heather": ["Athletic Heather", "Heather Grey"],
    "dark-heather": ["Dark Heather", "Dark Grey Heather"],
    "dark-heather-gray": ["Dark Heather Gray", "Dark Heather Grey"],
    "forest-green": ["Forest Green", "Heather Forest", "Forest"],
    "forest": ["Forest", "Forest Green"],
    "royal": ["Royal", "True Royal", "Royal Blue"],
    "dark-grey-heather": ["Dark Grey Heather"],
    "heather-forest": ["Heather Forest"],
    "kelly": ["Kelly", "Kelly Green"],
    "heather-columbia-blue": ["Heather Columbia Blue"],
    "heather-dust": ["Heather Dust"],
    "heather-blue-lagoon": ["Heather Blue Lagoon"],
    "heather-stone": ["Heather Stone"],
    "heather-deep-teal": ["Heather Deep Teal"],
    "heather-true-royal": ["Heather True Royal"],
    "heather-navy": ["Heather Navy"],
    "heather-red": ["Heather Red"],
    "heather-mauve": ["Heather Mauve"],
    "light-violet": ["Light Violet"],
    "vintage-white": ["Vintage White"],
    "black-white": ["Black/White", "Black / White", "Black"],
    "heather-grey-white": ["Heather Grey/White", "Heather/White", "Heather Grey"],
    "black-natural": ["Black/Natural", "Black / Natural"],
    "navy-natural": ["Navy/Natural", "Navy / Natural"],
    "red-natural": ["Red/Natural", "Red / Natural"],
    "dark-green-natural": ["Dark Green/Natural", "Dark Green / Natural"],
}


def log(msg):
    print(msg, flush=True)


def fetch(url, dest=None, referer=None, retries=4):
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = resp.read()
            if dest:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(data)
            return data
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"fetch failed {url}: {last}")


def load_product(url):
    slug = url.rstrip("/").split("/")[-1]
    cache = os.path.join(CACHE_DIR, "products", slug + ".json")
    refresh = os.environ.get("CMA_PF_REFRESH", "") == "1"
    if os.path.exists(cache) and not refresh:
        with open(cache, encoding="utf-8") as fh:
            return json.load(fh)
    raw = fetch(url).decode("utf-8", "replace")
    match = re.search(r'data-page="([^"]+)"', raw)
    if not match:
        raise RuntimeError(f"no Inertia payload on {url}")
    page = json.loads(html.unescape(match.group(1)))
    product = page["props"]["product"]
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        json.dump(product, fh)
    return product


def norm_color(name):
    if not name:
        return ""
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def pick_variant(product, wanted_names):
    variants = product.get("productVariants") or []
    if not variants:
        raise RuntimeError(f"no variants on {product.get('slug')}")
    colors = []
    for variant in variants:
        color = variant.get("color")
        if color not in colors:
            colors.append(color)
    if len([c for c in colors if c]) <= 1:
        chosen_color = colors[0]
    else:
        wanted = [norm_color(n) for n in wanted_names if n]
        chosen_color = None
        by_norm = {norm_color(c): c for c in colors if c}
        for name in wanted:
            if name in by_norm:
                chosen_color = by_norm[name]
                break
        if chosen_color is None:
            for name in wanted:
                for nc, original in by_norm.items():
                    if name and (name in nc or nc in name):
                        chosen_color = original
                        break
                if chosen_color:
                    break
        if chosen_color is None:
            raise RuntimeError(
                f"color {wanted_names} not in {product.get('slug')} colors={colors}"
            )
    sized = [v for v in variants if v.get("color") == chosen_color]
    # Prefer a size that already has both front and back mockups. Printful
    # sometimes publishes the blank back first, and a one-mockup size would
    # otherwise win just because it is M or L.
    preferred = []
    for size in ("M", "L", "S", "XL", "One size", "XS"):
        preferred.extend(v for v in sized if v.get("size") == size)
    preferred.extend(v for v in sized if v not in preferred)
    for variant in preferred:
        if len(variant.get("mockups") or []) >= 2:
            return variant
    return preferred[0] if preferred else sized[0]


def as_rgba(im):
    im = ImageOps.exif_transpose(im)
    # Printful now ships many studio fronts as palette PNGs whose transparency
    # lives in the palette. Convert those to RGBA so the cream composite keeps
    # the cutout instead of filling the backdrop.
    if im.mode == "P":
        im = im.convert("RGBA")
    elif im.mode != "RGBA":
        im = im.convert("RGBA")
    return im


def _corner_flood(rgb, thresh):
    """Flood near-white studio corners. Returns a boolean background mask."""
    marked_img = rgb.copy()
    w, h = marked_img.size
    marked = False
    for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        r, g, b = marked_img.getpixel(corner)
        if r > 242 and g > 242 and b > 242:
            ImageDraw.floodfill(marked_img, corner, (255, 0, 255), thresh=thresh)
            marked = True
    if not marked:
        return None
    return np.all(np.array(marked_img) == (255, 0, 255), axis=2)


def _garment_median_luma(rgb_arr, background):
    garment = ~background
    if not garment.any():
        return 0.0
    rgb_f = rgb_arr.astype(np.float32)
    luma = 0.2126 * rgb_f[:, :, 0] + 0.7152 * rgb_f[:, :, 1] + 0.0722 * rgb_f[:, :, 2]
    return float(np.median(luma[garment]))


def _grow_studio_white(rgb_arr, background, floor=250, steps=16):
    """Grow the studio mask into the connected near-white halo around pale fabric.

    Printful's white backdrop is 255, but a band of 250-254 pixels often survives
    a tight floodfill and reads as a jagged white rim on the cream canvas. Those
    halo pixels touch the backdrop. Interior fabric highlights do not, so growing
    only through near-white pixels that touch the backdrop removes the rim
    without eating the garment.
    """
    near = rgb_arr.min(axis=2) >= floor
    mask = background.copy()
    for _ in range(steps):
        grown = (
            np.array(Image.fromarray(mask.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3)))
            > 0
        )
        added = grown & near & ~mask
        if not added.any():
            break
        mask |= added
    return mask


def knock_out_studio_backdrop(rgba):
    """Turn a near-white Printful studio backdrop into transparency."""
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] < 250:
        return rgba
    rgb = rgba.convert("RGB")
    # Tight floodfill first so we can tell a white garment from a colored one.
    tight = _corner_flood(rgb, 4)
    if tight is None:
        return rgba
    rgb_arr = np.array(rgb)
    median = _garment_median_luma(rgb_arr, tight)
    # White and natural fabric sits close to the studio white. A loose floodfill
    # crosses those pale sleeve and hood edges. Colored and mid-tone goods need
    # the looser threshold so the anti-aliased white halo comes off with the backdrop.
    if median >= 210:
        background = _grow_studio_white(rgb_arr, tight)
    else:
        loose = _corner_flood(rgb, 18)
        background = tight if loose is None else loose
    arr = np.array(rgba)
    arr[background, 3] = 0
    knocked = Image.fromarray(arr, "RGBA")
    # The floodfill mask is binary, so pale edges stair-step. A light feather
    # keeps the silhouette smooth on the cream canvas.
    feathered = knocked.getchannel("A").filter(ImageFilter.GaussianBlur(0.8))
    knocked.putalpha(feathered)
    return knocked


def garment_median_luma(rgba):
    arr = np.array(rgba)
    opaque = arr[:, :, 3] > 40
    if not opaque.any():
        return 0.0
    rgb = arr[:, :, :3].astype(np.float32)
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    return float(np.median(luma[opaque]))


def present_on_cream(rgba):
    """Composite onto cream, with a shadow and outline when the garment is near-white."""
    alpha = rgba.getchannel("A")
    light = garment_median_luma(rgba) >= 215
    canvas = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    shadow = Image.new("RGBA", rgba.size, (70, 58, 46, 0) if light else (90, 78, 64, 0))
    strength = 0.42 if light else 0.22
    blur = 14 if light else 8
    shadow.putalpha(alpha.point(lambda p: int(p * strength)).filter(ImageFilter.GaussianBlur(blur)))
    canvas.paste(shadow, (0, 10 if light else 6), shadow)
    if light:
        outline = ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(3)), alpha)
        edge = Image.new("RGBA", rgba.size, (120, 104, 86, 0))
        edge.putalpha(outline.point(lambda p: int(p * 0.42)))
        canvas = Image.alpha_composite(canvas, edge)
        boosted = ImageEnhance.Contrast(rgba.convert("RGB")).enhance(1.16)
        boosted = ImageEnhance.Brightness(boosted).enhance(0.97).convert("RGBA")
        boosted.putalpha(alpha)
        rgba = boosted
    canvas = Image.alpha_composite(canvas, rgba)
    bg = Image.new("RGBA", rgba.size, CREAM + (255,))
    return Image.alpha_composite(bg, canvas).convert("RGB")


def composite_cream(im):
    rgba = knock_out_studio_backdrop(as_rgba(im))
    return present_on_cream(rgba)


def alpha_mask(im):
    rgba = as_rgba(im)
    alpha = rgba.getchannel("A")
    if alpha.getextrema()[0] < 250:
        return alpha.point(lambda p: 255 if p > 20 else 0)
    im = rgba
    # White-backdrop studio shots: anything not near-white is garment.
    rgb = im.convert("RGB")
    extrema = ImageChops.difference(rgb, Image.new("RGB", rgb.size, (255, 255, 255))).convert("L")
    return extrema.point(lambda p: 255 if p > 12 else 0)


def mockup_metrics(im, mask):
    bbox = mask.getbbox()
    if not bbox:
        return None
    crop = im.crop(bbox)
    w, h = crop.size
    aspect = w / max(h, 1)
    chest = crop.crop((int(w * 0.18), int(h * 0.10), int(w * 0.82), int(h * 0.58)))
    chest_std = ImageStat.Stat(chest.convert("L")).stddev[0]
    return {"aspect": aspect, "chest_std": chest_std, "bbox": bbox}


def choose_best_index(candidates):
    """Pick the straight upright front studio mockup.

    Apparel usually leads with the designed front, but some listings now lead
    with a blank back. A small left-chest print can also score under a fixed
    detail floor, so a slightly squarer blank back must not win. Hats sometimes
    lead with a side or 3/4 shot; those views are wider than a straight front.
    """
    usable = [c for c in candidates if c["metrics"]]
    if not usable:
        return 0
    first = next((c for c in usable if c["idx"] == 0), usable[0])
    # Hat side and 3/4 shots are much wider than a straight front. Long-sleeve
    # fronts are wide too, around 1.38, because the sleeves stick out, so the
    # side-shot cutoff has to sit above that.
    if first["metrics"]["aspect"] > 1.55:
        designed = [c for c in usable if c["metrics"]["chest_std"] >= 12] or usable
        designed.sort(key=lambda c: (c["metrics"]["aspect"], -c["metrics"]["chest_std"]))
        return designed[0]["idx"]
    # A few listings lead with a blank back. Switch only when index 0 looks
    # under-printed and another front-like view is clearly more designed.
    # Hoodie and jacket backs can score slightly higher from collar and hood
    # texture, and side views are much narrower, so neither should win.
    frontish = [
        c for c in usable
        if c["idx"] != first["idx"] and 0.68 <= c["metrics"]["aspect"] <= 1.50
    ]
    if frontish and first["metrics"]["chest_std"] < 15:
        best = max(frontish, key=lambda c: (c["metrics"]["chest_std"], -c["idx"]))
        if best["metrics"]["chest_std"] >= first["metrics"]["chest_std"] + 2.0:
            return best["idx"]
    return first["idx"]


def download_mockup(url):
    name = url.rstrip("/").split("/")[-1]
    cache = os.path.join(CACHE_DIR, "mockups", name)
    refresh = os.environ.get("CMA_PF_REFRESH", "") == "1"
    if os.path.exists(cache) and os.path.getsize(cache) > 100 and not refresh:
        data = open(cache, "rb").read()
    else:
        data = fetch(url, dest=cache, referer="https://coppermountainair.printful.me/")
    return as_rgba(Image.open(io.BytesIO(data)))


def choose_mockup(variant):
    mockups = variant.get("mockups") or []
    if not mockups:
        raise RuntimeError(f"variant {variant.get('id')} has no mockups")
    if len(mockups) == 1:
        return composite_cream(download_mockup(mockups[0]["url"])), 0
    candidates = []
    raws = []
    for idx, mockup in enumerate(mockups):
        raw = download_mockup(mockup["url"])
        raws.append(raw)
        preview = composite_cream(raw)
        candidates.append({"idx": idx, "metrics": mockup_metrics(preview, alpha_mask(raw))})
    best_idx = choose_best_index(candidates)
    return composite_cream(raws[best_idx]), best_idx


def save_under(im, path, fmt, start_q, min_q):
    q = start_q
    while q >= min_q:
        im.info = {}
        if fmt == "JPEG":
            im.save(path, "JPEG", quality=q, optimize=True, progressive=True)
        elif fmt == "WEBP":
            im.save(path, "WEBP", quality=q, method=6)
        elif fmt == "AVIF":
            im.save(path, "AVIF", quality=q, speed=6)
        if os.path.getsize(path) <= MAX_BYTES:
            return q, os.path.getsize(path)
        q -= 4
    return q, os.path.getsize(path)


def write_catalog_slug(slug, im):
    rec = {"id": slug, "widths": [], "w": im.width, "h": im.height, "files": {}}
    for width in WIDTHS:
        height = round(im.height * width / im.width)
        resized = im.resize((width, height), Image.LANCZOS)
        resized.info = {}
        base = os.path.join(STORE_DIR, f"{slug}-{width}")
        rec["widths"].append(width)
        rec["files"][str(width)] = {}
        q, sz = save_under(resized, base + ".jpg", "JPEG", 78, 50)
        rec["files"][str(width)]["jpg"] = {"q": q, "bytes": sz}
        q, sz = save_under(resized, base + ".webp", "WEBP", 72, 45)
        rec["files"][str(width)]["webp"] = {"q": q, "bytes": sz}
        try:
            q, sz = save_under(resized, base + ".avif", "AVIF", 50, 30)
            rec["files"][str(width)]["avif"] = {"q": q, "bytes": sz}
        except Exception as exc:  # noqa: BLE001
            rec["files"][str(width)]["avif_error"] = str(exc)
    rec["w"] = WIDTHS[-1]
    rec["h"] = round(im.height * rec["w"] / im.width)
    return rec


def write_ac_jpeg(path, im):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resized = im.resize((640, 640), Image.LANCZOS)
    save_under(resized, path, "JPEG", 78, 50)


def catalog_color_images():
    """(product, style, color) -> catalog image slug for curated/existing colors."""
    mapping = {}
    products = list(storecat.PRODUCTS_2026)
    for item in products:
        pid = item["id"]
        if item.get("picker") == "apparel":
            for sid, data in item["styles"].items():
                for col in data["colors"]:
                    mapping[(pid, sid, col["id"])] = col["image"]
        else:
            kind = item.get("kind") or pid
            mapping[(pid, kind, item.get("default_color") or "")] = item["image"]
            mapping[(pid, kind, "")] = item["image"]
    # Women's long sleeves are injected by tools/build.py, not store_catalog.py.
    wls_colors = {
        "ridgeline": ["white"],
        "left-chest": ["navy", "black", "maroon", "forest-green", "red", "royal", "military-green"],
        "collegiate": ["navy"],
        "greetings": ["white"],
        "lousy": ["white"],
        "crosswind": ["navy"],
        "runway-0422": ["navy"],
        "sectional": ["white"],
        "topo": ["navy"],
        "luggage-tag-tee": ["white"],
        "line-crew": ["navy", "black", "maroon", "forest-green", "red", "royal", "military-green"],
    }
    for pid, colors in wls_colors.items():
        for cid in colors:
            mapping[(pid, "womens-long-sleeve", cid)] = f"wls-{pid}-{cid}"
    return mapping


def wanted_names(pid, sid, cid, pf_name):
    names = []
    if pf_name:
        names.append(pf_name)
    names.extend(COLOR_ALIASES.get(cid, []))
    label = storecat.COLOR_LABELS.get(cid)
    if label:
        names.append(label[0])
    if cid:
        names.append(cid.replace("-", " "))
        names.append(cid.replace("-", "/"))
    # de-dupe, keep order
    out = []
    seen = set()
    for name in names:
        key = norm_color(name)
        if key and key not in seen:
            seen.add(key)
            out.append(name)
    return out


def build_jobs():
    links = json.load(open(os.path.join(ROOT, "tools", "checkout_links.json")))
    allcombos = json.load(open(os.path.join(ROOT, "tools", "staff_allcombos.json")))
    catalog_images = catalog_color_images()
    pf_names = {}
    extra_images = {}
    existing_keys = set()
    for pid, styles in allcombos.items():
        for sid, spec in styles.items():
            for col in spec.get("colors", []):
                key = (pid, sid, col["id"])
                pf_names[key] = col.get("pfName")
                if col.get("existing"):
                    existing_keys.add(key)
                elif col.get("image"):
                    extra_images[key] = os.path.join(ROOT, col["image"])

    urls = {}
    for key, url in links.items():
        if key.startswith("_") or not url:
            continue
        pid, sid, cid, _size = key.split("|")
        urls.setdefault((pid, sid, cid), url)

    jobs = []
    missing = []
    for (pid, sid, cid), url in sorted(urls.items()):
        key = (pid, sid, cid)
        outputs = []
        if key in extra_images:
            outputs.append(("ac", extra_images[key]))
        slug = catalog_images.get(key) or catalog_images.get((pid, sid, ""))
        if slug:
            outputs.append(("catalog", slug))
        if not outputs:
            missing.append((pid, sid, cid, url))
            continue
        jobs.append(
            {
                "pid": pid,
                "sid": sid,
                "cid": cid,
                "url": url,
                "names": wanted_names(pid, sid, cid, pf_names.get(key)),
                "outputs": outputs,
            }
        )
    return jobs, missing


def process_job(job, products):
    product = products[job["url"]]
    variant = pick_variant(product, job["names"])
    image, mockup_idx = choose_mockup(variant)
    written = []
    for kind, target in job["outputs"]:
        if kind == "catalog":
            rec = write_catalog_slug(target, image)
            written.append(("catalog", target, rec, mockup_idx, variant.get("color")))
        else:
            write_ac_jpeg(target, image)
            written.append(("ac", target, None, mockup_idx, variant.get("color")))
    return written


def update_manifest(catalog_recs):
    path = os.path.join(STORE_DIR, "manifest.json")
    manifest = json.load(open(path, encoding="utf-8"))
    by_id = {item["id"]: item for item in manifest.get("items", [])}
    for rec in catalog_recs:
        by_id[rec["id"]] = rec
    manifest["items"] = [by_id[k] for k in sorted(by_id)]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1)
        fh.write("\n")


def main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    jobs, missing = build_jobs()
    log(f"jobs {len(jobs)} missing-output {len(missing)}")
    if missing:
        for row in missing[:30]:
            log(f"  no output mapping: {row}")

    urls = sorted({job["url"] for job in jobs})
    log(f"fetching {len(urls)} Printful product pages")
    products = {}
    errors = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futs = {pool.submit(load_product, url): url for url in urls}
        done = 0
        for fut in as_completed(futs):
            url = futs[fut]
            done += 1
            try:
                products[url] = fut.result()
            except Exception as exc:  # noqa: BLE001
                errors.append((url, str(exc)))
            if done % 40 == 0 or done == len(urls):
                log(f"  products {done}/{len(urls)}")
    if errors:
        for url, err in errors:
            log(f"PRODUCT ERROR {url}: {err}")
        raise SystemExit(1)

    catalog_recs = {}
    written_ac = 0
    written_cat = 0
    failures = []
    picks = []
    # Image writes are CPU-heavy; keep a modest pool.
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(process_job, job, products): job for job in jobs}
        done = 0
        for fut in as_completed(futs):
            job = futs[fut]
            done += 1
            try:
                written = fut.result()
                for kind, target, rec, idx, color in written:
                    picks.append(
                        {
                            "pid": job["pid"],
                            "sid": job["sid"],
                            "cid": job["cid"],
                            "url": job["url"],
                            "pfColor": color,
                            "mockup": idx,
                            "kind": kind,
                            "target": target,
                        }
                    )
                    if kind == "catalog":
                        catalog_recs[target] = rec
                        written_cat += 1
                    else:
                        written_ac += 1
            except Exception as exc:  # noqa: BLE001
                failures.append((job, str(exc)))
            if done % 50 == 0 or done == len(jobs):
                log(f"  rendered {done}/{len(jobs)}")

    if catalog_recs:
        update_manifest(list(catalog_recs.values()))

    report = {
        "jobs": len(jobs),
        "catalog_written": written_cat,
        "ac_written": written_ac,
        "failures": [
            {"pid": j["pid"], "sid": j["sid"], "cid": j["cid"], "url": j["url"], "error": err}
            for j, err in failures
        ],
        "missing_output": [
            {"pid": a, "sid": b, "cid": c, "url": d} for a, b, c, d in missing
        ],
        "picks": picks,
    }
    report_path = os.path.join(CACHE_DIR, "refresh_report.json")
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    log(f"catalog {written_cat} ac {written_ac} failures {len(failures)}")
    log(f"report {report_path}")
    if failures:
        for job, err in failures[:40]:
            log(f"FAIL {job['pid']}|{job['sid']}|{job['cid']}: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
