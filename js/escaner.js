/* ===== EBTOOLS — ESCANEAR CON LA CÁMARA =====
   Escaner.abrir(texto => …) abre la cámara a pantalla completa y llama con lo que dice el QR; si devuelve un texto, lo muestra y sigue buscando.
   Usa el lector del celular si lo tiene (Android); si no (iPhone), jsQR, que se baja recién la primera vez que se escanea. */
const Escaner = (() => {
  const JSQR = ['https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.js', 'sha384-b5Ya4Bq3qCyz39m2ISh+4DxjAIljdeFwK/BsXLuj9gugaNwAcj/ia15fxNZL9Nlx'];
  let camara = null, vuelta = 0;
  const d = () => document.getElementById('escaner');
  const decir = t => { d().querySelector('p').textContent = t; };

  const cargarJsqr = () => window.jsQR ? Promise.resolve() : new Promise((ok, mal) => {
    const s = document.createElement('script'); s.src = JSQR[0]; s.integrity = JSQR[1]; s.crossOrigin = 'anonymous';
    s.onload = () => ok(); s.onerror = () => { s.remove(); mal(new Error('sin internet')); }; document.head.append(s);
  });
  async function lector() {
    if ('BarcodeDetector' in window && (await BarcodeDetector.getSupportedFormats()).includes('qr_code')) {
      const b = new BarcodeDetector({ formats: ['qr_code'] });
      return async v => (await b.detect(v))[0]?.rawValue || '';
    }
    await cargarJsqr();
    const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true });
    return async v => {  // alcanza con el cuadrado del medio, achicado: es más rápido y es donde está apuntando
      const lado = Math.min(v.videoWidth, v.videoHeight), n = c.width = c.height = Math.min(lado, 640);
      x.drawImage(v, (v.videoWidth - lado) / 2, (v.videoHeight - lado) / 2, lado, lado, 0, 0, n, n);
      return window.jsQR(x.getImageData(0, 0, n, n).data, n, n, { inversionAttempts: 'attemptBoth' })?.data || '';
    };
  }
  function cerrar() {
    vuelta++; camara?.getTracks().forEach(t => t.stop()); camara = null;
    if (d().open) d().close();
  }
  async function abrir(listo) {
    const yo_ = ++vuelta, v = d().querySelector('video');
    if (!d().open) d().showModal();
    d().classList.remove('mal'); decir('Abriendo la cámara…');
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw Object.assign(new Error(), { name: 'NotFoundError' });
      const [s, leer] = await Promise.all([navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } } }), lector()]);
      if (yo_ !== vuelta) return s.getTracks().forEach(t => t.stop());
      camara = s; v.srcObject = s; await v.play();
      decir('Apuntá al código');
      let ultimo = '';
      while (yo_ === vuelta) {
        const t = v.readyState >= 2 ? await leer(v).catch(() => '') : '';
        if (yo_ !== vuelta) return;
        if (t && t !== ultimo) { ultimo = t; navigator.vibrate?.(60); const error = listo(t); if (!error) return cerrar(); decir(error); }
        await new Promise(r => setTimeout(r, 120));
      }
    } catch (e) {
      if (yo_ !== vuelta) return;
      camara?.getTracks().forEach(t => t.stop()); camara = null;
      d().classList.add('mal');
      decir(e.name === 'NotAllowedError' ? 'La cámara está bloqueada. Tocá el candado o los ajustes del navegador, permití la cámara y probá de nuevo.' : e.name === 'NotFoundError' ? 'Este dispositivo no tiene cámara. Buscá el producto por el nombre.' : 'No se pudo abrir la cámara. Fijate que no la esté usando otra aplicación y probá de nuevo.');
    }
  }
  document.addEventListener('DOMContentLoaded', () => { d().addEventListener('click', e => { if (e.target.closest('button')) cerrar(); }); d().addEventListener('close', cerrar); });
  return { abrir, cerrar };
})();
