# Taller 3D

Acá se dibujan las animaciones de "Cómo se usa" (los videos de `assets/3d`). No se publica en la web: es para cambiarlas o sumar nuevas.

- `cine.js`: lo básico (tiempos, chorros, picadoras). Cada escena es `esc(nombre, fondo, cámara, segundos, cómo se arma)`.
- `cine_g.js` y `cine_h.js`: gastronomía · `cine_n.js`: neumáticas · `cine_x.js`: ruedas, grasa, mangueras y repuestos · `cine_c.js`: construcción y agro · `cine_y.js`: protección, limpieza y pasos comunes · `cine_p.js`: los pasos propios de cada máquina (cargar clips, llenar, prender) · `cine_d.js`: los pasos que muestran la máquina de cada ficha (aceitar, lavar, desinfectar).
- `taller.js`: materiales, piezas, luces y cámara · `escenas.js`: piezas sueltas.

Hace falta Python con `playwright`, `pillow` e `imageio-ffmpeg`. Desde esta carpeta:

    python3 cine.py hoja picar embutir     # muestra.png con cuatro momentos de cada una, para mirar rápido
    python3 cine.py video picar            # assets/3d/picar.mp4, su foto fija y la miniatura

Las animaciones enseñan a usar la máquina: tienen que mostrar la secuencia de verdad, en orden, y de cerca donde pasa lo importante (`planos` mueve la cámara). Antes de dibujar una, compararla con las fotos del producto.

Qué escena va en cada producto y en cada paso: `scripts/animaciones.py`. Ahí también está `FASES`: el texto que se lee sobre el dibujo en cada momento, y que hace durar el video lo justo para leerlo. Después, `python3 scripts/prerender.py` rehace las fichas.
- `TRAMOS` en `scripts/animaciones.py`: un paso puede mostrar solo una parte del dibujo principal (de qué momento a qué momento), con su propio cartel.
