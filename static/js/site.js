(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var L = window.UNIKG_TEXT || {};
  var icon = function (n) { return '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-' + n + '"></use></svg> '; };
  var ICON_ALERT = icon("alert"), ICON_OK = icon("check"), ICON_BAN = icon("ban");
  var store = {
    get: function (k, d) { try { var v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };

    var themeBtn = $("themeBtn");
  if (themeBtn) themeBtn.addEventListener("click", function () {
    var next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next; store.set("unikg-theme", next);
  });

    var st = { size: 0, contrast: "", noimg: false };
  try { st = Object.assign(st, JSON.parse(store.get("unikg-a11y", "{}"))); } catch (e) {}
  function applyA11y() {
    var r = document.documentElement;
    r.dataset.size = st.size;
    if (st.contrast) r.dataset.contrast = st.contrast; else delete r.dataset.contrast;
    r.dataset.noimg = st.noimg ? "1" : "0";
    store.set("unikg-a11y", JSON.stringify(st));
  }
  applyA11y();
  var panel = $("a11yPanel");
  function closeMenu() {
    var w = $("navWrap"); if (!w) return;
    w.classList.remove("open"); $("scrim").classList.remove("open"); $("menuBtn").classList.remove("open"); document.body.style.overflow = "";
  }
  if ($("a11yBtn") && panel) {
    $("a11yBtn").addEventListener("click", function () { closeMenu(); panel.hidden = !panel.hidden; });
    panel.addEventListener("click", function (e) {
      var a = e.target.dataset.a; if (!a) return;
      if (a === "size+") st.size = Math.min(3, st.size + 1);
      if (a === "size-") st.size = Math.max(0, st.size - 1);
      if (a === "bw" || a === "wb") st.contrast = st.contrast === a ? "" : a;
      if (a === "img") st.noimg = !st.noimg;
      if (a === "reset") st = { size: 0, contrast: "", noimg: false };
      applyA11y();
    });
  }
  $$("[data-a11y]").forEach(function (b) { b.addEventListener("click", function () { $("a11yBtn").click(); }); });

    if ($("menuBtn")) {
    $("menuBtn").addEventListener("click", function () {
      var open = !$("navWrap").classList.contains("open");
      $("navWrap").classList.toggle("open", open); $("scrim").classList.toggle("open", open);
      $("menuBtn").classList.toggle("open", open); document.body.style.overflow = open ? "hidden" : "";
    });
    $("scrim").addEventListener("click", closeMenu);
    $$("#nav a").forEach(function (a) { a.addEventListener("click", closeMenu); });
  }

    var auth = $("auth");
  if (auth) {
    $$(".tabs button", auth).forEach(function (b) {
      b.addEventListener("click", function () {
        auth.dataset.mode = b.dataset.mode;
        $$(".tabs button", auth).forEach(function (x) { x.classList.toggle("active", x === b); });
      });
    });
  }

    var sidebar = document.querySelector(".sidebar");
  if (sidebar) {
    var ft = sidebar.querySelector(".f-title");
    if (window.matchMedia("(max-width: 900px)").matches) sidebar.classList.add("collapsed");
    if (ft) ft.addEventListener("click", function () { sidebar.classList.toggle("collapsed"); });
  }
  $$("form[data-autosubmit]").forEach(function (f) {
    $$("select, input[type=checkbox]", f).forEach(function (el) { el.addEventListener("change", function () { f.submit(); }); });
  });

    var CMP_KEY = "unikg-compare";
  function cmpGet() { try { return JSON.parse(store.get(CMP_KEY, "[]")) || []; } catch (e) { return []; } }
  function cmpSet(a) { store.set(CMP_KEY, JSON.stringify(a)); cmpRender(); }
  function cmpRender() {
    var list = cmpGet(), bar = $("cmpBar");
    $$(".cmp-check").forEach(function (c) { c.checked = list.indexOf(c.dataset.slug) !== -1; });
    if (!bar) return;
    bar.hidden = list.length === 0 || !!$("cmpPage");
    $("cmpCount").textContent = list.length;
    $("cmpGo").href = bar.dataset.base + "?s=" + list.join(",");
  }
  document.addEventListener("change", function (e) {
    if (!e.target.classList || !e.target.classList.contains("cmp-check")) return;
    var list = cmpGet(), s = e.target.dataset.slug, i = list.indexOf(s);
    if (e.target.checked && i === -1) {
      if (list.length >= 4) { e.target.checked = false; alert(L.cmpMax); return; }
      list.push(s);
    } else if (!e.target.checked && i !== -1) list.splice(i, 1);
    cmpSet(list);
  });
  if ($("cmpClear")) $("cmpClear").addEventListener("click", function () { cmpSet([]); });
  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest(".cmp-remove") : null;
    if (!b) return;
    var list = cmpGet().filter(function (x) { return x !== b.dataset.slug; });
    store.set(CMP_KEY, JSON.stringify(list));
    location.href = $("cmpBar").dataset.base + (list.length ? "?s=" + list.join(",") : "");
  });
  if ($("cmpPage")) {
    var m = location.search.match(/[?&]s=([^&]*)/);
    if (m) store.set(CMP_KEY, JSON.stringify(decodeURIComponent(m[1]).split(",").filter(Boolean).slice(0, 4)));
  }
  cmpRender();

    var ps = $("pickSearch");
  if (ps) ps.addEventListener("input", function () {
    var q = ps.value.trim().toLowerCase();
    $$(".pick-row").forEach(function (r) { r.style.display = r.dataset.text.indexOf(q) === -1 ? "none" : ""; });
    $$(".pick-group").forEach(function (g) {
      g.style.display = $$(".pick-row", g).some(function (r) { return r.style.display !== "none"; }) ? "" : "none";
    });
  });
  var pc = $("pickCount");
  if (pc) {
    var upd = function () { pc.textContent = $$(".pick-row input:checked").length; };
    document.addEventListener("change", function (e) { if (e.target.closest && e.target.closest(".pick-row")) upd(); });
    upd();
  }

    $$("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var text = b.dataset.copy;
      var done = function () { b.classList.add("copied"); setTimeout(function () { b.classList.remove("copied"); }, 1200); };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () {});
    });
  });

    $$("input[type=file][data-docfile]").forEach(function (inp) {
    inp.addEventListener("change", function () {
      var kind = inp.dataset.docfile, hint = $("hint-" + kind), btn = $("send-" + kind), prev = $("prev-" + kind);
      var f = inp.files[0];
      if (hint) hint.innerHTML = "";
      if (prev) prev.innerHTML = "";
      if (!f) { if (btn) btn.hidden = true; return; }
      var maxMb = +inp.dataset.maxmb || 10, warns = [];
      var addWarn = function (text) { warns.push("<span>" + text + "</span>"); };
      var show = function () {
        if (hint) hint.innerHTML = warns.length ? ICON_ALERT + warns.join(" ") : ICON_OK + "OK";
        if (btn) btn.hidden = false;
      };
      if (f.size > maxMb * 1048576) {
        inp.value = ""; if (btn) btn.hidden = true;
        if (hint) hint.innerHTML = ICON_BAN + "<span>" + L.tooBig + "</span>";
        return;
      }
      if (!/^image\//.test(f.type)) { show(); return; }
      var url = URL.createObjectURL(f), img = new Image();
      img.onload = function () {
        if (prev) prev.innerHTML = '<img alt="" src="' + url + '">';
        if (Math.min(img.width, img.height) < 600) addWarn(L.lowRes);
        var s = Math.min(1, 500 / Math.max(img.width, img.height)), w = Math.max(3, Math.round(img.width * s)), h = Math.max(3, Math.round(img.height * s));
        var c = document.createElement("canvas"); c.width = w; c.height = h;
        var ctx = c.getContext("2d"); ctx.drawImage(img, 0, 0, w, h);
        try {
          var d = ctx.getImageData(0, 0, w, h).data, g = new Float32Array(w * h), sum = 0, i;
          for (i = 0; i < w * h; i++) { g[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]; sum += g[i]; }
          var mean = sum / (w * h);
          if (mean < 60) addWarn(L.dark);
          else if (mean > 245) addWarn(L.bright);
          var vs = 0, vq = 0, n = 0, x, y, v;
          for (y = 1; y < h - 1; y++) for (x = 1; x < w - 1; x++) {
            v = g[(y - 1) * w + x] + g[(y + 1) * w + x] + g[y * w + x - 1] + g[y * w + x + 1] - 4 * g[y * w + x];
            vs += v; vq += v * v; n++;
          }
          var variance = vq / n - Math.pow(vs / n, 2);
          if (variance < 25) addWarn(L.blur);
        } catch (e) {}
        show();
      };
      img.onerror = function () { show(); };
      img.src = url;
    });
  });
  var bs = $("bentoSec");
  if (bs) {
    var tiles = $$(".reveal", bs);
    tiles.forEach(function (t, i) { t.style.setProperty("--d", (0.08 * i + 0.15) + "s"); });
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (en) {
        en.forEach(function (x) { if (x.isIntersecting) { bs.classList.add("in"); io.disconnect(); } });
      }, { threshold: 0.25, rootMargin: "0px 0px -10% 0px" });
      io.observe(bs);
    } else bs.classList.add("in");
  }
})();
