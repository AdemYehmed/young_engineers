/* Young Engineers — scripts du site public (aucun script inline : compatible CSP) */
(function () {
  "use strict";
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Menu mobile
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a") && nav.classList.contains("open")) {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  // Apparition douce au défilement (sans JS ou avec animations réduites : tout est visible)
  var items = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && items.length && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("in"); io.unobserve(entry.target); }
      });
    }, { threshold: 0.12 });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add("in"); });
  }

  // Formulaire d'inscription
  var form = document.getElementById("register-form");
  if (form) {
    var msg = { required: form.dataset.msgRequired, email: form.dataset.msgEmail, phone: form.dataset.msgPhone };
    form.querySelectorAll("input, select, textarea").forEach(function (el) {
      el.addEventListener("invalid", function () {
        var v = el.validity;
        if (v.valueMissing || v.tooShort) { el.setCustomValidity(msg.required); }
        else if (v.typeMismatch) { el.setCustomValidity(msg.email); }
        else if (v.patternMismatch) { el.setCustomValidity(msg.phone); }
      });
      var reset = function () { el.setCustomValidity(""); };
      el.addEventListener("input", reset);
      el.addEventListener("change", reset);
    });
    // novalidate est posé pour les messages serveur : on valide au clic pour garder la validation du navigateur
    form.addEventListener("submit", function (e) {
      if (!form.checkValidity()) { e.preventDefault(); form.reportValidity(); return; }
      var btn = form.querySelector('button[type="submit"]');
      if (btn) { btn.disabled = true; btn.textContent = form.dataset.msgSending || btn.textContent; }
    });

    // Photo : aperçu + réduction (max 1280 px, JPEG) avant l'envoi, pour qu'une photo de téléphone passe vite
    var photo = document.getElementById("f-photo");
    var preview = document.getElementById("photo-preview");
    if (photo && window.FileReader) {
      photo.addEventListener("change", function () {
        var file = photo.files && photo.files[0];
        if (!file) { if (preview) { preview.hidden = true; } return; }
        var reader = new FileReader();
        reader.onload = function () {
          var img = new Image();
          img.onload = function () {
            if (preview) { preview.src = reader.result; preview.hidden = false; }
            var scale = Math.min(1, 1280 / Math.max(img.width, img.height));
            if (scale === 1 && file.size < 900 * 1024) { return; }
            var canvas = document.createElement("canvas");
            canvas.width = Math.round(img.width * scale); canvas.height = Math.round(img.height * scale);
            canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
            canvas.toBlob(function (blob) {
              if (!blob || !window.DataTransfer || typeof File !== "function") { return; }
              try {
                var dt = new DataTransfer();
                dt.items.add(new File([blob], "photo.jpg", { type: "image/jpeg" }));
                photo.files = dt.files;
              } catch (e) { /* on garde le fichier d'origine */ }
            }, "image/jpeg", 0.85);
          };
          img.onerror = function () { if (preview) { preview.hidden = true; } };
          img.src = reader.result;
        };
        reader.readAsDataURL(file);
      });
    }

    // Groupe de l'enfant selon l'âge choisi
    var age = document.getElementById("f-age");
    var hint = document.getElementById("group-hint");
    if (age && hint) {
      var sync = function () {
        var n = parseInt(age.value, 10), shown = false;
        hint.querySelectorAll(".gh").forEach(function (g) {
          var hit = n >= parseInt(g.dataset.min, 10) && n <= parseInt(g.dataset.max, 10);
          g.hidden = !hit; shown = shown || hit;
        });
        hint.classList.toggle("show", shown);
      };
      age.addEventListener("change", sync);
      sync();
    }

    var summary = document.getElementById("error-summary");
    if (summary) { summary.focus(); }
  }

  // Célébration après l'inscription : confettis (désactivés si animations réduites)
  var party = document.querySelector("[data-celebrate]");
  if (party && !reduce) {
    var canvas = document.createElement("canvas");
    canvas.className = "confetti";
    canvas.setAttribute("aria-hidden", "true");
    document.body.appendChild(canvas);
    var ctx = canvas.getContext("2d");
    var w = canvas.width = window.innerWidth, h = canvas.height = window.innerHeight;
    var colors = ["#ff8a1f", "#2fd3e0", "#ffffff", "#1b5fe0", "#ffd166"];
    var pieces = [];
    for (var i = 0; i < 150; i++) {
      pieces.push({
        x: Math.random() * w, y: -20 - Math.random() * h * 0.6, r: 4 + Math.random() * 6,
        c: colors[i % colors.length], vy: 2 + Math.random() * 4, vx: -2 + Math.random() * 4,
        rot: Math.random() * 6.28, vr: -0.2 + Math.random() * 0.4
      });
    }
    var start = null;
    var frame = function (ts) {
      if (start === null) { start = ts; }
      var t = ts - start;
      ctx.clearRect(0, 0, w, h);
      pieces.forEach(function (p) {
        p.x += p.vx; p.y += p.vy; p.rot += p.vr; p.vy += 0.03;
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
        ctx.fillStyle = p.c; ctx.fillRect(-p.r, -p.r / 2, p.r * 2, p.r);
        ctx.restore();
      });
      if (t < 4200) { requestAnimationFrame(frame); } else { canvas.remove(); }
    };
    requestAnimationFrame(frame);
  }
})();
