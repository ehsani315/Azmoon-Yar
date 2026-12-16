(function () {
  var DELIMITERS = [
    { left: '$$', right: '$$', display: true },
    { left: '\\[', right: '\\]', display: true },
    { left: '\\(', right: '\\)', display: false },
    { left: '$', right: '$', display: false }
  ];

  var rendering = false;

  function render(root) {
    if (rendering || !window.renderMathInElement) return;
    rendering = true;
    try {
      window.renderMathInElement(root || document.body, {
        delimiters: DELIMITERS,
        throwOnError: false,
        errorColor: '#dc2626',
        ignoredTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code', 'option'],
        ignoredClasses: ['katex', 'katex-display']
      });
    } catch (e) {
      // A malformed formula should never break the page.
      if (window.console) console.warn('math render failed', e);
    } finally {
      rendering = false;
    }
  }

  window.renderMath = render;

  document.addEventListener('DOMContentLoaded', function () { render(document.body); });
  document.addEventListener('alpine:initialized', function () { render(document.body); });

  // Alpine swaps content (modals, question navigation), so re-render after DOM updates.
  var timer = null;
  var observer = new MutationObserver(function (mutations) {
    if (rendering) return;
    for (var i = 0; i < mutations.length; i++) {
      var target = mutations[i].target;
      if (target && target.closest && target.closest('.katex')) continue;
      clearTimeout(timer);
      timer = setTimeout(function () { render(document.body); }, 80);
      return;
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  });
})();
