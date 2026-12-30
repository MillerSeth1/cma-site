/* Private staff merch request: pickers, CMA-cost cart, submit. */
(function () {
  var ALLOWANCE = 20000;
  var GATE_KEY = "cma-staff-gate";
  var unlockedCode = "";
  var unlockedName = "";
  function money(cents) {
    var n = Math.abs(cents | 0);
    return (cents < 0 ? "-$" : "$") + Math.floor(n / 100) + "." + String(n % 100).padStart(2, "0");
  }
  var OWNER = false;
  var YEAR = String(new Date().getFullYear());
  var USED = 0;
  function ownerDisplayName(n) {
    var key = String(n || "").trim().toLowerCase();
    if (key === "seth") return "Seth";
    if (key === "gisela") return "Gisela";
    return "";
  }
  function isOwnerName(n) { return !!ownerDisplayName(n); }
  function warnText(overCents) {
    return "Your selections are " + money(overCents) + " over your remaining " + YEAR + " allowance of " + money(ALLOWANCE) + ". Please adjust your items to " + money(ALLOWANCE) + " or less to submit.";
  }
  function allowanceUrl(root) {
    return String(root.getAttribute("data-endpoint") || "").replace(/\/contact\/?$/, "/staff-allowance");
  }
  // Ask the relay how much of this person's yearly allowance is left.
  function loadAllowance(done) {
    var root = document.getElementById("staff-merch");
    if (!root || !unlockedName || !unlockedCode) { if (done) done(); return; }
    if (isOwnerName(unlockedName)) { OWNER = true; if (done) done(); return; }
    fetch(allowanceUrl(root), {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ staffName: unlockedName, staffCode: unlockedCode })
    }).then(function (res) { return res.ok ? res.json() : null; }).then(function (d) {
      if (d && d.ok) {
        if (d.owner) { OWNER = true; }
        else {
          OWNER = false;
          if (d.year) YEAR = String(d.year);
          USED = d.usedCents | 0;
          ALLOWANCE = Math.max(0, d.remainingCents | 0);
        }
      }
    }).catch(function () {}).then(function () { if (done) done(); });
  }

  function b64(s) {
    var bin = atob(s);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function vault() {
    var el = document.getElementById("staff-vault");
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  function applyAllowanceLabels() {
    var root = document.getElementById("staff-merch");
    if (!root) return;
    var hero = document.querySelector(".staff-hero:not(.staff-gate-hero)");
    if (OWNER) {
      root.querySelectorAll(".of").forEach(function (el) {
        var count = el.querySelector("[data-staff-count]");
        el.textContent = "Owner order · no allowance · ";
        if (count) el.appendChild(count);
      });
      if (hero) {
        var h1 = hero.querySelector("h1"); if (h1) h1.textContent = "Owner merch order.";
        var lede = hero.querySelector(".lede"); if (lede) lede.textContent = "Owner order with no allowance limit. Pick any design, size, and color, then send the list.";
        var note = hero.querySelector(".staff-allowance"); if (note) note.textContent = "Prices are Printful’s cost, not the store price.";
      }
      return;
    }
    root.querySelectorAll(".of").forEach(function (el) {
      var node = el.firstChild;
      if (node && node.nodeType === 3) node.nodeValue = "of " + money(ALLOWANCE) + " left for " + YEAR + " · ";
    });
    if (hero && USED > 0) {
      var n2 = hero.querySelector(".staff-allowance");
      if (n2) n2.textContent = "Prices are Printful’s base cost, not the store price. You have " + money(ALLOWANCE) + " left for " + YEAR + " (" + money(USED) + " already used). A request has to total " + money(ALLOWANCE) + " or less before it can be sent.";
    }
  }

  function openPage(html) {
    var app = document.getElementById("staff-app");
    var gate = document.getElementById("staff-gate-section");
    var hero = document.querySelector(".staff-gate-hero");
    if (!app) return;
    app.innerHTML = html;
    app.hidden = false;
    if (gate) gate.hidden = true;
    if (hero) hero.hidden = true;
    startMerch();
    applyAllowanceLabels();
    loadAllowance(function () {
      applyAllowanceLabels();
      var again = document.getElementById("staff-merch");
      if (again) again.dispatchEvent(new Event("cma-allowance"));
    });
  }

  function normName(n) {
    return (n || "").trim().replace(/\s+/g, " ").toLowerCase();
  }

  async function deriveKek(secret, salt, iterations) {
    var material = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), "PBKDF2", false, ["deriveKey"]);
    return crypto.subtle.deriveKey(
      { name: "PBKDF2", salt: salt, iterations: iterations, hash: "SHA-256" },
      material, { name: "AES-GCM", length: 256 }, false, ["decrypt"]
    );
  }

  // Vault v2: the catalog is sealed with a random content key, and that key is wrapped once per staff name + code pair.
  async function decrypt(name, code) {
    var data = vault();
    if (!data || !data.wraps) throw new Error("missing");
    var secret = normName(name) + "|" + (code || "").trim();
    var contentKey = null;
    for (var i = 0; i < data.wraps.length && !contentKey; i++) {
      var w = data.wraps[i];
      try {
        var kek = await deriveKek(secret, b64(w.salt), data.iterations);
        var raw = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(w.iv) }, kek, b64(w.key));
        contentKey = await crypto.subtle.importKey("raw", raw, { name: "AES-GCM" }, false, ["decrypt"]);
      } catch (e) { contentKey = null; }
    }
    if (!contentKey) throw new Error("no match");
    var plain = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(data.iv) }, contentKey, b64(data.ciphertext));
    return new TextDecoder().decode(plain);
  }

  function gateStatus(msg) {
    var el = document.getElementById("staff-gate-status");
    if (el) el.textContent = msg || "";
  }

  async function tryCode(name, code, remember) {
    var cleanName = (name || "").trim();
    var clean = (code || "").trim();
    if (!cleanName || !clean) return;
    var btn = document.getElementById("staff-gate-submit");
    if (btn) btn.disabled = true;
    gateStatus("Checking…");
    try {
      var html = await decrypt(cleanName, clean);
      if (remember) {
        try { sessionStorage.setItem(GATE_KEY, JSON.stringify({ n: cleanName, c: clean })); } catch (e) {}
      }
      unlockedName = cleanName;
      unlockedCode = clean;
      openPage(html);
    } catch (e) {
      try { sessionStorage.removeItem(GATE_KEY); } catch (err) {}
      await new Promise(function (resolve) { setTimeout(resolve, 700); });
      gateStatus("That name and code don't match.");
      if (btn) btn.disabled = false;
    }
  }

  var gate = document.getElementById("staff-gate");
  if (gate) {
    gate.addEventListener("submit", function (e) {
      e.preventDefault();
      var nameInput = document.getElementById("staff-name-gate");
      var input = document.getElementById("staff-code");
      tryCode(nameInput ? nameInput.value : "", input ? input.value : "", true);
    });
    try {
      var saved = JSON.parse(sessionStorage.getItem(GATE_KEY) || "null");
      if (saved && saved.n && saved.c) tryCode(saved.n, saved.c, false);
    } catch (e) {}
  }


  function startMerch() {
  var root = document.getElementById("staff-merch");
  if (!root) return;
  ALLOWANCE = parseInt(root.getAttribute("data-allowance") || "20000", 10) || 20000;

  var lines = [];
  var bar = document.getElementById("staff-summary");
  var dialog = document.getElementById("staff-review");
  var form = document.getElementById("staff-merch-form");
  var statusEl = document.getElementById("staff-form-status");
  var confirmEl = document.getElementById("staff-confirm");
  var STORE_KEY = "cma-staff-merch-v1";

  function parseData(card) {
    var el = card.querySelector("script.product-data");
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  function showImage(card, src, alt) {
    var btn = card.querySelector(".zoom-media");
    var img = card.querySelector(".media img");
    var picture = card.querySelector(".media picture");
    if (btn) {
      btn.setAttribute("data-full", src.full);
      btn.setAttribute("data-alt", alt || "");
    }
    if (img) {
      img.src = src.full;
      img.srcset = src.jpg || "";
      img.sizes = src.sizes || "";
      img.alt = alt || "";
    }
    if (picture) {
      picture.querySelectorAll("source").forEach(function (s) {
        var type = s.getAttribute("type") || "";
        if (type.indexOf("avif") !== -1) s.setAttribute("srcset", src.avif || "");
        else if (type.indexOf("webp") !== -1) s.setAttribute("srcset", src.webp || "");
        if (src.sizes) s.setAttribute("sizes", src.sizes);
      });
    }
  }

  function renderThumbs(card, color) {
    var box = card.querySelector(".media-thumbs");
    if (!box) return;
    box.innerHTML = "";
    var views = (color && color.views) || [];
    box.hidden = views.length < 2;
    views.forEach(function (v, i) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "thumb" + (i === 0 ? " is-active" : "");
      b.setAttribute("aria-label", v.label);
      b.setAttribute("aria-pressed", i === 0 ? "true" : "false");
      var im = document.createElement("img");
      im.src = (v.jpg || v.full || "").split(",")[0].trim().split(" ")[0];
      im.alt = "";
      im.loading = "lazy";
      im.width = 96;
      im.height = 96;
      var cap = document.createElement("span");
      cap.textContent = v.label;
      b.appendChild(im);
      b.appendChild(cap);
      b.addEventListener("click", function () {
        box.querySelectorAll(".thumb").forEach(function (t) {
          var on = t === b;
          t.classList.toggle("is-active", on);
          t.setAttribute("aria-pressed", on ? "true" : "false");
        });
        showImage(card, v, v.alt);
      });
      box.appendChild(b);
    });
  }

  function selectedStyle(data, card) {
    if (!data || data.simple || !data.styles) return null;
    var sel = card.querySelector("[data-opt=style]");
    var id = sel ? sel.value : data.defaultStyle;
    return data.styles[id] || null;
  }

  function unitCents(style, size, colorId) {
    if (!style) return null;
    var table = (style.costByColor && style.costByColor[colorId]) || style.costCents;
    if (!table) return null;
    var key = size || "";
    if (table[key] != null) return table[key];
    if (table[""] != null) return table[""];
    return null;
  }

  function fillSelect(sel, items, selected) {
    if (!sel) return;
    sel.innerHTML = "";
    items.forEach(function (item) {
      var o = document.createElement("option");
      o.value = item.id;
      o.textContent = item.label;
      if (item.id === selected) o.selected = true;
      sel.appendChild(o);
    });
  }

  function applyCard(card, data, styleId, colorId) {
    var style = data.styles[styleId];
    if (!style) return;
    var color = style.colors.filter(function (c) { return c.id === colorId; })[0] || style.colors[0];
    if (!color) return;
    var sizeSel = card.querySelector("[data-opt=size]");
    var size = sizeSel ? sizeSel.value : "";
    var cents = unitCents(style, size, color.id);
    var priceEl = card.querySelector("[data-price]");
    if (priceEl && cents != null) priceEl.textContent = money(cents);
    var flag = card.querySelector("[data-cost-flag]");
    if (flag) flag.hidden = style.costKind !== "retail_placeholder";
    var brow = card.querySelector(".eyebrow");
    if (brow && !card.hasAttribute("data-no-eyebrow")) {
      var parts = data.hideColor ? [style.label] : [style.label, color.label];
      if (data.note) parts.push(data.note);
      brow.textContent = parts.join(" · ");
    }
    showImage(card, color, color.alt);
    renderThumbs(card, color);
    card.setAttribute("data-style", styleId);
    card.setAttribute("data-color", color.id);
  }

  function bindCard(card) {
    var data = parseData(card);
    if (!data || data.simple || !data.styles) return;
    var styleSel = card.querySelector("[data-opt=style]");
    var colorSel = card.querySelector("[data-opt=color]");
    var sizeSel = card.querySelector("[data-opt=size]");
    var styleId = data.defaultStyle;
    var colorId = data.defaultColor;

    // Sizes follow the chosen color: Printful does not stock every size in every color.
    function refreshSizes() {
      var style = data.styles[styleId];
      if (!sizeSel || !style) return;
      var color = style.colors.filter(function (c) { return c.id === colorId; })[0] || style.colors[0];
      var sizes = (color && color.sizes && color.sizes.length) ? color.sizes : (style.sizes || []);
      if (!sizes.length) return;
      var cur = sizeSel.value;
      var want = sizes.indexOf(cur) >= 0 ? cur
        : (sizes.indexOf("M") >= 0 ? "M" : sizes[Math.min(1, sizes.length - 1)]);
      var labels = style.sizeLabels || {};
      fillSelect(sizeSel, sizes.map(function (s) { return { id: s, label: labels[s] || s }; }), want);
      if (sizeSel.parentNode) {
        var longest = 0;
        sizes.forEach(function (s) { longest = Math.max(longest, (labels[s] || s).length); });
        sizeSel.parentNode.classList.toggle("opt-wide", longest > 14);
      }
    }
    function onStyle() {
      styleId = styleSel.value;
      var style = data.styles[styleId];
      var keep = style.colors.some(function (c) { return c.id === colorId; });
      colorId = keep ? colorId : style.colors[0].id;
      fillSelect(colorSel, style.colors, colorId);
      refreshSizes();
      applyCard(card, data, styleId, colorId);
    }
    function onColor() {
      colorId = colorSel.value;
      refreshSizes();
      applyCard(card, data, styleId, colorId);
    }
    if (styleSel) styleSel.addEventListener("change", onStyle);
    if (colorSel) colorSel.addEventListener("change", onColor);
    if (sizeSel) sizeSel.addEventListener("change", function () { applyCard(card, data, styleId, colorId); });
    refreshSizes();
    applyCard(card, data, styleId, colorId);
  }

  function selection(card) {
    var data = parseData(card);
    if (!data) return null;
    var nameEl = card.querySelector("h3");
    var name = (data.name || (nameEl ? nameEl.textContent : "") || "").trim();
    if (data.simple) {
      var cents = data.costCents && data.costCents[""];
      if (cents == null) return null;
      return {
        productId: data.id,
        name: name,
        styleId: data.id,
        styleLabel: "",
        colorId: "",
        colorLabel: "",
        size: "",
        sizeLabel: "",
        unitCents: cents,
        kind: data.costKind || "printful_base"
      };
    }
    var styleSel = card.querySelector("[data-opt=style]");
    var colorSel = card.querySelector("[data-opt=color]");
    var sizeSel = card.querySelector("[data-opt=size]");
    var styleId = styleSel ? styleSel.value : data.defaultStyle;
    var style = data.styles[styleId];
    if (!style) return null;
    var colorId = colorSel ? colorSel.value : data.defaultColor;
    var color = style.colors.filter(function (c) { return c.id === colorId; })[0] || style.colors[0];
    var size = sizeSel ? sizeSel.value : "";
    var cents = unitCents(style, size, color ? color.id : "");
    if (cents == null || !color) return null;
    var sizeLabel = "";
    if (sizeSel && sizeSel.selectedOptions[0]) sizeLabel = sizeSel.selectedOptions[0].textContent;
    var styleLabel = styleSel && styleSel.selectedOptions[0] ? styleSel.selectedOptions[0].textContent : style.label;
    if (!styleSel) styleLabel = style.label || "";
    return {
      productId: data.id,
      name: name,
      styleId: styleId,
      styleLabel: styleLabel || "",
      colorId: color.id,
      colorLabel: data.hideColor ? "" : (color.label || ""),
      size: size,
      sizeLabel: sizeLabel || size,
      unitCents: cents,
      kind: style.costKind || "printful_base",
      staffFile: color.staffFile || "",
      pfProduct: (color.pf && color.pf.product) || "",
      pfBlank: (color.pf && color.pf.blank) || "",
      pfVariant: (color.pf && color.pf.variants && (color.pf.variants[size || ""] || "")) || "",
      pfFile: (color.pf && color.pf.file) || "",
      pfPlacement: (color.pf && color.pf.placement) || ""
    };
  }

  function lineKey(row) {
    return [row.productId, row.styleId, row.colorId, row.size].join("|");
  }

  function qtyOf(card) {
    var input = card.querySelector(".opt-qty");
    var n = input ? parseInt(input.value, 10) : 1;
    if (!n || n < 1) n = 1;
    if (n > 20) n = 20;
    return n;
  }

  function save() {
    try { sessionStorage.setItem(STORE_KEY, JSON.stringify(lines)); } catch (e) {}
  }

  function load() {
    try {
      var raw = sessionStorage.getItem(STORE_KEY);
      if (!raw) return;
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return;
      lines = parsed.filter(function (row) {
        return row && row.name && row.unitCents > 0 && row.qty > 0;
      });
    } catch (e) { lines = []; }
  }

  function totalCents() {
    return lines.reduce(function (sum, row) { return sum + row.unitCents * row.qty; }, 0);
  }

  function lineTitle(row) {
    var bits = [row.name];
    if (row.styleLabel) bits.push(row.styleLabel);
    if (row.colorLabel) bits.push(row.colorLabel);
    if (row.sizeLabel) bits.push(row.sizeLabel);
    return bits.join(" — ");
  }

  function setStatus(msg, kind) {
    if (!statusEl) return;
    statusEl.textContent = msg;
    statusEl.classList.toggle("is-ok", kind === "ok");
    statusEl.classList.toggle("is-err", kind === "err");
  }

  function render() {
    var total = totalCents();
    var count = lines.reduce(function (n, row) { return n + row.qty; }, 0);
    var over = !OWNER && total > ALLOWANCE;
    root.querySelectorAll("[data-staff-count]").forEach(function (el) {
      el.textContent = count === 1 ? "1 item" : count + " items";
    });
    root.querySelectorAll("[data-staff-total]").forEach(function (el) {
      el.textContent = money(total);
    });
    root.querySelectorAll("[data-staff-remain]").forEach(function (el) {
      var left = ALLOWANCE - total;
      if (OWNER) { el.textContent = ""; return; }
      el.textContent = left >= 0 ? money(left) + " left" : money(total - ALLOWANCE) + " over";
    });
    root.classList.toggle("is-over", over);
    if (bar) bar.classList.toggle("is-over", over);
    root.querySelectorAll("[data-staff-warn]").forEach(function (el) {
      el.hidden = !over;
      el.textContent = over ? warnText(total - ALLOWANCE) : "";
    });
    var submitBtn = document.getElementById("staff-submit");
    if (submitBtn && submitBtn.textContent !== "Sending…") {
      submitBtn.disabled = over;
    }

    var list = document.getElementById("staff-lines");
    if (list) {
      list.innerHTML = "";
      if (!lines.length) {
        var empty = document.createElement("li");
        empty.className = "staff-empty";
        empty.textContent = "Nothing added yet. Choose a size and color, then add it.";
        list.appendChild(empty);
      }
      lines.forEach(function (row, index) {
        var li = document.createElement("li");
        li.className = "staff-line";
        var main = document.createElement("div");
        main.className = "staff-line-main";
        var title = document.createElement("p");
        title.className = "staff-line-title";
        title.textContent = lineTitle(row);
        var meta = document.createElement("p");
        meta.className = "staff-line-meta";
        var retail = row.kind === "retail_placeholder" ? " · retail price, not wholesale" : "";
        meta.textContent = money(row.unitCents) + " each · " + money(row.unitCents * row.qty) + retail;
        main.appendChild(title);
        main.appendChild(meta);
        var controls = document.createElement("div");
        controls.className = "staff-line-controls";
        var qty = document.createElement("input");
        qty.type = "number";
        qty.min = "1";
        qty.max = "20";
        qty.inputMode = "numeric";
        qty.value = String(row.qty);
        qty.setAttribute("aria-label", "Quantity for " + lineTitle(row));
        qty.addEventListener("change", function () {
          var n = parseInt(qty.value, 10);
          if (!n || n < 1) n = 1;
          if (n > 20) n = 20;
          qty.value = String(n);
          lines[index].qty = n;
          save();
          render();
        });
        var remove = document.createElement("button");
        remove.type = "button";
        remove.className = "staff-remove";
        remove.textContent = "Remove";
        remove.addEventListener("click", function () {
          lines.splice(index, 1);
          save();
          render();
        });
        controls.appendChild(qty);
        controls.appendChild(remove);
        li.appendChild(main);
        li.appendChild(controls);
        list.appendChild(li);
      });
    }
    save();
  }

  function addFrom(card, button) {
    var row = selection(card);
    if (!row) return;
    row.qty = qtyOf(card);
    var key = lineKey(row);
    var existing = lines.filter(function (line) { return lineKey(line) === key; })[0];
    if (existing) {
      existing.qty = Math.min(20, existing.qty + row.qty);
    } else {
      lines.push(row);
    }
    render();
    if (button) {
      var prev = button.textContent;
      button.textContent = "Added";
      window.setTimeout(function () { button.textContent = prev; }, 900);
    }
  }

  document.querySelectorAll(".product-card").forEach(function (card) {
    bindCard(card);
    var btn = card.querySelector(".staff-add-btn");
    if (!btn) return;
    btn.addEventListener("click", function () { addFrom(card, btn); });
  });

  function openReview() {
    if (!dialog) return;
    if (typeof dialog.showModal === "function") dialog.showModal();
    else dialog.setAttribute("open", "");
    var name = document.getElementById("staff-name");
    if (name) name.focus();
  }
  function closeReview() {
    if (!dialog) return;
    if (typeof dialog.close === "function" && dialog.open) dialog.close();
    else dialog.removeAttribute("open");
  }
  root.querySelectorAll("[data-staff-review]").forEach(function (btn) {
    btn.addEventListener("click", openReview);
  });
  root.querySelectorAll("[data-staff-close]").forEach(function (btn) {
    btn.addEventListener("click", closeReview);
  });
  if (dialog) {
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) closeReview();
    });
  }

  function val(id) {
    var el = document.getElementById(id);
    return el ? (el.value || "").trim() : "";
  }

  function requestText(name, notes) {
    var total = totalCents();
    var subject = "Staff merch request - " + name;
    var out = [
      subject,
      "To: " + (root.getAttribute("data-to") || "seth.miller@coppermountainair.com"),
      "Staff member: " + name,
      "Total CMA cost: " + money(total),
      "",
      "Items:"
    ];
    lines.forEach(function (row, i) {
      var retail = row.kind === "retail_placeholder" ? " [RETAIL PLACEHOLDER, not Printful wholesale]" : "";
      out.push(
        (i + 1) + ". " + lineTitle(row) +
        " — qty " + row.qty +
        " — " + money(row.unitCents) + " each" +
        " — line " + money(row.unitCents * row.qty) +
        retail
      );
      if (row.staffFile) out.push("   STAFF version - Printful file ID " + row.staffFile);
      if (row.pfFile) {
        out.push("   Printful product " + row.pfProduct +
          (row.pfVariant ? ", variant " + row.pfVariant : "") +
          " · file ID " + row.pfFile + (row.pfPlacement ? " (" + row.pfPlacement + ")" : ""));
      } else {
        out.push("   Printful file ID: not on file");
      }
    });
    out.push("");
    out.push("Notes:");
    out.push(notes || "(none)");
    return { subject: subject, body: out.join("\n"), total: total };
  }

  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var name = val("staff-name");
      var notes = val("staff-notes");
      if (!lines.length) {
        setStatus("Add at least one item.", "err");
        return;
      }
      if (!OWNER && totalCents() > ALLOWANCE) return;
      if (val("staff-honey")) {
        showConfirm(name);
        return;
      }
      var built = requestText(name, notes);
      var btn = document.getElementById("staff-submit");
      var orig = btn ? btn.textContent : "";
      if (btn) { btn.disabled = true; btn.textContent = "Sending…"; }
      setStatus("Sending your request…", "");
      var payload = {
        name: name,
        phone: "",
        company: "Copper Mountain Air",
        topic: built.subject,
        message: built.body,
        _honey: val("staff-honey"),
        staffCode: unlockedCode,
        staffName: unlockedName
      };
      var email = val("staff-email");
      if (email) payload.email = email;
      fetch(root.getAttribute("data-endpoint"), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(payload)
      }).then(function (res) {
        return res.json().then(function (data) { return { ok: res.ok, data: data }; }).catch(function () { return { ok: res.ok, data: null }; });
      }).then(function (r) {
        if (r.ok && r.data && r.data.ok) {
          if (!OWNER && typeof r.data.remainingCents === "number") ALLOWANCE = Math.max(0, r.data.remainingCents);
          showConfirm(name);
        } else if (r.data && r.data.error) {
          setStatus(r.data.error, "err");
          if (typeof r.data.remainingCents === "number" && !OWNER) { ALLOWANCE = Math.max(0, r.data.remainingCents); render(); applyAllowanceLabels(); }
        } else {
          setStatus("Sorry, we couldn't send your request just now. Please email " + (root.getAttribute("data-to") || "seth.miller@coppermountainair.com") + " directly.", "err");
        }
      }).catch(function () {
        setStatus("Sorry, we couldn't send your request just now. Please email " + (root.getAttribute("data-to") || "seth.miller@coppermountainair.com") + " directly.", "err");
      }).finally(function () {
        if (!btn) return;
        btn.textContent = orig;
        btn.disabled = !OWNER && totalCents() > ALLOWANCE;
      });
    });
  }

  function showConfirm(name) {
    lines = [];
    try { sessionStorage.removeItem(STORE_KEY); } catch (e) {}
    render();
    if (form) form.hidden = true;
    if (confirmEl) {
      confirmEl.hidden = false;
      confirmEl.querySelector("[data-confirm-name]").textContent = name;
    }
    closeReview();
    if (confirmEl) confirmEl.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  load();
  render();
  root.addEventListener("cma-allowance", render);
  // Owner logins are not in the staff dropdown. Add the unlocked owner name so the request can say that name.
  if (isOwnerName(unlockedName)) {
    var ownerName = ownerDisplayName(unlockedName);
    var sel = document.getElementById("staff-name");
    if (sel && sel.tagName === "SELECT" && ownerName && !sel.querySelector('option[value="' + ownerName + '"]')) {
      var o = document.createElement("option"); o.value = ownerName; o.textContent = ownerName; sel.appendChild(o);
    }
  }
  }
})();
