/* EBTOOLS — buscador del catálogo.
   EBBuscar.buscar(productos, texto) -> { lista, aproximado }: ordenados por parecido; aproximado = no hubo nada que cumpla con todo lo escrito.
   Cada producto trae { nombre, tipos, corta, larga } desde campos(p), que lo pone quien lo usa.

   Se busca palabra por palabra, en cualquier orden, sin tildes, plurales ni género. Si nada cumple con todas:
   primero se perdona un error de tipeo y después se muestra lo que cumple con la mayoría. Si tampoco hay, no se muestra cualquier cosa. */
(function () {
  'use strict';

  /* Otros nombres para lo mismo. Al buscar se prueba lo escrito y también con el reemplazo. */
  var OTROS = [
    [/\b(moledora?s?|molinillos?|moler|molino (de|para) carne)\b/g, 'picadora'],
    [/\b(feteadora?s?|fetear|rebanadora?s?|fiambreras?|corta ?fiambres?|maquina (de|para) (cortar )?fiambres?)\b/g, 'cortadora fiambre'],
    [/\b(hamburgueseras?|medallon(es)?|medalloneras?)\b/g, 'formadora hamburguesa'],
    [/\b(choriceras?|salchicheras?|embuchadoras?|llenadoras?|embutir)\b/g, 'embutidora'],
    [/\bchurros?\b/g, 'churrera'],
    [/\bpela ?papas?\b/g, 'peladora papas'],
    [/\b(corta ?papas?|papas fritas|bastoneras?)\b/g, 'cortadora papas'],
    [/\b(jugu?eras?|jugos?|exprimir)\b/g, 'exprimidor'],
    [/\b(ablandadora?s?|ablandar)\b/g, 'tiernizador'],
    [/\brayador(a|es|as)?\b/g, 'rallador'],
    [/\bamasadoras? (de|para) carne\b/g, 'mezcladora carne'],
    [/\b(procesadoras?|cubeteadoras?|cubeteras?)\b/g, 'multiprocesadora'],
    [/\b(selladoras?|cerradoras?|precintadoras?)\b/g, 'clipeadora'],
    [/\b(engrampadoras?|engrapadoras?|grapadoras?|grampadoras?)\b/g, 'abrochadora'],
    [/\b(grampas?|grapas?|ganchos?|broches?|anillos?)\b/g, 'clips'],
    [/\bpistolas? (de|a) impacto\b/g, 'llave impacto'],
    [/\besmeril(adoras?)?\b/g, 'amoladora'],
    [/\bautomatico (de|del|para( el)?) compresor\b/g, 'presostato compresor'],
    [/\breloj(es)?\b/g, 'manometro'],
    [/\b(sopletes?|aerografos?) ?((de|para) pintar|pintura)?\b/g, 'pistola pintar'],
    [/\barenadoras?\b/g, 'arenar'],
    [/\b(proyectadoras?|salpicadoras?|revocar)\b/g, 'revocadora'],
    [/\b(pecheras?|mandil(es)?)\b/g, 'delantal'],
    [/\b(infladora?s?|medidor de aire)\b/g, 'inflar'],
    [/\b(graseras?|engrasar)\b/g, 'engrasadora'],
    [/\b(podadoras?|podar)\b/g, 'poda'],
    [/\b(vinas?|vinedos?|parras?)\b/g, 'vides'],
    [/\b(cedazos?|cribas?)\b/g, 'disco']
  ];
  var VACIAS = /^(de|del|la|las|el|los|un|una|unos|unas|y|o|a|al|en|con|para|por|que|se|mi|su|hacer|sirve|tipo|marca)$/;
  /* No dicen qué producto es: si viene otra palabra, no hace falta que estén. */
  var GENERICAS = /^(maquin|maquinari|equip|aparat|herramient|industrial|profesional|compr|comprar|vent|vender|preci|barat|nuev|necesit|busc|buscar|quier|hay|cual|mejor|mejore|casa|negoci|argentin)$/;
  var UNIDADES = { lt: 'litro', lts: 'litro', l: 'litro', litro: 'litro', litros: 'litro', kilo: 'kg', kilos: 'kg', kgs: 'kg', k: 'kg', mt: 'metro', mts: 'metro', metros: 'metro', milimetros: 'mm', milimetro: 'mm', centimetros: 'cm', volts: 'v', volt: 'v', watts: 'w', watt: 'w' };
  var PESO = { nombre: 10, tipos: 5, corta: 3, larga: 1 };

  function plano(s) {
    return String(s == null ? '' : s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/(\d)\.(\d{3})(?!\d)/g, '$1$2').replace(/(\d),(\d)/g, '$1.$2');
  }
  var esNumero = function (w) { return /^\d/.test(w); };
  /** Picadoras, picadora, picador -> picador. */
  function raiz(w) {
    if (esNumero(w)) return w;
    if (UNIDADES[w]) return UNIDADES[w];
    if (w.length > 3 && /[^s]s$/.test(w)) w = w.slice(0, -1);
    return w.length > 4 ? w.replace(/[aeo]$/, '') : w;
  }
  function palabras(s) { return (plano(s).match(/\d+\/\d+|\d+(?:\.\d+)?|[a-z]+/g) || []).map(raiz); }

  /** Lo escrito -> [{ raíces que hacen falta }]. */
  function pedido(texto) {
    var todas = palabras(texto).filter(function (w) { return !VACIAS.test(w) && (w.length > 1 || esNumero(w) || w === 'v'); });
    var utiles = todas.filter(function (w) { return !GENERICAS.test(w); });
    return (utiles.length ? utiles : todas).filter(function (w, n, l) { return l.indexOf(w) === n; });
  }

  /** ¿Se llega de una palabra a la otra con pocos cambios de letra? */
  function parecidas(a, b) {
    var tope = a.length >= 10 ? 2 : 1;  // más flojo que esto, "envasadora" trae engrasadoras
    if (a.length < 4 || a[0] !== b[0] || Math.abs(a.length - b.length) > tope) return false;
    var antes = [], fila = [], i, j;
    for (j = 0; j <= b.length; j++) fila[j] = j;
    var dos = [];
    for (i = 1; i <= a.length; i++) {
      dos = antes; antes = fila; fila = [i];
      for (j = 1; j <= b.length; j++) {
        fila[j] = Math.min(antes[j] + 1, fila[j - 1] + 1, antes[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) fila[j] = Math.min(fila[j], dos[j - 2] + 1);
      }
    }
    return fila[b.length] <= tope;
  }
  function calidad(q, w, tipeo) {
    if (q === w) return 1;
    if (esNumero(q) || esNumero(w)) return 0;
    if (q.length >= 3 && w.indexOf(q) === 0) return .8;
    if (w.length >= 5 && q.indexOf(w) === 0 && q.length - w.length <= 3) return .6;
    return tipeo && parecidas(q, w) ? .5 : 0;
  }

  var fichas = new WeakMap();
  function leer(p, campos) {
    var c = campos(p), firma = [c.nombre, c.tipos, (c.corta || '').length, (c.larga || '').length].join('|'), f = fichas.get(p);
    if (f && f.firma === firma) return f;
    f = { firma: firma, plano: plano(c.nombre) };
    for (var k in PESO) f[k] = palabras(c[k]);
    fichas.set(p, f);
    return f;
  }

  /** Puntos de una ficha para lo pedido, y cuántas palabras cumplió. */
  function puntuar(f, ps, tipeo) {
    var total = 0, cumple = 0, fuerte = false;
    ps.forEach(function (q, n) {
      var mejor = 0, lugar = -1;
      for (var k in PESO) {
        var enTitulo = k === 'nombre' || k === 'tipos';
        f[k].forEach(function (w, i) {
          var v = PESO[k] * calidad(q, w, tipeo && enTitulo);
          if (v > mejor) { mejor = v; lugar = k === 'nombre' ? i : -1; }
        });
      }
      if (!mejor) return;
      cumple++; total += mejor;
      if (mejor >= 2.5 && !esNumero(q)) fuerte = true;
      if (n === 0 && lugar >= 0) total += 6 / (1 + lugar);  // "Picadora…" antes que "Disco para picadora"
    });
    return { total: total, cumple: cumple, fuerte: fuerte };
  }

  function buscar(productos, texto, campos) {
    var base = plano(texto).trim(), otra = OTROS.reduce(function (t, o) { return t.replace(o[0], o[1]); }, base);
    var pedidos = [pedido(base)];
    if (otra !== base) pedidos.push(pedido(otra));
    pedidos = pedidos.filter(function (x) { return x.length; });
    if (!pedidos.length) return { lista: [], aproximado: false };

    function pasada(tipeo, alcanza) {
      var r = [], firme = false;
      productos.forEach(function (p, orden) {
        var f = leer(p, campos), mejor = 0;
        pedidos.forEach(function (ps) {
          var x = puntuar(f, ps, tipeo);
          if (!alcanza(x, ps)) return;
          firme = firme || x.fuerte;
          mejor = Math.max(mejor, x.total + (f.plano.indexOf(base) >= 0 ? 5 : 0));
        });
        if (mejor) r.push({ p: p, v: mejor, o: orden });
      });
      r.sort(function (a, b) { return b.v - a.v || a.o - b.o; });
      var l = r.filter(function (x) { return x.v >= r[0].v * .2; }).map(function (x) { return x.p; });  // sin los que apenas lo nombran al pasar
      l.firme = firme;
      return l;
    }
    var todas = function (x, ps) { return x.cumple === ps.length; };
    var lista = pasada(false, todas);
    if (lista.firme || pedidos[0].every(esNumero) && lista.length) return { lista: lista, aproximado: false };
    var flexible = pasada(true, todas);  // solo aparece perdido en alguna descripción: puede ser un error de tipeo
    if (flexible.firme) return { lista: flexible, aproximado: true };
    if (lista.length) return { lista: lista, aproximado: false };
    return { lista: pasada(true, function (x, ps) { return x.fuerte && x.cumple >= ps.length / 2; }), aproximado: true };
  }

  window.EBBuscar = { buscar: buscar, _: { raiz: raiz, pedido: pedido, parecidas: parecidas } };
})();
