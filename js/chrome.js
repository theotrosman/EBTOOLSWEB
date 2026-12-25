/* EBTOOLS — header compartido en páginas sin main.js/producto.js
   (categorías, productos pre-renderizados, legales, 404):
   sombra al scrollear y menú hamburguesa en mobile. */
(function () {
  var navbar = document.getElementById('navbar');
  var toggle = document.getElementById('nav-toggle');
  var menu = document.getElementById('nav-menu');
  if (!navbar) return;
  // adornos de las fiestas (Navidad y Año Nuevo): se dejan de pedir solos después del 3 de enero
  if (Date.now() < Date.parse('2027-01-04T00:00:00-03:00')) {
    var fiestas = document.createElement('script'); fiestas.src = '/js/fiestas.js?v=1'; document.body.appendChild(fiestas);
  }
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
