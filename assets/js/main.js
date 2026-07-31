/* Wellspring Water Filtration — site behaviour
   No dependencies. Everything degrades gracefully without JS. */
(function () {
  "use strict";

  /* ---- Sticky header shadow ---- */
  var header = document.querySelector(".site-header");
  if (header) {
    var onScroll = function () {
      header.classList.toggle("is-stuck", window.scrollY > 8);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  /* ---- Mobile nav ---- */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.querySelector(".nav");
  var scrim = null;

  function closeNav() {
    if (!nav) return;
    nav.classList.remove("is-mobile-open");
    if (toggle) toggle.setAttribute("aria-expanded", "false");
    if (scrim) { scrim.remove(); scrim = null; }
    document.body.style.overflow = "";
  }

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-mobile-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      document.body.style.overflow = open ? "hidden" : "";
      if (open) {
        scrim = document.createElement("div");
        scrim.className = "nav-scrim";
        scrim.addEventListener("click", closeNav);
        document.body.appendChild(scrim);
      } else if (scrim) {
        scrim.remove();
        scrim = null;
      }
    });
  }

  /* ---- Dropdown menus (click on mobile, hover + click on desktop) ---- */
  var items = document.querySelectorAll(".nav__item");
  Array.prototype.forEach.call(items, function (item) {
    var btn = item.querySelector(".nav__link");
    if (!btn) return;

    btn.addEventListener("click", function (e) {
      e.preventDefault();
      var wasOpen = item.classList.contains("is-open");
      Array.prototype.forEach.call(items, function (i) { i.classList.remove("is-open"); });
      item.classList.toggle("is-open", !wasOpen);
      btn.setAttribute("aria-expanded", !wasOpen ? "true" : "false");
    });

    if (window.matchMedia("(min-width: 1150px)").matches) {
      item.addEventListener("mouseenter", function () { item.classList.add("is-open"); });
      item.addEventListener("mouseleave", function () { item.classList.remove("is-open"); });
    }
  });

  document.addEventListener("click", function (e) {
    if (!e.target.closest(".nav__item")) {
      Array.prototype.forEach.call(items, function (i) { i.classList.remove("is-open"); });
    }
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      Array.prototype.forEach.call(items, function (i) { i.classList.remove("is-open"); });
      closeNav();
    }
  });

  /* ---- Scroll reveal ---- */
  var reveals = document.querySelectorAll(".reveal");
  if (reveals.length && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -60px 0px", threshold: 0.08 });
    Array.prototype.forEach.call(reveals, function (el) { io.observe(el); });
  } else {
    Array.prototype.forEach.call(reveals, function (el) { el.classList.add("is-in"); });
  }

  /* ---- Quote form ----
     Static site: no backend. Two supported modes —
     1. Set FORM_ENDPOINT below to a POST URL (GoHighLevel inbound webhook,
        Formspree, Netlify function, etc.) and submissions post as JSON.
     2. Leave it empty and the form falls back to opening the visitor's
        mail client addressed to the business.
     See README.md → "Wiring up the quote form".                            */
  var FORM_ENDPOINT = ""; // <-- paste your GHL/Formspree webhook URL here

  var forms = document.querySelectorAll("form[data-quote-form]");
  Array.prototype.forEach.call(forms, function (form) {
    var status = form.querySelector(".form-status");
    var submit = form.querySelector('[type="submit"]');

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;

      var data = {};
      new FormData(form).forEach(function (v, k) { data[k] = v; });
      data.page = window.location.pathname;
      data.submitted_at = new Date().toISOString();

      function show(msg, ok) {
        if (!status) { window.alert(msg); return; }
        status.textContent = msg;
        status.className = "form-status " + (ok ? "is-ok" : "is-err");
      }

      if (!FORM_ENDPOINT) {
        var lines = Object.keys(data).map(function (k) { return k + ": " + data[k]; });
        window.location.href =
          "mailto:contact@wellspringswaters.com" +
          "?subject=" + encodeURIComponent("Free water test request — " + (data.name || "Website")) +
          "&body=" + encodeURIComponent(lines.join("\n"));
        show("Opening your email app to send the request. Prefer to talk? Call (636) 204-6233.", true);
        return;
      }

      if (submit) { submit.disabled = true; submit.dataset.label = submit.textContent; submit.textContent = "Sending…"; }

      fetch(FORM_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
      })
        .then(function (res) {
          if (!res.ok) throw new Error("Bad response");
          form.reset();
          show("Got it — we'll call you back shortly to book your free water test.", true);
        })
        .catch(function () {
          show("Something went wrong sending that. Please call or text (636) 204-6233 and we'll take care of you.", false);
        })
        .then(function () {
          if (submit) { submit.disabled = false; submit.textContent = submit.dataset.label || "Send"; }
        });
    });
  });

  /* ---- Current year in footer ---- */
  var years = document.querySelectorAll("[data-year]");
  Array.prototype.forEach.call(years, function (el) {
    el.textContent = new Date().getFullYear();
  });
})();
