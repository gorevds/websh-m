// Page-side helpers for Web Push.
// Exposes window.WebshPush = { subscribe, unsubscribe, isSubscribed, listen }.
(function () {
  function b64urlToUint8(b64url) {
    const pad = '='.repeat((4 - b64url.length % 4) % 4);
    const b64 = (b64url + pad).replace(/-/g, '+').replace(/_/g, '/');
    const raw = atob(b64);
    const arr = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
    return arr;
  }

  async function reg() {
    if (!('serviceWorker' in navigator)) throw new Error('no_sw');
    return navigator.serviceWorker.ready;
  }

  async function subscribe() {
    if (Notification.permission !== 'granted') {
      const p = await Notification.requestPermission();
      if (p !== 'granted') throw new Error('permission_denied');
    }
    const r = await reg();
    const keyResp = await fetch('/api/push/vapid-key');
    if (!keyResp.ok) throw new Error('vapid_key_unavailable');
    const {public_key} = await keyResp.json();
    const sub = await r.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: b64urlToUint8(public_key),
    });
    const subscribeResp = await fetch('/api/push/subscribe', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(sub.toJSON()),
    });
    if (!subscribeResp.ok) throw new Error('subscribe_failed');
    return sub;
  }

  async function unsubscribe() {
    const r = await reg();
    const sub = await r.pushManager.getSubscription();
    if (!sub) return;
    await fetch('/api/push/subscribe', {
      method: 'DELETE',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({endpoint: sub.endpoint}),
    });
    await sub.unsubscribe();
  }

  async function isSubscribed() {
    const r = await reg();
    return !!(await r.pushManager.getSubscription());
  }

  function listen(onFocusSession) {
    if (!('serviceWorker' in navigator)) return;
    navigator.serviceWorker.addEventListener('message', (event) => {
      if (event.data && event.data.type === 'focus-session') {
        onFocusSession(event.data.session_id);
      }
    });
  }

  window.WebshPush = {subscribe, unsubscribe, isSubscribed, listen};
})();
