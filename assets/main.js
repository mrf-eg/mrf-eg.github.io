(function () {
  "use strict";

  var root = document.documentElement;

  // theme toggle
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

  // sticky header hairline
  var header = document.getElementById("header");
  function onScroll() {
    if (!header) return;
    header.classList.toggle("is-stuck", window.scrollY > 8);
  }
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  // year
  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  // reveal on scroll
  var items = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window) || !items.length) {
    for (var i = 0; i < items.length; i++) items[i].classList.add("is-in");
    return;
  }
  // reveal anything already in view on first paint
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
})();
