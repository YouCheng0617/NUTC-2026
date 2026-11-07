/* 🕹️ 像素風格（全站共用）
 *
 * 每頁 <head> 在 i18n.js 後面載入。風格存在 localStorage 的 site_style（original / pixel），
 * 在首頁「網站設定」切換，切換後整頁重新整理。
 * 海兔遊戲（slug_game.html）另外分開：<html data-pixel-key="slug_style">，開關在遊戲右上角的「👾 像素」。
 *
 * 選了像素風格時：
 *   1. <html data-style="pixel"> 並載入 pixel.css（像素字型、粗框、硬邊陰影）
 *   2. 圖片換成像素版：images/xxx → images/pixel/xxx.webp（只換 PIXEL_IMAGES 清單裡有的）
 *      貼圖不換：原本的海兔貼圖維持原樣，另外有一包畫好的像素海兔（images/stickers/px*.svg），兩種都能用
 *      像素版用 _tools/gen_pixel_images.py 產生；新增圖片要重跑並更新清單
 *   3. 海兔、吉祥物這類大張 SVG：每個形狀改用小方塊重新排出來，外面再描一圈 1 格的外框
 *      （還是向量圖，所以清楚、不吃效能，原本的動畫照樣會動）
 *   4. 圓形 → 階梯狀的像素圓；其他圓角（膠囊形按鈕、卡片）→ 直角
 *   5. 柔和陰影改成硬邊陰影；發光、內陰影拿掉
 *   不處理：驗證碼（#captcha-container）和加了 data-no-pixel 的區塊
 *
 *   PixelStyle.on          目前是不是像素風格
 *   PixelStyle.set(on)     存起來並重新整理
 *   PixelStyle.canvasDpr(n) 畫布解析度：像素風格時回傳 0.5（畫小再放大 = 像素感），否則回傳 n
 */
