// Quick-reply bar above the on-screen keyboard.
// window.websh_sendKey(str) is provided by the host page to forward to xterm.

(function () {
  var KEYS = [
    {label: 'Esc',  aria: 'Send Escape',           send: '\x1b'},
    {label: 'Ctrl', aria: 'Latch Control modifier', latch: 'ctrl'},
    {label: 'Tab',  aria: 'Send Tab',              send: '\t'},
    {label: '↑',    aria: 'Send arrow up',         send: '\x1b[A'},
    {label: '↓',    aria: 'Send arrow down',       send: '\x1b[B'},
    {label: '|',    aria: 'Send pipe character',   send: '|'},
  ];

  var latch = null;
  var buttons = {};

  function send(s) {
    if (typeof window.websh_sendKey === 'function') window.websh_sendKey(s);
  }
  function clearLatch() {
    latch = null;
    var vals = Object.keys(buttons);
    for (var i = 0; i < vals.length; i++) {
      buttons[vals[i]].classList.remove('latched');
    }
  }
  function handleNextChar(ch) {
    if (latch === 'ctrl') {
      var c = ch.toLowerCase();
      if (c >= 'a' && c <= 'z') {
        send(String.fromCharCode(c.charCodeAt(0) - 96));
        clearLatch();
        return true;
      }
    }
    clearLatch();
    return false;
  }

  function init() {
    var bar = document.getElementById('mobile-quickreply');
    if (!bar) return;
    bar.setAttribute('role', 'toolbar');
    bar.setAttribute('aria-label', 'Terminal quick reply');
    bar.innerHTML = '';
    for (var i = 0; i < KEYS.length; i++) {
      (function (k) {
        var btn = document.createElement('button');
        btn.textContent = k.label;
        btn.setAttribute('aria-label', k.aria);
        btn.setAttribute('type', 'button');
        btn.addEventListener('click', function () {
          if (k.latch) {
            if (latch === k.latch) clearLatch();
            else { clearLatch(); latch = k.latch; btn.classList.add('latched'); }
          } else {
            send(k.send); clearLatch();
          }
        });
        bar.appendChild(btn);
        buttons[k.label] = btn;
      })(KEYS[i]);
    }
  }

  window.WebshQuickReply = {init: init, handleNextChar: handleNextChar, _latch: function () { return latch; }};
})();
