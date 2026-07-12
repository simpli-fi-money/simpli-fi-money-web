/* Guilloché engraving — the rosette lattice of banknotes, certificates
   and stock instruments, drawn with layered hypotrochoids. Decorative,
   static (CSS fades it in), theme-aware. No continuous animation. */
(function () {
  "use strict";
  var canvas = document.getElementById("guilloche");
  if (!canvas) return;
  var ctx = canvas.getContext("2d");
  if (!ctx) return;

  // Nested rosettes: [R, r, d(as fraction of scale), radiusFrac, passes]
  var FIGURES = [
    { R: 11, r: 4, d: 0.62, rad: 0.98, alpha: 0.5, lw: 0.7, passes: 3 },
    { R: 9,  r: 5, d: 0.5,  rad: 0.72, alpha: 0.42, lw: 0.7, passes: 3 },
    { R: 7,  r: 3, d: 0.7,  rad: 0.46, alpha: 0.55, lw: 0.75, passes: 2 },
    { R: 5,  r: 2, d: 0.66, rad: 0.24, alpha: 0.6, lw: 0.8, passes: 1 }
  ];

  function brass() {
    var v = getComputedStyle(document.documentElement).getPropertyValue("--brass").trim();
    return v || "#a9772f";
  }

  function traceHypo(cx, cy, scale, R, r, d, rot) {
    var diff = R - r;
    var ratio = diff / r;
    // revolutions needed to close ~ r / gcd(R,r); use r directly (safe upper bound)
    var revs = r;
    var steps = Math.max(600, revs * 220);
    var k = d; // pen distance as fraction of r, scaled below
    ctx.beginPath();
    for (var i = 0; i <= steps; i++) {
      var t = (i / steps) * revs * 2 * Math.PI;
      var x = diff * Math.cos(t) + r * k * Math.cos(ratio * t + rot);
      var y = diff * Math.sin(t) - r * k * Math.sin(ratio * t + rot);
      // normalize: max radius ~ diff + r*k
      var s = scale / (diff + r * k);
      var px = cx + x * s;
      var py = cy + y * s;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.stroke();
  }

  function ring(cx, cy, radius, lw, alpha) {
    ctx.globalAlpha = alpha;
    ctx.lineWidth = lw;
    ctx.beginPath();
    ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.stroke();
  }

  function draw() {
    var rect = canvas.getBoundingClientRect();
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.max(1, Math.round(rect.width));
    var h = Math.max(1, Math.round(rect.height));
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    var cx = w / 2, cy = h / 2;
    var base = Math.min(w, h) / 2;
    var color = brass();
    ctx.strokeStyle = color;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";

    // faint guide rings — the certificate seal border
    ring(cx, cy, base * 0.995, 1, 0.28);
    ring(cx, cy, base * 0.955, 0.7, 0.18);
    ring(cx, cy, base * 0.5, 0.7, 0.16);

    // rosette figures
    for (var f = 0; f < FIGURES.length; f++) {
      var fig = FIGURES[f];
      var scale = base * fig.rad;
      ctx.lineWidth = fig.lw;
      for (var p = 0; p < fig.passes; p++) {
        ctx.globalAlpha = fig.alpha * (1 - p * 0.16);
        var rot = (p / fig.passes) * (Math.PI / fig.R);
        traceHypo(cx, cy, scale, fig.R, fig.r, fig.d, rot);
      }
    }
    ctx.globalAlpha = 1;
  }

  var raf = null;
  function schedule() {
    if (raf) cancelAnimationFrame(raf);
    raf = requestAnimationFrame(draw);
  }

  draw();
  window.addEventListener("resize", schedule, { passive: true });

  // redraw on theme change (brass token shifts)
  var mo = new MutationObserver(schedule);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", schedule);
    else if (mq.addListener) mq.addListener(schedule);
  }
  // fonts can shift layout/metrics; redraw once ready
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
})();