(function () {
  if (window.PixelStyle) return;
  // 哪個設定：頁面可以用 <html data-pixel-key="..."> 指定自己的（例如海兔遊戲的 slug_style）
  const KEY = document.documentElement.getAttribute("data-pixel-key") || "site_style";
  let on = false;
  try { on = localStorage.getItem(KEY) === "pixel"; } catch (e) {}
  if (/\/admin[^/]*$/i.test(location.pathname)) on = false; // 後台維持原本的樣子

  window.PixelStyle = {
    on,
    key: KEY,
    set(v) {
      try { localStorage.setItem(KEY, v ? "pixel" : "original"); } catch (e) {}
      location.reload();
    },
    canvasDpr(n) { return on ? 0.5 : n; },
  };
  if (!on) return;

  const html = document.documentElement;
  html.setAttribute("data-style", "pixel");
  const me = document.currentScript;
  const base = me && me.src ? me.src.replace(/pixel\.js(\?.*)?$/, "") : "";
  const font = document.createElement("link");
  font.rel = "preload"; font.as = "font"; font.type = "font/woff2"; font.crossOrigin = "anonymous";
  font.href = base + "fonts/Cubic_11.woff2";
  const css = document.createElement("link");
  css.rel = "stylesheet"; css.href = base + "pixel.css?v=7";
  document.head.appendChild(font);
  document.head.appendChild(css);

  const SKIP = "#captcha-container, [data-no-pixel]";
  const skipped = (el) => !!(el.closest && el.closest(SKIP));

  // ---------- 圖片換成像素版 ----------
  const PIXEL_IMAGES = {"main":["background","bottle","bottle2","bubble","fish","fish_logo","watermarked_img_11133072913409157599"],"stickers":[],"tarot":["001","c01","c02","c03","c04","c05","c06","c07","c08","c09","c10","c11","c12","c13","c14","card-back","m00","m01","m02","m03","m04","m05","m06","m07","m08","m09","m10","m11","m12","m13","m14","m15","m16","m17","m18","m19","m20","m21","p01","p02","p03","p04","p05","p06","p07","p08","p09","p10","p11","p12","p13","p14","s01","s02","s03","s04","s05","s06","s07","s08","s09","s10","s11","s12","s13","s14","w01","w02","w03","w04","w05","w06","w07","w08","w09","w10","w11","w12","w13","w14"]};
  const MAIN = new Set(PIXEL_IMAGES.main.concat(PIXEL_IMAGES.tarot));
  const STICKERS = new Set(PIXEL_IMAGES.stickers);
  const IMG_RE = /(^|[\/"'(\s])images\/(stickers\/)?([\w.-]+?)\.(webp|png|jpe?g|svg)(\?[^"')\s]*)?/g;
  function px(url) {
    if (!url || url.indexOf("images/") < 0) return url;
    return url.replace(IMG_RE, (m, pre, st, name) =>
      (st ? STICKERS.has(name) : MAIN.has(name)) ? pre + "images/pixel/" + (st || "") + name + ".webp" : m);
  }
  window.PixelStyle.url = px;

  const srcDesc = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, "src");
  Object.defineProperty(HTMLImageElement.prototype, "src", {
    configurable: true,
    enumerable: srcDesc.enumerable,
    get() { return srcDesc.get.call(this); },
    set(v) { srcDesc.set.call(this, px(String(v))); },
  });
  const setAttr = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function (name, value) {
    if (this instanceof HTMLImageElement && String(name).toLowerCase() === "src") value = px(String(value));
    return setAttr.call(this, name, value);
  };

  // ---------- 陰影改硬邊 ----------
  function splitBy(v, sep) {
    const out = []; let depth = 0, cur = "";
    for (const ch of v) {
      if (ch === "(") depth++;
      if (ch === ")") depth--;
      if (depth === 0 && (sep === "," ? ch === "," : /\s/.test(ch))) { if (cur.trim()) out.push(cur.trim()); cur = ""; } else cur += ch;
    }
    if (cur.trim()) out.push(cur.trim());
    return out;
  }
  const LEN = /^-?(\d+(\.\d+)?|\.\d+)(px|em|rem)?$/;
  const toPx = (t) => (parseFloat(t) || 0) * (/r?em$/.test(t) ? 16 : 1);
  const step = (v) => (v === 0 ? 0 : Math.sign(v) * Math.min(6, Math.max(2, Math.round(Math.abs(v) / 2) * 2)));
  function hardShadow(value, isText) {
    if (!value || value === "none" || /var\(/.test(value)) return value;
    const out = splitBy(value, ",").map((one) => {
      const t = splitBy(one, " ");
      const inset = t.includes("inset");
      const lens = t.filter((x) => LEN.test(x)).map(toPx);
      const color = t.filter((x) => x !== "inset" && !LEN.test(x)).join(" ") || "rgba(0,0,0,.35)";
      if (lens.length < 2) return one;
      const [x, y, blur = 0, spread = 0] = lens;
      if (!blur) return one;                 // 本來就是硬邊（例如按鈕底下那條厚邊）照舊
      if (inset) return null;                // 內陰影（玻璃反光）拿掉
      if (x === 0 && y === 0) return null;   // 發光拿掉
      if (isText) return `${step(x)}px ${step(y)}px 0 ${color}`;
      return `${step(x)}px ${step(y)}px 0 0 ${color}`;
    }).filter(Boolean);
    return out.length ? out.join(", ") : "none";
  }
  function hardFilter(value) {
    if (!value || !/drop-shadow|blur\(/.test(value)) return value;
    // 模糊效果會讓畫面糊掉，像素風格不要
    value = value.replace(/blur\([^)]*\)/g, "").trim() || "none";
    return value.replace(/drop-shadow\(([^()]*(\([^()]*\))?[^()]*)\)/g, (m, inner) => {
      const t = splitBy(inner, " ");
      const lens = t.filter((x) => LEN.test(x)).map(toPx);
      const color = t.filter((x) => !LEN.test(x)).join(" ") || "rgba(0,0,0,.35)";
      if (lens.length < 2) return m;
      const [x, y] = lens;
      return x === 0 && y === 0 ? `drop-shadow(2px 2px 0 ${color})` : `drop-shadow(${step(x)}px ${step(y)}px 0 ${color})`;
    });
  }

  // ---------- 像素圓：圓形、膠囊形改成階梯狀 ----------
  // 圓形（50%）：用百分比畫一個 20 階的像素圓，什麼大小都適用
  const CIRCLE = (() => {
    const R = 20, pts = [];
    const q = []; // 右上四分之一，從正上方往右下走：每階 (x, y)
    for (let y = R; y >= 0; y--) {
      const x = Math.round(Math.sqrt(R * R - (y - 0.5) * (y - 0.5)) || 0);
      q.push([x, y]);
    }
    const P = (x, y) => `${(50 + (x / R) * 50).toFixed(2)}% ${(50 - (y / R) * 50).toFixed(2)}%`;
    let prev = [0, R];
    q.forEach(([x, y]) => { if (x !== prev[0]) { pts.push(P(prev[0], prev[1])); pts.push(P(x, prev[1])); } prev = [x, y]; });
    pts.push(P(R, 0));
    const tr = pts.slice();
    const flip = (s, fx, fy) => s.map((p) => {
      const [a, b] = p.split(" ").map(parseFloat);
      return `${(fx ? 100 - a : a).toFixed(2)}% ${(fy ? 100 - b : b).toFixed(2)}%`;
    });
    const br = flip(tr, false, true).reverse();
    const bl = flip(tr, true, true);
    const tl = flip(tr, true, false).reverse();
    return `polygon(${tr.concat(br, bl, tl).join(",")})`;
  })();
  function radiusShape(r) {
    if (!r) return null;
    const first = r.split(/[\s/]+/)[0];
    if (/%$/.test(first)) return parseFloat(first) >= 40 ? CIRCLE : null;
    const v = toPx(first);
    return null; // 膠囊形、大圓角：直角就好
  }

  function fixDecl(style, isInline) {
    const bi = style.backgroundImage;
    if (bi && bi.indexOf("images/") >= 0) {
      const n = px(bi);
      if (n !== bi) style.setProperty("background-image", n, style.getPropertyPriority("background-image"));
    }
    const bs = style.boxShadow;
    if (bs) { const n = hardShadow(bs, false); if (n !== bs) style.setProperty("box-shadow", n, style.getPropertyPriority("box-shadow")); }
    const ts = style.textShadow;
    if (ts) { const n = hardShadow(ts, true); if (n !== ts) style.setProperty("text-shadow", n, style.getPropertyPriority("text-shadow")); }
    const fi = style.filter;
    if (fi) { const n = hardFilter(fi); if (n !== fi) style.setProperty("filter", n, style.getPropertyPriority("filter")); }
    const br = style.borderTopLeftRadius;
    if (br) {
      const shape = radiusShape(br);
      if (shape && !style.clipPath) {
        style.setProperty("clip-path", shape);
        // 裁成像素圓後外框只剩上下左右幾段，看起來像斷掉的線，乾脆不要
        style.setProperty("border-color", "transparent", "important");
      } else if (!shape && !style.clipPath && !isInline) {
        // 同一個元素在別的規則（例如手機版）改成一般圓角：取消上面加的像素圓裁切
        style.setProperty("clip-path", "none");
      }
      // 有些樣式自己加了 !important 的圓角，pixel.css 蓋不過，直接改掉
      if (isInline || style.getPropertyPriority("border-top-left-radius") === "important") {
        style.setProperty("border-radius", "0", "important");
      }
    }
  }

  // ---------- 樣式表 ----------
  const doneSheets = new WeakSet();
  function walkRules(rules) {
    for (const r of rules) {
      if (r.style && !(r.selectorText && /captcha/.test(r.selectorText))) fixDecl(r.style, false);
      if (r.cssRules && !(r instanceof CSSKeyframesRule)) walkRules(r.cssRules);
    }
  }
  function fixSheets() {
    for (const sheet of document.styleSheets) {
      if (doneSheets.has(sheet)) continue;
      if (sheet.href && sheet.href.indexOf("pixel.css") >= 0) { doneSheets.add(sheet); continue; }
      let rules;
      try { rules = sheet.cssRules; } catch (e) { doneSheets.add(sheet); continue; } // 外站樣式表讀不到
      if (!rules) continue;
      doneSheets.add(sheet);
      try { walkRules(rules); } catch (e) {}
    }
  }

  // ---------- SVG 改用方塊排 ----------
  const SVGNS = "http://www.w3.org/2000/svg";
  const SHAPES = { path: 1, circle: 1, ellipse: 1, rect: 1, polygon: 1, polyline: 1, line: 1 };
  const GEOM = ["d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "points", "x1", "y1", "x2", "y2", "pathLength"];
  const MIN_SIZE = 40;   // 小圖示不動，維持清楚
  const CELL_PX = 1.5;   // 畫面上大約幾 px 一格（越小越細緻）
  const MAX_CELLS = 256; // 一張圖最多切幾格
  const cache = new Map();
  const pending = new Map(); // 當時藏起來、還沒轉到的形狀 → 它的 SVG，每秒再看一次
  setInterval(() => {
    if (!pending.size) return;
    const list = Array.from(pending);
    pending.clear();
    list.forEach(([el, svg]) => {
      if (!el.isConnected) return;
      try { pixelShape(el, svg, +svg.getAttribute("data-px-cell")); } catch (e) {}
    });
  }, 1000);

  // 只算 transform 屬性（不含 CSS 動畫），這樣格子不會跟著動畫歪掉
  function attrMatrix(el, root) {
    let m = new DOMMatrix();
    for (let n = el; n && n !== root; n = n.parentNode) {
      const t = n.transform && n.transform.baseVal && n.transform.baseVal.consolidate && n.transform.baseVal.consolidate();
      if (t) m = DOMMatrix.fromMatrix(t.matrix).multiply(m);
    }
    return m;
  }
  function inheritedAttr(el, name, root) {
    for (let n = el; n && n !== root.parentNode; n = n.parentNode) {
      const v = n.getAttribute && n.getAttribute(name);
      if (v) return v;
    }
    return null;
  }
  function rowsToPath(cells, cell, inv) {
    // cells: Map(row -> Set(col))，同一列連續的格子合成一條
    let d = "";
    const pt = (x, y) => { const p = inv.transformPoint(new DOMPoint(x, y)); return `${+p.x.toFixed(2)} ${+p.y.toFixed(2)}`; };
    cells.forEach((cols, row) => {
      const list = Array.from(cols).sort((a, b) => a - b);
      for (let i = 0; i < list.length; i++) {
        const start = list[i];
        while (i + 1 < list.length && list[i + 1] === list[i] + 1) i++;
        const x0 = start * cell, x1 = (list[i] + 1) * cell, y0 = row * cell, y1 = (row + 1) * cell;
        d += `M${pt(x0, y0)}L${pt(x1, y0)}L${pt(x1, y1)}L${pt(x0, y1)}Z`;
      }
    });
    return d;
  }
  let sampleCv = null;
  function sampleCanvas(w, h) {
    if (!sampleCv) sampleCv = document.createElement("canvas");
    if (sampleCv.width < w) sampleCv.width = w;
    if (sampleCv.height < h) sampleCv.height = h;
    return sampleCv;
  }
  const num = (el, a) => parseFloat(el.getAttribute(a)) || 0;
  function toPath2D(el) {
    if (typeof Path2D !== "function") return null;
    const t = el.tagName;
    try {
      if (t === "path") return new Path2D(el.getAttribute("d") || "");
      const p = new Path2D();
      if (t === "circle") { p.ellipse(num(el, "cx"), num(el, "cy"), num(el, "r"), num(el, "r"), 0, 0, Math.PI * 2); return p; }
      if (t === "ellipse") { p.ellipse(num(el, "cx"), num(el, "cy"), num(el, "rx"), num(el, "ry"), 0, 0, Math.PI * 2); return p; }
      if (t === "rect") {
        const bb = el.getBBox(), rx = num(el, "rx") || num(el, "ry");
        if (rx && p.roundRect) p.roundRect(bb.x, bb.y, bb.width, bb.height, rx); else p.rect(bb.x, bb.y, bb.width, bb.height);
        return p;
      }
      if (t === "line") { p.moveTo(num(el, "x1"), num(el, "y1")); p.lineTo(num(el, "x2"), num(el, "y2")); return p; }
      if (t === "polygon" || t === "polyline") {
        const v = (el.getAttribute("points") || "").trim().split(/[\s,]+/).map(Number);
        for (let i = 0; i + 1 < v.length; i += 2) i ? p.lineTo(v[i], v[i + 1]) : p.moveTo(v[i], v[i + 1]);
        if (t === "polygon") p.closePath();
        return p;
      }
    } catch (e) {}
    return null;
  }
  function sample(el, cell, m, useStroke) {
    let bb;
    try { bb = el.getBBox(); } catch (e) { return null; }
    if (!bb || (!bb.width && !bb.height)) return null;
    const sw = useStroke ? (parseFloat(getComputedStyle(el).strokeWidth) || 1) : 0;
    const inv = m.inverse();
    // 形狀的範圍換到 svg 座標，算要掃哪些格子
    const corners = [[bb.x - sw, bb.y - sw], [bb.x + bb.width + sw, bb.y - sw], [bb.x - sw, bb.y + bb.height + sw], [bb.x + bb.width + sw, bb.y + bb.height + sw]]
      .map(([x, y]) => m.transformPoint(new DOMPoint(x, y)));
    const xs = corners.map((p) => p.x), ys = corners.map((p) => p.y);
    const c0 = Math.floor(Math.min(...xs) / cell), c1 = Math.ceil(Math.max(...xs) / cell);
    const r0 = Math.floor(Math.min(...ys) / cell), r1 = Math.ceil(Math.max(...ys) / cell);
    const W = c1 - c0, H = r1 - r0;
    if (W <= 0 || H <= 0 || W * H > 300000) return null;
    const cells = new Map();
    const shape = toPath2D(el);
    if (shape) {
      // 畫布上一格 = 一個像素：把形狀畫上去，蓋到一半以上的格子就算
      const cv = sampleCanvas(W, H);
      const ctx = cv.getContext("2d", { willReadFrequently: true });
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, W, H);
      ctx.setTransform(1 / cell, 0, 0, 1 / cell, -c0, -r0);
      ctx.transform(m.a, m.b, m.c, m.d, m.e, m.f);
      const cs = getComputedStyle(el);
      if (useStroke) {
        // 細線（嘴巴、紋路、笑眼）畫成大約 1 格粗，才不會糊成一坨
        ctx.lineWidth = Math.max(cell / Math.max(0.01, Math.hypot(m.a, m.b)), sw * 0.7);
        ctx.lineCap = cs.strokeLinecap || "butt";
        ctx.lineJoin = cs.strokeLinejoin === "arcs" || cs.strokeLinejoin === "miter-clip" ? "miter" : (cs.strokeLinejoin || "miter");
        ctx.stroke(shape);
      } else {
        ctx.fill(shape, cs.fillRule === "evenodd" ? "evenodd" : "nonzero");
      }
      const data = ctx.getImageData(0, 0, W, H).data;
      for (let r = 0; r < H; r++) {
        for (let c = 0; c < W; c++) {
          if (data[(r * W + c) * 4 + 3] >= 128) {
            if (!cells.has(r + r0)) cells.set(r + r0, new Set());
            cells.get(r + r0).add(c + c0);
          }
        }
      }
      return { cells, inv };
    }
    if (W * H > 40000) return null;
    // 畫布畫不出來的形狀：逐格問瀏覽器這點在不在形狀裡
    const p = new DOMPoint();
    for (let r = r0; r < r1; r++) {
      for (let c = c0; c < c1; c++) {
        const q = inv.transformPoint(new DOMPoint((c + 0.5) * cell, (r + 0.5) * cell));
        p.x = q.x; p.y = q.y;
        if (useStroke ? el.isPointInStroke(p) : el.isPointInFill(p)) {
          if (!cells.has(r)) cells.set(r, new Set());
          cells.get(r).add(c);
        }
      }
    }
    return { cells, inv };
  }
  function pixelShape(el, root, cell) {
    if (el.hasAttribute("data-px")) return;
    if (el.closest("text, mask, clipPath, defs, pattern, symbol, marker")) return;
    // 藏起來的形狀（例如摸摸時才出現的笑眼）量不到大小，先記著，之後再轉
    if (!el.getClientRects().length) { pending.set(el, root); return; }
    const live = getComputedStyle(el);
    const cs = { fill: live.fill, stroke: live.stroke, strokeWidth: live.strokeWidth };
    const hasFill = cs.fill !== "none";
    const hasStroke = cs.stroke !== "none" && parseFloat(cs.strokeWidth) > 0;
    if (!hasFill && !hasStroke) return;
    const m = attrMatrix(el, root);
    const key = el.tagName + "|" + GEOM.map((a) => el.getAttribute(a) || "").join(",") + "|" + m.toString() + "|" + cell + "|" + hasFill + "|" + (hasStroke ? cs.strokeWidth : "");
    let d = cache.get(key);
    if (d === undefined) {
      const s = sample(el, cell, m, !hasFill);
      if (!s) return;
      d = rowsToPath(s.cells, cell, s.inv);
      cache.set(key, d);
    }
    if (!d) return;
    // 換成 path：保留原本的 class、id、顏色、transform，動畫照樣會套用
    let target = el;
    if (el.tagName !== "path") {
      target = document.createElementNS(SVGNS, "path");
      for (const a of Array.from(el.attributes)) if (GEOM.indexOf(a.name) < 0) target.setAttribute(a.name, a.value);
      el.replaceWith(target);
    } else {
      target.setAttribute("data-px-src", el.getAttribute("d") || "");
    }
    target.setAttribute("d", d);
    target.setAttribute("data-px", "1");
    target.setAttribute("shape-rendering", "crispEdges");
    if (hasFill && (el.tagName === "circle" || el.tagName === "ellipse")) addEyeShine(target, el, cs, m, cell);
    // 用 style 設定（加 important），不然寫在 class 裡的顏色、線寬會蓋過去
    const set = (k, v) => target.style.setProperty(k, v, "important");
    if (!hasFill) {
      // 只有線條的（笑眼、嘴巴）：方塊直接用線條的顏色填滿
      set("fill", inheritedAttr(el, "stroke", root) || cs.stroke);
      set("stroke", "none");
    } else if (hasStroke) {
      // 有外框的：外框畫在方塊外面整數格（stroke 寬 2k 格、先畫外框再畫填色）
      const scale = Math.max(0.01, Math.hypot(m.a, m.b));
      const k = Math.max(1, Math.round((parseFloat(cs.strokeWidth) * scale) / 2 / cell));
      set("stroke-width", String((cell * 2 * k) / scale));
      set("stroke-linejoin", "miter");
      set("stroke-miterlimit", "10");
      set("paint-order", "stroke");
    }
  }
  // 深色的小圓（眼睛）左上角補一格白色亮點，看起來比較有精神、比較可愛
  function addEyeShine(target, el, cs, m, cell) {
    const rgb = (cs.fill.match(/\d+(\.\d+)?/g) || []).map(Number);
    if (rgb.length < 3 || (rgb[0] * 0.3 + rgb[1] * 0.59 + rgb[2] * 0.11) > 70) return;
    const scale = Math.max(0.01, Math.hypot(m.a, m.b));
    const r = (parseFloat(el.getAttribute("r")) || Math.min(parseFloat(el.getAttribute("rx")) || 0, parseFloat(el.getAttribute("ry")) || 0)) * scale;
    if (r < cell * 2.2 || r > cell * 8) return;
    // 同一層已經有白色小圓（原本就畫了亮點）就不用再加
    const parent = target.parentNode;
    if (parent && Array.from(parent.children).some((c) => c !== target && !c.hasAttribute("data-px-shine") && /^(#fff|#ffffff|white)$/i.test(c.getAttribute("fill") || ""))) return;
    const cx = (parseFloat(el.getAttribute("cx")) || 0), cy = (parseFloat(el.getAttribute("cy")) || 0);
    const c = m.transformPoint(new DOMPoint(cx, cy));
    const size = r >= cell * 6 ? 2 : 1;
    const gx = Math.floor((c.x - r * 0.35) / cell), gy = Math.floor((c.y - r * 0.35) / cell);
    const cells = new Map();
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      if (!cells.has(gy + y)) cells.set(gy + y, new Set());
      cells.get(gy + y).add(gx + x);
    }
    const shine = document.createElementNS(SVGNS, "path");
    shine.setAttribute("d", rowsToPath(cells, cell, m.inverse()));
    shine.setAttribute("fill", "#ffffff");
    shine.setAttribute("data-px", "1");
    shine.setAttribute("data-px-shine", "1");
    shine.setAttribute("shape-rendering", "crispEdges");
    if (target.getAttribute("transform")) shine.setAttribute("transform", target.getAttribute("transform"));
    target.after(shine);
  }
  function pixelSvgTree(svg, node) {
    const cell = +svg.getAttribute("data-px-cell");
    const list = [];
    if (node.nodeType === 1 && SHAPES[node.tagName] && node.namespaceURI === SVGNS) list.push(node);
    if (node.querySelectorAll) node.querySelectorAll("path,circle,ellipse,rect,polygon,polyline,line").forEach((n) => list.push(n));
    list.forEach((n) => { try { pixelShape(n, svg, cell); } catch (e) {} });
    // 手繪抖動濾鏡很吃效能，像素風格用不到
    if (node.querySelectorAll) node.querySelectorAll("[filter]").forEach((g) => g.removeAttribute("filter"));
    if (node.getAttribute && node.getAttribute("filter")) node.removeAttribute("filter");
  }
  function pixelSvg(svg, w, h, fixedN) {
    if (svg.hasAttribute("data-px-cell")) return;
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const vw = vb && vb.width ? vb.width : w;
    const n = fixedN || Math.max(16, Math.min(MAX_CELLS, Math.round(Math.max(w, h) / CELL_PX)));
    const cell = (vb && vb.width ? Math.max(vb.width, vb.height) : Math.max(w, h)) / n;
    svg.setAttribute("data-px-cell", String(cell));
    svg.setAttribute("shape-rendering", "crispEdges");
    pixelSvgTree(svg, svg);
  }
  const sizeWatch = typeof ResizeObserver === "function" ? new ResizeObserver((entries) => {
    for (const e of entries) {
      const r = e.contentRect;
      // 標了 data-pixel-sprites 的區塊（例如海兔遊戲的背景特效）：小圖案也轉，格子跟背景一樣約 3px 一格
      const sprite = e.target.closest("[data-pixel-sprites]");
      const size = Math.max(r.width, r.height);
      if (size >= (sprite ? 12 : MIN_SIZE)) {
        sizeWatch.unobserve(e.target);
        pixelSvg(e.target, r.width, r.height, sprite ? Math.max(12, Math.min(64, Math.round(size / 3))) : 0);
      }
    }
  }) : null;

  // ---------- 元素 ----------
  function fixEl(el) {
    if (el.nodeType !== 1) return;
    const tag = el.tagName;
    if (tag === "IMG") {
      const s = el.getAttribute("src");
      if (s) { const n = px(s); if (n !== s) setAttr.call(el, "src", n); }
    } else if (tag === "svg") {
      if (skipped(el)) return;
      const outer = el.parentNode && el.parentNode.closest && el.parentNode.closest("svg");
      if (outer) { if (outer.hasAttribute("data-px-cell")) pixelSvgTree(outer, el); }
      else if (sizeWatch && !el.hasAttribute("data-px-cell")) sizeWatch.observe(el);
    } else if (el.namespaceURI === SVGNS && el.ownerSVGElement) {
      // SVG 裡後來才加進來的形狀（例如換造型），跟著同一張圖的格子大小轉
      const svg = el.closest("svg[data-px-cell]");
      if (svg && !skipped(svg)) pixelSvgTree(svg, el);
      return;
    } else if (tag === "CANVAS") {
      el.classList.add("px-canvas");
    } else if (tag === "LINK" || tag === "STYLE") {
      el.addEventListener("load", fixSheets);
      setTimeout(fixSheets, 0);
    }
    if (el.hasAttribute("style") && /radius|shadow|images\//.test(el.getAttribute("style")) && !skipped(el)) fixDecl(el.style, true);
  }
  function fixTree(root) {
    fixEl(root);
    if (root.querySelectorAll) root.querySelectorAll("img,svg,canvas,link,style,[style]").forEach(fixEl);
  }
  // ---------- emoji 換成像素圖示 ----------
  // 每個 emoji 先畫在小畫布上（24×24 格）變成像素圖，包在 <span class="px-emoji"> 裡當背景；
  // 原本的文字還留著（只是透明），所以 textContent、複製文字、中英翻譯都不受影響
  const EMOJI_RE = /(?:\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F)(?:\uFE0F|\u20E3|[\u{1F3FB}-\u{1F3FF}]|\u200D\p{Extended_Pictographic}\uFE0F?)*/gu;
  const HAS_EMOJI = /\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F/u;
  // 每格取「出現最多的顏色」（不混色，才不會像馬賽克）；五官這種深色細節優先保留；外面描一圈深色外框
  const EMOJI_GRID = 24, EMOJI_PAD = 1, EMOJI_SUB = 8;
  const emojiCache = new Map();
  let emojiCv = null, emojiOut = null;
  function emojiUrl(e) {
    if (emojiCache.has(e)) return emojiCache.get(e);
    let url = "";
    try {
      const inner = EMOJI_GRID - EMOJI_PAD * 2, B = EMOJI_SUB, S = inner * B;
      if (!emojiCv) {
        emojiCv = document.createElement("canvas"); emojiCv.width = emojiCv.height = S;
        emojiOut = document.createElement("canvas"); emojiOut.width = emojiOut.height = EMOJI_GRID;
      }
      const big = emojiCv.getContext("2d", { willReadFrequently: true });
      big.clearRect(0, 0, S, S);
      big.font = `${Math.round(S * 0.82)}px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif`;
      big.textAlign = "center"; big.textBaseline = "middle";
      big.fillText(e, S / 2, S / 2 + S * 0.06);
      const src = big.getImageData(0, 0, S, S).data;
      const cells = new Array(inner * inner).fill(null);
      let any = false;
      for (let cy = 0; cy < inner; cy++) for (let cx = 0; cx < inner; cx++) {
        const counts = new Map(); let opaque = 0;
        for (let y = 0; y < B; y++) for (let x = 0; x < B; x++) {
          const i = ((cy * B + y) * S + cx * B + x) * 4;
          if (src[i + 3] < 128) continue;
          opaque++;
          const k = ((src[i] >> 4) << 8) | ((src[i + 1] >> 4) << 4) | (src[i + 2] >> 4);
          const v = counts.get(k) || [0, 0, 0, 0];
          v[0]++; v[1] += src[i]; v[2] += src[i + 1]; v[3] += src[i + 2];
          counts.set(k, v);
        }
        if (opaque < B * B * 0.45) continue;
        let best = null, dark = null, darkN = 0;
        counts.forEach((v) => {
          if (!best || v[0] > best[0]) best = v;
          if ((v[1] * 0.3 + v[2] * 0.59 + v[3] * 0.11) / v[0] < 90) { darkN += v[0]; if (!dark || v[0] > dark[0]) dark = v; }
        });
        if (dark && darkN >= B * B * 0.18) best = dark;
        cells[cy * inner + cx] = [best[1] / best[0], best[2] / best[0], best[3] / best[0]];
        any = true;
      }
      if (any) {
        const G = EMOJI_GRID, P = EMOJI_PAD;
        const out = emojiOut.getContext("2d");
        const img = out.createImageData(G, G);
        const at = (cx, cy) => (cx < 0 || cy < 0 || cx >= inner || cy >= inner ? null : cells[cy * inner + cx]);
        for (let cy = -P; cy < inner + P; cy++) for (let cx = -P; cx < inner + P; cx++) {
          let col = at(cx, cy);
          if (!col && (at(cx - 1, cy) || at(cx + 1, cy) || at(cx, cy - 1) || at(cx, cy + 1))) col = [40, 40, 60];
          if (!col) continue;
          const o = ((cy + P) * G + cx + P) * 4;
          img.data[o] = col[0]; img.data[o + 1] = col[1]; img.data[o + 2] = col[2]; img.data[o + 3] = 255;
        }
        out.putImageData(img, 0, 0);
        url = emojiOut.toDataURL("image/png");
      }
    } catch (err) { url = ""; }
    emojiCache.set(e, url);
    return url;
  }
  const NO_EMOJI = "script,style,textarea,input,select,option,title,noscript,svg,canvas,[contenteditable],.px-emoji,#captcha-container,[data-no-pixel]";
  function emojiText(node) {
    const text = node.nodeValue;
    if (!text || !HAS_EMOJI.test(text)) return;
    const parent = node.parentElement;
    if (!parent || parent.closest(NO_EMOJI)) return;
    EMOJI_RE.lastIndex = 0;
    const frag = document.createDocumentFragment();
    let last = 0, m, changed = false;
    while ((m = EMOJI_RE.exec(text))) {
      const url = emojiUrl(m[0]);
      if (!url) continue;
      if (m.index > last) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
      const span = document.createElement("span");
      span.className = "px-emoji";
      span.textContent = m[0];
      span.style.backgroundImage = `url("${url}")`;
      frag.appendChild(span);
      last = m.index + m[0].length;
      changed = true;
    }
    if (!changed) return;
    if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
    node.replaceWith(frag);
  }
  function emojiTree(root) {
    if (root.nodeType === 3) return emojiText(root);
    if (root.nodeType !== 1 || root.closest(NO_EMOJI)) return;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const list = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) if (HAS_EMOJI.test(n.nodeValue)) list.push(n);
    list.forEach(emojiText);
  }
  // 晚一點再換，讓中英翻譯（i18n.js）先處理完整段文字
  const emojiQueue = new Set();
  let emojiTimer = 0;
  function queueEmoji(n) {
    emojiQueue.add(n);
    if (!emojiTimer) emojiTimer = setTimeout(() => {
      emojiTimer = 0;
      const list = Array.from(emojiQueue);
      emojiQueue.clear();
      list.forEach((x) => { if (x.isConnected) { try { emojiTree(x); } catch (e) {} } });
    }, 40);
  }

  new MutationObserver((list) => {
    for (const m of list) {
      if (m.type === "childList") m.addedNodes.forEach((n) => {
        if (n.nodeType === 1) { fixTree(n); queueEmoji(n); }
        else if (n.nodeType === 3) queueEmoji(n);
      });
      else if (m.type === "characterData") queueEmoji(m.target);
      else if (m.target.tagName === "IMG") fixEl(m.target);
    }
  }).observe(html, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["src"] });

  // ---------- 畫布：關掉平滑、文字換像素字型 ----------
  if (window.CanvasRenderingContext2D) {
    const C = CanvasRenderingContext2D.prototype;
    const draw = C.drawImage;
    C.drawImage = function () { this.imageSmoothingEnabled = false; return draw.apply(this, arguments); };
    const fontDesc = Object.getOwnPropertyDescriptor(C, "font");
    if (fontDesc && fontDesc.set) {
      Object.defineProperty(C, "font", {
        configurable: true,
        get() { return fontDesc.get.call(this); },
        set(v) {
          v = String(v);
          if (v.indexOf("Cubic11") < 0) v = v.replace(/(\d(?:px|pt|em|rem)(?:\/\S+)?\s+)/, '$1"Cubic11", ');
          fontDesc.set.call(this, v);
        },
      });
    }
  }

  function ready() {
    fixTree(document.body);
    queueEmoji(document.body);
    fixSheets();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready);
  else ready();
  window.addEventListener("load", fixSheets);
})();
