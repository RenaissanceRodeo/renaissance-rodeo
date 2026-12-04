// Renaissance Rodeo site: small helpers only. The signup itself is /signup.js.
(function () {
  // Header video: the wide cut on computers, the portrait one on phones (about 1 MB each).
  // The photo stays for data savers, reduced motion, or if the video can't play.
  var v = document.querySelector('.hero video');
  var saver = navigator.connection && navigator.connection.saveData;
  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (v && !saver && !still) {
    v.src = window.matchMedia('(min-width: 761px)').matches ? v.getAttribute('data-wide') : v.getAttribute('data-phone');
    v.addEventListener('playing', function () { v.hidden = false; }, {once: true});
    var p = v.play(); if (p && p.catch) p.catch(function () {});
  }
})();
