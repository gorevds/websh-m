// PWA bearer-auth + PWA shell tests for websh.js and related assets.
//
// Static-source assertions: these check that websh.js contains the new
// auth surface (token issue/refresh/persistence and a fetch wrapper that
// injects Authorization on /api/* calls). Runtime behavior is exercised
// indirectly via test_connect.js, which loads the same file under jsdom
// and would fail if the wrapper broke the existing connect flow.
//
// Keep these assertions deliberately loose — we don't want to lock in a
// particular variable name or insertion point, just the contract.

const fs = require('fs');
const path = require('path');

const REPO = path.resolve(__dirname, '..', '..');
const js = fs.readFileSync(path.join(REPO, 'websh.js'), 'utf8');

let passed = 0, failed = 0, fails = [];
function ok(cond, msg) {
  if (cond) { passed++; }
  else { failed++; fails.push(msg); console.log('FAIL: ' + msg); }
}

ok(js.includes('/api/auth/token'),
   'websh.js calls /api/auth/token');
ok(/Authorization/.test(js) && /Bearer/.test(js),
   'websh.js sends Authorization: Bearer header');
ok(/localStorage\.setItem\(.*token/i.test(js)
   || /localStorage\.setItem\([^,]+,\s*[A-Za-z_$][\w$]*\)/.test(js),
   'websh.js persists token in localStorage');
ok(js.includes('/api/auth/refresh'),
   'websh.js handles token refresh');
// Wrapper must call the ORIGINAL fetch when retrying — otherwise a 401
// on refresh re-enters the wrapper and triggers infinite recursion.
ok(/_origFetch|originalFetch|nativeFetch|rawFetch/.test(js),
   'websh.js stashes the original fetch to avoid recursion');
ok(/WebshAuth/.test(js) || /loginWithCredentials/.test(js),
   'websh.js exposes loginWithCredentials');

// ── Task 22: manifest + iOS meta tags + green icon ─────────────────
const html = fs.readFileSync(path.join(REPO, 'index.html'), 'utf8');

ok(html.includes('rel="manifest"'),
   'manifest <link> present');
ok(html.includes('/assets/manifest.webmanifest'),
   'manifest href correct');
ok(html.includes('apple-mobile-web-app-capable'),
   'iOS PWA-capable meta present');
ok(html.includes('theme-color'),
   'theme-color meta present');

// Manifest must be valid JSON with required fields.
const manifest = JSON.parse(
  fs.readFileSync(path.join(REPO, 'assets', 'manifest.webmanifest'), 'utf8')
);
ok(manifest.name === 'websh-m', 'manifest name is websh-m');
ok(manifest.start_url && manifest.start_url.startsWith('/'), 'manifest has start_url');
ok(manifest.display === 'standalone', 'manifest display is standalone');
ok(Array.isArray(manifest.icons) && manifest.icons.length > 0, 'manifest has icons');

// apple-touch-icon link present
ok(html.includes('apple-touch-icon'), 'apple-touch-icon link present');

// ── Task 23: service worker with versioned offline app-shell ───────
const swSrc = fs.readFileSync(path.join(REPO, 'assets', 'service-worker.js'), 'utf8');

ok(swSrc.includes("addEventListener('install'"),
   'SW has install handler');
ok(swSrc.includes("addEventListener('activate'"),
   'SW has activate handler');
ok(swSrc.includes("addEventListener('fetch'"),
   'SW has fetch handler for offline app-shell');
ok(swSrc.includes('SW_VERSION') || swSrc.includes('CACHE_VERSION'),
   'SW has a versioned cache name');

// websh.js registers the service worker on load
const jsUpdated = fs.readFileSync(path.join(REPO, 'websh.js'), 'utf8');
ok(jsUpdated.includes('serviceWorker') && jsUpdated.includes('register'),
   'websh.js registers the service worker');

// ── Task 24: SW push handler with Open/Acknowledge actions ─────────
// Re-read swSrc to pick up push handler additions.
const swSrc2 = fs.readFileSync(path.join(REPO, 'assets', 'service-worker.js'), 'utf8');

ok(swSrc2.includes("addEventListener('push'"),
   'SW has push event handler');
ok(swSrc2.includes('showNotification'),
   'push handler shows a Notification');
ok(swSrc2.includes("'Open'") || swSrc2.includes('"Open"'),
   'notification has Open action');
ok(swSrc2.includes("'Acknowledge'") || swSrc2.includes('"Acknowledge"'),
   'notification has Acknowledge action');

// ── Task 25: notificationclick deep-link with Acknowledge handling ──
// Re-read swSrc to pick up notificationclick handler additions.
const swSrc3 = fs.readFileSync(path.join(REPO, 'assets', 'service-worker.js'), 'utf8');

ok(swSrc3.includes("addEventListener('notificationclick'"),
   'SW has notificationclick handler');
ok(swSrc3.includes('openWindow') || swSrc3.includes('focus'),
   'notificationclick focuses or opens a window');
ok(swSrc3.includes("'acknowledge'") || swSrc3.includes('"acknowledge"'),
   'notificationclick handles the acknowledge action explicitly');

// ── Task 26: mobile.css linked with media query ────────────────────
ok(html.includes('href="/assets/mobile.css"'),
   'mobile.css linked');
ok(html.match(/href="\/assets\/mobile\.css"[\s\S]*?media=/),
   'mobile.css has media query');

// ── Task 27: quick-reply bar with ARIA labels and Ctrl-latch ────────
const {JSDOM} = require('jsdom');
const quickJs = fs.readFileSync(path.join(REPO, 'assets', 'mobile-quickreply.js'), 'utf8');
const dom = new JSDOM(
  '<!doctype html><html><body><div id="mobile-quickreply"></div></body></html>',
  {runScripts: 'outside-only'},
);
const win = dom.window;
const sent = [];
win.websh_sendKey = s => sent.push(s);
win.eval(quickJs);
win.WebshQuickReply.init();
const bar = win.document.getElementById('mobile-quickreply');
ok(bar.children.length >= 6, 'bar has ≥6 buttons');
const tabBtn = [...bar.children].find(b => b.textContent === 'Tab');
ok(!!tabBtn.getAttribute('aria-label'), 'Tab button has aria-label');
tabBtn.click();
ok(sent.includes('\t'), 'Tab tap sends \\t');

sent.length = 0;
const ctrlBtn = [...bar.children].find(b => b.textContent === 'Ctrl');
ctrlBtn.click();
ok(ctrlBtn.classList.contains('latched'), 'Ctrl latches');
win.WebshQuickReply.handleNextChar('c');
ok(sent.includes(String.fromCharCode(3)), 'Ctrl+c sends 0x03');
ok(!ctrlBtn.classList.contains('latched'), 'latch clears after use');

// ── Task 28: websh.js wires quick-reply into xterm pipeline ────────
const jsSrc = fs.readFileSync(path.join(REPO, 'websh.js'), 'utf8');
ok(jsSrc.includes('websh_sendKey'),
   'websh.js exposes websh_sendKey');
ok(jsSrc.includes('WebshQuickReply.init'),
   'websh.js initialises the quick-reply bar');
ok(jsSrc.includes('WebshQuickReply.handleNextChar'),
   'websh.js routes keystrokes through latch check');

// ── Task 30: Per-session Notify toggle + SW focus-session listener ──
const jsSrc30 = fs.readFileSync(path.join(REPO, 'websh.js'), 'utf8');
ok(jsSrc30.includes('/notify-config'),
   'websh.js calls notify-config endpoint');
ok(jsSrc30.includes('WebshPush.subscribe'),
   'websh.js triggers subscribe when toggle enabled');
ok(jsSrc30.includes('on_hook'),
   'websh.js sends on_hook field');
ok(jsSrc30.includes('focus-session') || jsSrc30.includes('WebshPush.listen'),
   'websh.js listens for focus-session messages from SW');

// ── Task 31: Setup-push modal with Claude/Codex/Aider snippets ──────
ok(jsSrc30.includes('openPushSetupModal'),
   'modal opener exposed');
ok(jsSrc30.includes('/issue-secret'),
   'modal calls /api/sessions/<id>/issue-secret');
ok(jsSrc30.includes('Claude') && jsSrc30.includes('Codex'),
   'modal mentions Claude + Codex (Aider too)');
ok(jsSrc30.includes('Aider'),
   'modal mentions Aider');

// ── Task 29: push-subscription.js page-side helper ─────────────────
const pushSrc = fs.readFileSync(path.join(REPO, 'assets/push-subscription.js'), 'utf8');
ok(pushSrc.includes('Notification.requestPermission'),
   'requests notification permission');
ok(pushSrc.includes('pushManager'),
   'uses PushManager');
ok(pushSrc.includes('/api/push/vapid-key'),
   'fetches VAPID public key');
ok(pushSrc.includes('/api/push/subscribe'),
   'POSTs subscription to backend');
ok(pushSrc.includes('WebshPush'),
   'exposes window.WebshPush');

// ── Task 32: iOS install hint banner ────────────────────────────────
ok(jsSrc.includes('install-hint'),
   'websh.js has install-hint element id');
ok(jsSrc.includes('standalone') || jsSrc.includes('display-mode'),
   'detects PWA installed state');
ok(jsSrc.includes('sessionStorage'),
   'remembers dismissal for the session');
ok(jsSrc.includes('iPhone') || jsSrc.includes('iPad'),
   'has iOS detection');

console.log(`pwa-auth: ${passed} passed, ${failed} failed`);
if (failed) {
  console.log('failures:');
  fails.forEach(f => console.log('  - ' + f));
  process.exit(1);
}
