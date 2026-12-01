/* The charging page of a car: the charges (reported by the car) and the entries (the log) are two tabs under one card of figures. */
(function () {
  document.addEventListener('click', function (e) {
    var tab = e.target && e.target.closest && e.target.closest('[data-viewtab]');
    if (!tab) return;
    e.preventDefault();
    var key = tab.getAttribute('data-viewtab');
    Array.prototype.forEach.call(document.querySelectorAll('[data-viewtab]'), function (a) { a.classList.toggle('on', a === tab); });
    Array.prototype.forEach.call(document.querySelectorAll('[data-viewpane]'), function (p) { p.hidden = p.getAttribute('data-viewpane') !== key; });
  });
})();
