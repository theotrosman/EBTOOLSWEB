# Taller 3D

Acá se dibujan las animaciones de "Cómo se usa" (los videos de `assets/3d`). No se publica en la web: es para cambiarlas o sumar nuevas.

- `cine.js`: lo básico (tiempos, chorros, picadoras). Cada escena es `esc(nombre, fondo, cámara, segundos, cómo se arma)`.
- `cine_g.js` y `cine_h.js`: gastronomía · `cine_n.js`: neumáticas · `cine_x.js`: ruedas, grasa, mangueras y repuestos · `cine_c.js`: construcción y agro · `cine_y.js`: protección, limpieza y pasos comunes · `cine_d.js`: los pasos que muestran la máquina de cada ficha (aceitar, lavar, desinfectar).
- `taller.js`: materiales, piezas, luces y cámara · `escenas.js`: piezas sueltas.

Hace falta Python con `playwright`, `pillow` e `imageio-ffmpeg`. Desde esta carpeta:

    python3 cine.py hoja picar embutir     # muestra.png con cuatro momentos de cada una, para mirar rápido
    python3 cine.py video picar            # assets/3d/picar.mp4, su foto fija y la miniatura
    python3 cine.py giro picar             # assets/3d/picar-giro.webp, para girarla con el dedo

Qué escena va en cada producto y en cada paso: `scripts/animaciones.py`. Después, `python3 scripts/prerender.py` rehace las fichas.
