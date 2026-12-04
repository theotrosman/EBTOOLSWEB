/* EBTOOLS — header compartido en páginas sin main.js/producto.js
   (categorías, productos pre-renderizados, legales, 404):
   sombra al scrollear y menú hamburguesa en mobile. */
(function () {
  var navbar = document.getElementById('navbar');
  var toggle = document.getElementById('nav-toggle');
  var menu = document.getElementById('nav-menu');
  if (!navbar) return;
  var onScroll = function () { navbar.classList.toggle('scrolled', window.scrollY > 30); };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (toggle && menu) {
    toggle.addEventListener('click', function () {
      var open = menu.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    menu.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () { menu.classList.remove('open'); });
    });
  }
})();
