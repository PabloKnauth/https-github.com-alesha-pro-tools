// Graba navegación real de la tienda (móvil) cuadro a cuadro: desplazamiento suave + toques visibles.
const { chromium, devices } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2]; const which = process.argv[3];
const FPS = 30;
const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const CLIPS = {
  home: { url: '/', dur: 22, keys: [[0, 0], [1.2, 0], [7, 1350], [8.5, 1350], [15, 2900], [16.5, 2900], [22, 4300]] },
  cats: { url: '/', dur: 16, anchor: 'categor', keys: [[0, -60], [1.5, -60], [6, 380], [7.5, 380], [12, 900], [16, 1200]], taps: [[7.0, 0.27, 0.45]] },
  blusas: { url: '/collections/blusas', dur: 24, keys: [[0, 0], [1.2, 0], [8, 1500], [9.5, 1500], [17, 3200], [18.5, 3200], [24, 4600]] },
  vestidos: { url: '/collections/vestidos', dur: 24, keys: [[0, 0], [1.2, 0], [8, 1500], [9.5, 1500], [17, 3200], [18.5, 3200], [24, 4600]] },
  prod: { url: '/products/202229', dur: 16, keys: [[0, 0], [2.5, 0], [7, 520], [10, 520], [16, 1300]], taps: [[3.0, 0.5, 0.35]], sizeTap: 8.2 },
};
(async () => {
  const b = await chromium.launch({ proxy: { server: process.env.HTTPS_PROXY } });
  const c = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  for (const name of which.split(',')) {
    const C = CLIPS[name]; const p = await c.newPage();
    await p.goto('https://tienda.vestidospinky.com' + C.url, { waitUntil: 'networkidle', timeout: 90000 }).catch(() => {});
    await p.waitForTimeout(3000); await p.waitForLoadState('load').catch(() => {});
    for (let r = 0; r < 4; r++) { try { await p.addStyleTag({ content: '::-webkit-scrollbar{display:none} html{scroll-behavior:auto!important} #shopify-chat{display:none!important}' }); break; } catch (e) { await p.waitForTimeout(2500); } }
    // carga perezosa: recorrer toda la página una vez
    const H = await p.evaluate(() => document.body.scrollHeight);
    for (let y = 0; y < H; y += 500) { await p.evaluate(y => window.scrollTo(0, y), y); await p.waitForTimeout(120); }
    await p.waitForTimeout(1500);
    let base = 0;
    if (C.anchor) base = await p.evaluate(a => { const el = [...document.querySelectorAll('h1,h2,h3')].find(e => e.textContent.toLowerCase().includes(a)); return el ? el.getBoundingClientRect().top + window.scrollY : 0; }, C.anchor);
    // indicador de toque
    await p.evaluate(() => { const d = document.createElement('div'); d.id = '__tap'; d.style.cssText = 'position:fixed;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;background:rgba(255,255,255,0.55);border:2px solid rgba(0,0,0,0.25);box-shadow:0 2px 10px rgba(0,0,0,0.25);z-index:2147483647;pointer-events:none;opacity:0'; document.body.appendChild(d); });
    fs.mkdirSync(`${OUT}/${name}`, { recursive: true });
    const N = Math.round(C.dur * FPS); const K = C.keys;
    let sized = false;
    for (let i = 0; i < N; i++) {
      const t = i / FPS; let y = K[K.length - 1][1];
      for (let k = 0; k < K.length - 1; k++) if (t >= K[k][0] && t < K[k + 1][0]) { const u = (t - K[k][0]) / (K[k + 1][0] - K[k][0]); y = K[k][1] + (K[k + 1][1] - K[k][1]) * ease(u); break; }
      let tap = null; for (const [tt, x, yy] of (C.taps || [])) if (t >= tt - 0.25 && t < tt + 0.45) tap = [x, yy, (t - tt + 0.25) / 0.7];
      if (C.sizeTap && t >= C.sizeTap - 0.25 && t < C.sizeTap + 0.45) {
        const r = await p.evaluate(() => { const el = [...document.querySelectorAll('fieldset label, .product-form__input label')][1]; if (!el) return null; const q = el.getBoundingClientRect(); return [(q.left + q.width / 2) / innerWidth, (q.top + q.height / 2) / innerHeight]; });
        if (r) { tap = [r[0], r[1], (t - C.sizeTap + 0.25) / 0.7]; if (!sized && t >= C.sizeTap) { sized = true; await p.evaluate(() => { const el = [...document.querySelectorAll('fieldset label, .product-form__input label')][1]; el && el.click(); }); } }
      }
      await p.evaluate(([y, tap]) => { window.scrollTo(0, y); const d = document.getElementById('__tap');
        if (tap) { const s = tap[2]; d.style.left = tap[0] * innerWidth + 'px'; d.style.top = tap[1] * innerHeight + 'px'; d.style.opacity = s < 0.35 ? s / 0.35 : Math.max(0, 1 - (s - 0.35) / 0.65); d.style.transform = `scale(${s < 0.35 ? 1.25 - s * 0.7 : 1 + (s - 0.35) * 0.9})`; }
        else d.style.opacity = 0; }, [base + y, tap]);
      if (C.sizeTap && !sized) {}
      await p.screenshot({ path: `${OUT}/${name}/${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 92 });
    }
    console.log(name, 'ok', base); await p.close();
  }
  await b.close();
})();
