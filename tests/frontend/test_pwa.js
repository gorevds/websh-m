// PWA bearer-auth tests for websh.js.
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

console.log(`pwa-auth: ${passed} passed, ${failed} failed`);
if (failed) {
  console.log('failures:');
  fails.forEach(f => console.log('  - ' + f));
  process.exit(1);
}
