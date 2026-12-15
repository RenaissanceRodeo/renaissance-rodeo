// Renaissance Rodeo site: small helpers only. The signup itself is /signup.js.
(function () {
  // Header video: the wide cut on computers, the portrait one on phones (about 4 MB and 1.4 MB).
  // The photo stays for data savers, reduced motion, or if the video can't play.
  var v = document.querySelector('.hero video');
  var saver = navigator.connection && navigator.connection.saveData;
  var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (v && !saver && !still) {
    v.src = window.matchMedia('(min-width: 761px)').matches ? v.getAttribute('data-wide') : v.getAttribute('data-phone');
    // The video is slightly see-through, so the photo behind it has to go once it plays.
    v.addEventListener('playing', function () { v.hidden = false; document.querySelector('.hero img.poster').hidden = true; }, {once: true});
    var p = v.play(); if (p && p.catch) p.catch(function () {});
  }
  // The top bar is see-through, without the name, until the big logo has scrolled away (without this script it is always solid).
  var logo = document.querySelector('.hero .logo'), bar = document.querySelector('.bar');
  if (logo && bar && window.IntersectionObserver) {
    new IntersectionObserver(function (e) { bar.classList.toggle('at-top', e[e.length - 1].isIntersecting); }, {rootMargin: '-84px 0px 0px 0px'}).observe(logo);
  }
  // Footer names open the team card.
  var dlg = document.getElementById('team');
  if (dlg && dlg.showModal) {
    document.querySelectorAll('a[data-person]').forEach(function (l) {
      l.addEventListener('click', function (e) {
        e.preventDefault();
        dlg.showModal();
        var person = document.getElementById(l.getAttribute('data-person'));
        dlg.querySelectorAll('.person').forEach(function (x) { x.classList.toggle('on', x === person); });
        if (person) person.scrollIntoView({block: 'nearest'});
      });
    });
    // Tap outside the card closes it.
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  }
})();
