(function () {
  "use strict";

  var root = document.documentElement;

  /* ---------- theme ---------- */
  var toggle = document.getElementById("themeToggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("mrf-theme", next); } catch (e) {}
    });
  }
  if (!root.getAttribute("data-theme")) {
    try {
      var saved = localStorage.getItem("mrf-theme");
      if (saved) root.setAttribute("data-theme", saved);
      else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
        root.setAttribute("data-theme", "light");
      }
    } catch (e) {}
  }

  /* ---------- sticky header ---------- */
  var header = document.getElementById("header");
  function onScroll() {
    if (!header) return;
    header.classList.toggle("is-stuck", window.scrollY > 8);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  /* ---------- reveal on scroll ---------- */
  function initReveal() {
    var items = document.querySelectorAll(".reveal:not(.is-in)");
    if (!items.length) return;
    if (!("IntersectionObserver" in window)) {
      for (var i = 0; i < items.length; i++) items[i].classList.add("is-in");
      return;
    }
    requestAnimationFrame(function () {
      for (var k = 0; k < items.length; k++) {
        var r = items[k].getBoundingClientRect();
        if (r.top < window.innerHeight * 0.95 && r.bottom > 0) items[k].classList.add("is-in");
      }
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    for (var j = 0; j < items.length; j++) io.observe(items[j]);
  }
  initReveal();

  /* ---------- icons ---------- */
  var ICONS = {
    apps: '<path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z"/>',
    info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.8v.4"/>',
    download: '<path d="M12 4v10m0 0 3.6-3.6M12 14l-3.6-3.6M5 17.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-1.5"/>',
    arrow: '<path d="M9 6l6 6-6 6"/>'
  };
  function icon(name) {
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      (ICONS[name] || ICONS.info) + "</svg>";
  }

  /* ---------- helpers ---------- */
  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  function currentPath() {
    var p = window.location.pathname.replace(/index\.html$/, "");
    if (p === "" ) p = "/";
    return p;
  }
  function isActive(path, here) {
    if (path === "/") return here === "/";
    return here.indexOf(path.replace(/\/$/, "")) === 0;
  }

  /* ---------- render nav + footer ---------- */
  function renderChrome(site) {
    var nav = document.getElementById("siteNav");
    var here = currentPath();
    if (nav && site.nav) {
      nav.innerHTML = "";
      site.nav.forEach(function (item) {
        var a = el("a", isActive(item.path, here) ? "is-active" : "", esc(item.title));
        a.href = item.path;
        nav.appendChild(a);
      });
    }
    var fLinks = document.getElementById("siteFooterLinks");
    if (fLinks && site.nav) {
      fLinks.innerHTML = "";
      site.nav.forEach(function (item) {
        var a = el("a", "", esc(item.title));
        a.href = item.path;
        fLinks.appendChild(a);
      });
    }
    var copy = document.getElementById("siteFooterCopy");
    if (copy && site.site) {
      var year = (site.site.year || new Date().getFullYear());
      copy.innerHTML = "© " + year + " " + esc(site.site.name) + " — كل التطبيقات مجانية.";
    }
    var yearEl = document.getElementById("year");
    if (yearEl) yearEl.textContent = String((site.site && site.site.year) || new Date().getFullYear());
  }

  /* ---------- render home sections ---------- */
  function renderSections(site) {
    var grid = document.getElementById("sectionGrid");
    if (!grid || !site.sections) return;
    grid.innerHTML = "";
    site.sections.forEach(function (s) {
      var card = el("a", "section-card reveal");
      card.href = s.path;
      card.innerHTML =
        '<span class="s-icon">' + icon(s.icon) + "</span>" +
        "<h3>" + esc(s.title) + "</h3>" +
        "<p>" + esc(s.description) + "</p>" +
        '<span class="s-more">افتح القسم ' + icon("arrow") + "</span>";
      grid.appendChild(card);
    });
    initReveal();
  }

  /* ---------- render apps grid ---------- */
  function renderApps(site) {
    var grid = document.getElementById("appsGrid");
    if (!grid || !site.apps) return;
    grid.innerHTML = "";
    site.apps.forEach(function (app, i) {
      var featured = site.apps.length === 1 && i === 0;
      var card = el("article", "app-card reveal" + (featured ? " is-featured" : ""));
      var tags = (app.tags || []).map(function (t) {
        return '<span class="chip">' + esc(t) + "</span>";
      }).join("");
      card.innerHTML =
        '<div class="app-card-top">' +
          '<img class="app-icon" src="' + esc(app.icon) + '" alt="أيقونة تطبيق ' + esc(app.name) + '" width="76" height="76" loading="lazy">' +
          '<div class="app-title"><h3>' + esc(app.name) + "</h3>" +
          '<p class="app-sub">' + esc(app.subtitle || "") + "</p></div>" +
        "</div>" +
        '<p class="app-desc">' + esc(app.description) + "</p>" +
        '<div class="app-meta">' +
          '<span class="chip chip-gold">الإصدار ' + esc(app.versionName) + "</span>" +
          (app.size ? '<span class="chip">' + esc(app.size) + "</span>" : "") +
          (app.minAndroid ? '<span class="chip">' + esc(app.minAndroid) + "</span>" : "") +
          tags +
        "</div>" +
        '<div class="app-actions">' +
          '<a class="btn btn-gold" href="' + esc(app.apk) + '" download="' + esc(app.apkFileName || "") + '">' + icon("download") + "تنزيل APK</a>" +
          '<a class="btn btn-ghost" href="' + esc(app.path) + '">التفاصيل</a>' +
        "</div>";
      grid.appendChild(card);
    });
    initReveal();
  }

  /* ---------- boot ---------- */
  fetch("/site.json", { cache: "no-cache" })
    .then(function (r) { return r.json(); })
    .then(function (site) {
      renderChrome(site);
      renderSections(site);
      renderApps(site);
      document.documentElement.classList.add("site-ready");
    })
    .catch(function () {
      document.documentElement.classList.add("site-ready");
    });
})();
