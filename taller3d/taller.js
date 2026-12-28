// Estudio 3D para los stickers. x a la derecha, y para arriba, z hacia quien mira. La cara del QR está en z=0 y se ve sin deformar:
// la cámara mira derecho y corrida (como en la foto de arquitectura), así se ven también la tapa y el costado.
import * as T from 'https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js';
export { T };
export const PI = Math.PI, V = (x, y, z) => new T.Vector3(x, y, z);
let s = 7; export const semilla = k => { s = k; }; export const az = (a = 0, b = 1) => { s = (s * 16807) % 2147483647; return a + (b - a) * (s - 1) / 2147483646; };
const lz = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new T.CanvasTexture(c); t.anisotropy = 8; return t; };
const ruido = (n, fuerza, estira = 1) => { const t = lz(n, n, (x, w, h) => { const d = x.createImageData(w, h); for (let j = 0; j < h; j++) { let fila = Math.random(); for (let i = 0; i < w; i++) { const v = 128 + ((estira > 1 ? fila * .75 + Math.random() * .25 : Math.random()) - .5) * 255 * fuerza, k = (j * w + i) * 4; d.data[k] = d.data[k + 1] = d.data[k + 2] = v; d.data[k + 3] = 255; } } x.putImageData(d, 0, 0); }); t.wrapS = t.wrapT = T.RepeatWrapping; return t; };
const m = o => new T.MeshPhysicalMaterial({ side: T.DoubleSide, ...o });
const papel = ruido(256, .5), cepillo = ruido(512, .8, 8);
const conRep = (t, a, b) => { const c = t.clone(); c.repeat.set(a, b); c.needsUpdate = true; return c; };
export const M = {
  carton: m({ color: '#d29a5b', roughness: .92, bumpMap: conRep(papel, 2, 2), bumpScale: .25 }), cartonIn: m({ color: '#a8743d', roughness: 1 }), canto: m({ color: '#b98147', roughness: 1 }),
  acero: m({ color: '#e6e9ec', metalness: 1, roughness: .24 }), cepillado: m({ color: '#e0e3e7', metalness: 1, roughness: .36, roughnessMap: conRep(cepillo, 1, 1), bumpMap: conRep(cepillo, 1, 2), bumpScale: .04 }), espejo: m({ color: '#eef1f4', metalness: 1, roughness: .16 }), clip: m({ color: '#c3c9d0', metalness: 1, roughness: .3 }), fundido: m({ color: '#d5d9de', metalness: 1, roughness: .34, bumpMap: conRep(papel, 2, 2), bumpScale: .12 }), oscuro: m({ color: '#3a3e45', metalness: .85, roughness: .4 }),
  bronce: m({ color: '#d9a441', metalness: 1, roughness: .28 }), negro: m({ color: '#17191d', roughness: .42, clearcoat: .5, clearcoatRoughness: .3 }), goma: m({ color: '#1d1f23', roughness: .8 }), blanco: m({ color: '#ffffff', roughness: .55 }), etiqueta: m({ color: '#ffffff', roughness: .6, emissive: '#ffffff', emissiveIntensity: .12 }), crema: m({ color: '#fbe9cc', roughness: .6 }),
  rojo: m({ color: '#d3231b', roughness: .32, clearcoat: .8, clearcoatRoughness: .2 }), naranja: m({ color: '#f5761a', roughness: .32, clearcoat: .8, clearcoatRoughness: .2 }), verde: m({ color: '#1f9d4a', roughness: .32, clearcoat: .8, clearcoatRoughness: .2 }), azul: m({ color: '#1f73d1', roughness: .3, clearcoat: .8, clearcoatRoughness: .2 }), amarillo: m({ color: '#ffc21a', roughness: .35, clearcoat: .7, clearcoatRoughness: .2 }),
  carne: m({ color: '#c2322b', roughness: .38, clearcoat: .6, clearcoatRoughness: .35 }), carne2: m({ color: '#dc5a50', roughness: .4, clearcoat: .55, clearcoatRoughness: .35 }), grasa: m({ color: '#fbe3d6', roughness: .45, clearcoat: .4 }), jamon: m({ color: '#e98a84', roughness: .42, clearcoat: .5, clearcoatRoughness: .3 }), cascara: m({ color: '#8e3324', roughness: .55, bumpMap: conRep(papel, 4, 4), bumpScale: .5 }), madera: m({ color: '#a4622c', roughness: .55, clearcoat: .3 }), papa: m({ color: '#f3cf6b', roughness: .55 }), piel: m({ color: '#a9713a', roughness: .85, bumpMap: conRep(papel, 2, 2), bumpScale: .6 }), hoja: m({ color: '#3f9a3a', roughness: .5 }),
};
export const mat = (color, o = {}) => m({ color, roughness: .4, clearcoat: .5, clearcoatRoughness: .25, ...o });
// ---------- piezas ----------
export const poner = (g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { g.position.set(x, y, z); g.rotation.set(rx, ry, rz); return g; };
export const G = (...l) => { const g = new T.Group(); l.flat().forEach(x => x && g.add(x)); return g; };
export const malla = (geo, k) => { const o = new T.Mesh(geo, k); o.castShadow = o.receiveShadow = true; return o; };
/** Caja de cantos redondeados, por su esquina de abajo, a la izquierda y ADELANTE: x..x+w, y..y+h, z..z-d */
export function bloque(x, y, z, w, h, d, r, k, k2 = 6) {
  const n = k2 * 2 + 1, b = new T.BoxGeometry(1, 1, 1, n, n, n), p = b.attributes.position, no = b.attributes.normal, v = new T.Vector3(); r = Math.min(r, w / 2, h / 2, d / 2);
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const sx = Math.sign(v.x), sy = Math.sign(v.y), sz = Math.sign(v.z), e = .5 / n; const q = V(Math.max(0, Math.abs(v.x) - e) * sx, Math.max(0, Math.abs(v.y) - e) * sy, Math.max(0, Math.abs(v.z) - e) * sz);
    // cada vértice va a su esquina: la parte plana queda entre las dos hileras del medio
    const u = V(v.x, v.y, v.z).normalize(); no.setXYZ(i, u.x, u.y, u.z); p.setXYZ(i, sx * (w / 2 - r) + u.x * r, sy * (h / 2 - r) + u.y * r, sz * (d / 2 - r) + u.z * r); }
  b.computeBoundingSphere(); const o = malla(b, k); o.position.set(x + w / 2, y + h / 2, z - d / 2); return o;
}
export const cil = (r1, r2, h, k, seg = 64) => malla(new T.CylinderGeometry(r1, r2, h, seg), k);
/** Torneado: perfil [[radio, alto], …] alrededor de y */
export const torno = (perfil, k, seg = 96) => malla(new T.LatheGeometry(perfil.map(([a, b]) => new T.Vector2(a, b)), seg), k);
export const bola = (r, k) => malla(new T.SphereGeometry(r, 48, 32), k);
export const tubo = (pts, r, k, seg = 80, cerrado = false) => malla(new T.TubeGeometry(new T.CatmullRomCurve3(pts, cerrado, 'catmullrom', .5), seg, r, 20, cerrado), k);
export const aro = (R, r, k, arco = PI * 2) => malla(new T.TorusGeometry(R, r, 24, 96, arco), k);
export const forma = (pts, d, k, bisel = 0, huecos = []) => { const f = pts instanceof T.Shape ? pts : new T.Shape(pts.map(([a, b]) => new T.Vector2(a, b))); f.holes.push(...huecos); return malla(new T.ExtrudeGeometry(f, { depth: d, bevelEnabled: bisel > 0, bevelSize: bisel, bevelThickness: bisel, bevelSegments: 4, curveSegments: 48 }), k); };
export const redondo = (x, y, w, h, r) => { const f = new T.Shape(); f.moveTo(x + r, y); f.lineTo(x + w - r, y); f.absarc(x + w - r, y + r, r, -PI / 2, 0); f.lineTo(x + w, y + h - r); f.absarc(x + w - r, y + h - r, r, 0, PI / 2); f.lineTo(x + r, y + h); f.absarc(x + r, y + h - r, r, PI / 2, PI); f.lineTo(x, y + r); f.absarc(x + r, y + r, r, PI, PI * 1.5); return f; };
export const hueco = (x, y, r) => { const f = new T.Path(); f.absarc(x, y, r, 0, PI * 2, true); return f; };
/** La etiqueta blanca donde va el QR: [x, y, lado] con y desde abajo */
export const etiqueta = (x, y, l, r = 2.4, alto = .5, k = M.etiqueta) => window.TINTA || window.SOLO ? new T.Group() : poner(forma(redondo(x, y, l, l, r), alto * .5, k, alto * .25), 0, 0, -.02);
/** Una tripa entre dos puntos de una curva: gorda en el medio y finita en las puntas. */
export function tripa(curva, a, b, r, k, punta = .3) {
  const sub = new T.CatmullRomCurve3(Array.from({ length: 14 }, (_, i) => curva.getPointAt(Math.min(1, a + (b - a) * i / 13)))), N = 40, M2 = 24, g = new T.TubeGeometry(sub, N, 1, M2), p = g.attributes.position, v = V(0, 0, 0);
  for (let i = 0; i <= N; i++) { const c = sub.getPointAt(i / N), e = r * Math.max(.16, Math.pow(Math.sin(PI * Math.min(1, Math.max(0, i / N))), punta)); for (let j = 0; j <= M2; j++) { const q = i * (M2 + 1) + j; v.fromBufferAttribute(p, q).sub(c).multiplyScalar(e).add(c); p.setXYZ(q, v.x, v.y, v.z); } }
  g.computeVertexNormals(); return malla(g, k);
}
export const curva = (pts, cerrada = false) => new T.CatmullRomCurve3(pts, cerrada, 'catmullrom', .5);
/** Una bola despareja: papas, frutas, carne. */
export function bulto(r, k, sx = 1, sy = 1, sz = 1, raro = .08) { const g = new T.SphereGeometry(r, 40, 28), p = g.attributes.position, v = V(0, 0, 0), a = az(0, 9), b = az(0, 9); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const u = v.clone().normalize(), f = 1 + raro * (Math.sin(u.x * 3 + a) + Math.sin(u.y * 4 + b) * .7 + Math.sin(u.z * 3.4 + a * b) * .8); p.setXYZ(i, v.x * f * sx, v.y * f * sy, v.z * f * sz); } g.computeVertexNormals(); return malla(g, k); }
/** Un material con un dibujo hecho a mano en un lienzo de n x n. */
export const pintado = (n, f, o = {}) => { const t = lz(n, n, f); t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; return m({ map: t, roughness: .5, ...o }); };
let LOGO; export async function cargar() { const im = new Image(); im.src = '/assets/logo-ebtools.svg'; await im.decode(); LOGO = (tinta = '#16181c') => lz(1461, 300, x => { x.drawImage(im, 0, 0, 1461, 300); if (tinta !== '#16181c') { x.globalCompositeOperation = 'source-atop'; x.fillStyle = tinta; x.fillRect(330, 0, 1131, 300); } }); }
export const logo = (an, tinta) => { const t = LOGO(tinta); t.colorSpace = T.SRGBColorSpace; const o = new T.Mesh(new T.PlaneGeometry(an, an / 4.87), new T.MeshStandardMaterial({ map: t, transparent: true, roughness: .6, polygonOffset: true, polygonOffsetFactor: -4 })); o.receiveShadow = true; return o; };

// ---------- la foto ----------
const LADO = 1200;
let R, rt, suma, quad, qcam, qesc, env;
function ambiente() {
  const e = new T.Scene(); e.background = new T.Color(.16, .175, .2); const luz = (x, y, z, w, h, k, c = '#fff') => { const o = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(k), side: T.DoubleSide })); o.position.set(x, y, z); o.lookAt(0, 0, 0); e.add(o); };
  luz(-7, 4, 5, 3.4, 9, 13); luz(-3, 3, 9, 1.2, 8, 9); luz(7, 3, 4, 2, 9, 9); luz(3.6, 2, 9, .7, 7, 6); luz(0, 9, 1, 12, 5, 9); luz(0, 6.5, 8, 10, 1.4, 7); luz(0, -3, 9, 14, 3, .9, '#ffe6cc'); luz(0, -8, 0, 16, 16, .35, '#d9b48c'); luz(5, 3, -8, 9, 5, 4);
  const p = new T.PMREMGenerator(R); return p.fromScene(e, .02).texture;
}
export async function preparar() {
  R = new T.WebGLRenderer({ alpha: true, antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: true }); R.setPixelRatio(1); R.setSize(LADO, LADO); R.setClearColor(0, 0); R.shadowMap.enabled = true; R.shadowMap.type = T.PCFShadowMap; document.body.append(R.domElement);
  const o = { type: T.HalfFloatType, format: T.RGBAFormat, colorSpace: T.LinearSRGBColorSpace }; rt = new T.WebGLRenderTarget(LADO, LADO, { ...o, samples: 4 }); suma = new T.WebGLRenderTarget(LADO, LADO, { ...o, type: T.FloatType, depthBuffer: false });
  qcam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); qesc = new T.Scene(); quad = new T.Mesh(new T.PlaneGeometry(2, 2)); qesc.add(quad); env = ambiente(); await cargar();
}
const pasar = (t, k) => new T.ShaderMaterial({ uniforms: { t: { value: t }, k: { value: k } }, depthTest: false, depthWrite: false, transparent: true, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'uniform sampler2D t;uniform float k;varying vec2 u;void main(){gl_FragColor=texture2D(t,u)*k;}' });
const revelar = t => new T.ShaderMaterial({ uniforms: { t: { value: t } }, depthTest: false, transparent: true, blending: T.NoBlending, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `uniform sampler2D t;varying vec2 u;
  vec3 neutro(vec3 c){float s=.8-.04,d=.15;float x=min(c.r,min(c.g,c.b));float o=x<.08?x-6.25*x*x:.04;c-=o;float p=max(c.r,max(c.g,c.b));if(p<s)return c;float q=1.-s;float n=1.-q*q/(p+q-s);c*=n/p;float g=1.-1./(d*(p-n)+1.);return mix(c,vec3(n),g);}
  void main(){vec4 a=texture2D(t,u);
  // la sombra sola se apaga antes de llegar al borde, así no se nota dónde termina la imagen
  float solo=1.-smoothstep(.0,.02,max(a.r,max(a.g,a.b)));vec2 q=min(u,1.-u);float f=smoothstep(0.,.13,q.x)*smoothstep(0.,.1,q.y);a.a=mix(a.a,max(0.,a.a-.035)*f,solo);a.rgb=mix(a.rgb,vec3(0.),solo);
  vec3 c=a.a>0.?a.rgb/a.a:vec3(0.);c=neutro(c*1.0);c=mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));gl_FragColor=vec4(c*a.a,a.a);}` });
export const OJO = { x: 112, y: 168, z: 270 };
/** Encuadre: el cuadrado más chico donde entra todo el objeto, con un poco de aire. */
export function encuadrar(objeto) {
  const M = [-60, -60, 240]; foto(objeto, { piso: null, n: 2, marco: M }); const c = document.createElement('canvas'), w = 300; c.width = c.height = w; const x = c.getContext('2d'); x.drawImage(R.domElement, 0, 0, w, w); const d = x.getImageData(0, 0, w, w).data; let a = w, b = w, e = 0, f = 0;
  for (let i = 3; i < d.length; i += 4) if (d[i] > 30) { const p = (i >> 2) % w, q = Math.floor((i >> 2) / w); a = Math.min(a, p); e = Math.max(e, p); b = Math.min(b, q); f = Math.max(f, q); }
  const k = 240 / w, x1 = M[0] + a * k, x2 = M[0] + (e + 1) * k, y1 = M[1] + (w - f - 1) * k, y2 = M[1] + (w - b) * k, L = Math.max(x2 - x1, y2 - y1) * 1.045; return [(x1 + x2) / 2 - L / 2, (y1 + y2) / 2 - L / 2, L];
}
export function foto(objeto, { piso = 3, pared = null, n = 110, sombra = .36, ojo = OJO, marco = [0, 0, 100] } = {}) {
  const [mx, my, ml] = marco;
  const e = new T.Scene(); e.environment = env; e.environmentIntensity = .42; e.add(objeto);
  objeto.traverse(o => { if (o.material?.metalness > .5 && o.material.envMap !== env) { o.material.envMap = env; o.material.envMapIntensity = .92; o.material.needsUpdate = true; } });
  if (piso !== null) { const p = new T.Mesh(new T.PlaneGeometry(600, 600), new T.ShadowMaterial({ opacity: sombra })); p.rotation.x = -PI / 2; p.position.y = piso; p.receiveShadow = true; e.add(p); }
  if (pared !== null) { const p = new T.Mesh(new T.PlaneGeometry(600, 600), new T.ShadowMaterial({ opacity: sombra * .8 })); p.position.z = pared; p.receiveShadow = true; e.add(p); }
  const sol = new T.DirectionalLight('#fff4e4', 2.0), cielo = new T.DirectionalLight('#f1f5ff', 2.35), medio = V(48, 45, -20);
  for (const l of [sol, cielo]) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); Object.assign(l.shadow.camera, { left: -95, right: 95, top: 95, bottom: -95, near: 10, far: 520 }); l.shadow.bias = -.0006; l.shadow.normalBias = .22; l.shadow.radius = 2; l.target.position.copy(medio); e.add(l, l.target); }
  const cam = new T.PerspectiveCamera(); cam.position.set(ojo.x, ojo.y, ojo.z); const cerca = 40, lejos = 900, k = cerca / ojo.z;
  R.setRenderTarget(suma); R.setClearColor(0, 0); R.clear();
  for (let i = 0; i < n; i++) {
    const a = i * 2.39996, r = Math.sqrt((i + .5) / n); sol.position.copy(medio).add(V(-95 + Math.cos(a) * r * 62, 215 + Math.sin(a) * r * 40, 150 + Math.sin(a * 1.7) * r * 50));
    const b = i * 2.39996 * 1.618 + .7, h = Math.sqrt(1 - ((i * .61803) % 1) * .96), q = Math.sqrt(1 - h * h); cielo.position.copy(medio).add(V(Math.cos(b) * q, h, Math.sin(b) * q * .8 + .35).normalize().multiplyScalar(260));
    const dx = ((i * .7548777) % 1 - .5) / LADO * 100, dy = ((i * .5698403) % 1 - .5) / LADO * 100;
    cam.projectionMatrix.makePerspective((mx - ojo.x + dx) * k, (mx + ml - ojo.x + dx) * k, (my + ml - ojo.y + dy) * k, (my - ojo.y + dy) * k, cerca, lejos); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.updateMatrixWorld();
    R.setRenderTarget(rt); R.setClearColor(0, 0); R.clear(); R.render(e, cam);
    quad.material = pasar(rt.texture, 1 / n); R.autoClear = false; R.setRenderTarget(suma); R.render(qesc, qcam); R.autoClear = true;
  }
  quad.material = revelar(suma.texture); R.setRenderTarget(null); R.clear(); R.render(qesc, qcam);
  return R.domElement;
}

/** Para el dibujo en tinta: qué pieza es cada punto, para dónde mira, a qué distancia está y si es oscura. Sin luces ni suavizado. */
export function capas(objeto, marco, L = 1800) {
  const e = new T.Scene(), ojo = OJO, [mx, my, ml] = marco; e.add(objeto); const cam = new T.PerspectiveCamera(); cam.position.set(ojo.x, ojo.y, ojo.z); const cerca = 40, k = cerca / ojo.z; cam.projectionMatrix.makePerspective((mx - ojo.x) * k, (mx + ml - ojo.x) * k, (my + ml - ojo.y) * k, (my - ojo.y) * k, cerca, 900); cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); cam.updateMatrixWorld();
  const v = new T.WebGLRenderTarget(L, L, { type: T.FloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter }), sal = []; let id = 0;
  const vs = 'varying vec3 n;varying float z;varying float ins;void main(){vec4 p=vec4(position,1.);vec3 m=normal;ins=0.;\n#ifdef USE_INSTANCING\np=instanceMatrix*p;m=mat3(instanceMatrix)*m;ins=mod(float(gl_InstanceID),2.);\n#endif\nvec4 q=modelViewMatrix*p;n=normalize(normalMatrix*m);z=-q.z;gl_Position=projectionMatrix*q;}';
  const viejos = []; objeto.traverse(o => { if (!o.isMesh) return; viejos.push([o, o.material]); const c = o.material.color || new T.Color(1, 1, 1), lum = o.material.map ? 1 : .3 * c.r + .59 * c.g + .11 * c.b, texto = o.material.map && o.geometry.type === 'PlaneGeometry'; id++;
    o.material = new T.ShaderMaterial({ uniforms: { id: { value: id }, osc: { value: lum < .05 ? 1 : 0 } }, side: T.DoubleSide, vertexShader: vs, fragmentShader: 'uniform float id;uniform float osc;varying vec3 n;varying float z;varying float ins;uniform float cual;void main(){vec3 m=normalize(gl_FrontFacing?n:-n);gl_FragColor=vec4(m.x,m.y,floor(id*2.+ins)+osc*.5,z);}' }); if (texto) o.visible = false; });
  R.setRenderTarget(v); R.setClearColor(0, 0); R.clear(); R.render(e, cam); const d = new Float32Array(L * L * 4); R.readRenderTargetPixels(v, 0, 0, L, L, d); R.setRenderTarget(null); viejos.forEach(([o, m]) => { o.material = m; o.visible = true; }); v.dispose();
  const b = new Uint8Array(d.buffer); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode.apply(null, b.subarray(i, i + 32768)); return btoa(s);
}

// ---------- el cine: escenas que se mueven, con cámara de verdad y desenfoque de movimiento ----------
let W, H, set;
export async function abrir(w, h) {
  W = w; H = h; R = new T.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); R.setPixelRatio(1); R.setSize(w, h); R.shadowMap.enabled = true; R.shadowMap.type = T.PCFShadowMap; document.body.append(R.domElement);
  const o = { type: T.HalfFloatType, format: T.RGBAFormat, colorSpace: T.LinearSRGBColorSpace }; rt = new T.WebGLRenderTarget(w, h, { ...o, samples: 4 }); suma = new T.WebGLRenderTarget(w, h, { ...o, type: T.FloatType, depthBuffer: false });
  qcam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); qesc = new T.Scene(); quad = new T.Mesh(new T.PlaneGeometry(2, 2)); qesc.add(quad); env = ambiente(); await cargar(); pinta = revelarCine(suma.texture); junta = pasar(rt.texture, 1);
}
let pinta, junta;
const revelarCine = t => new T.ShaderMaterial({ uniforms: { t: { value: t }, fondo: { value: new T.Vector3() }, luz: { value: new T.Vector2(.5, .52) }, velo: { value: 1 } }, depthTest: false, blending: T.NoBlending, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `uniform sampler2D t;uniform vec3 fondo;uniform vec2 luz;uniform float velo;varying vec2 u;
  vec3 neutro(vec3 c){float s=.8-.04,d=.15;float x=min(c.r,min(c.g,c.b));float o=x<.08?x-6.25*x*x:.04;c-=o;float p=max(c.r,max(c.g,c.b));if(p<s)return c;float q=1.-s;float n=1.-q*q/(p+q-s);c*=n/p;float g=1.-1./(d*(p-n)+1.);return mix(c,vec3(n),g);}
  void main(){vec4 a=texture2D(t,u);a*=velo;vec3 c=a.a>0.?a.rgb/a.a:vec3(0.);c=neutro(c);c=mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));
  float r=length((u-luz)*vec2(1.,.8));vec3 f=fondo*(1.05-.17*smoothstep(.1,.85,r));f=min(f,vec3(1.));gl_FragColor=vec4(mix(f,c,clamp(a.a,0.,1.)),1.);}` });
/** def: { fondo, cam: [giro°, alto°, lejos, x, y, z], hacer() → { o, cada(t), cuadro(t) } } */
/** La cámara que se mueve sola: planos = [[momento, [giro, alto, lejos, x, y, z]], …]. Entre uno y otro va suave; dos en el mismo momento es un corte */
const seguirPlanos = (L, base) => t => { let i = 0; while (i < L.length - 1 && L[i + 1][0] <= t) i++; const [t0, a] = L[i], [t1, b] = L[i + 1] || L[i], x = t1 > t0 ? Math.min(1, Math.max(0, (t - t0) / (t1 - t0))) : 0, k = x * x * (3 - 2 * x); return base.map((q, n) => { const u = (a || base)[n], v = (b || base)[n]; return u + (v - u) * k - q; }); };
export function montar(def) {
  s = 7; const { o, cada, cuadro, cam: sigue } = def.hacer(), seguir = def.planos ? seguirPlanos(def.planos, def.cam) : sigue, e = new T.Scene(), [ga, el, d, x, y, z] = def.cam, blanco = V(x, y, z); e.environment = env; e.environmentIntensity = .42; e.add(o);
  if (def.piso !== null) { const p = new T.Mesh(new T.PlaneGeometry(1400, 1400), new T.ShadowMaterial({ opacity: def.sombra ?? .3 })); p.rotation.x = -PI / 2; p.position.y = def.piso ?? 0; p.receiveShadow = true; e.add(p); }
  if (def.pared !== undefined) { const p = new T.Mesh(new T.PlaneGeometry(1400, 1400), new T.ShadowMaterial({ opacity: .26 })); p.position.z = def.pared; p.receiveShadow = true; e.add(p); }
  const sol = new T.DirectionalLight('#fff4e4', 2.0), cielo = new T.DirectionalLight('#f1f5ff', 2.35);
  for (const l of [sol, cielo]) { l.castShadow = true; l.shadow.mapSize.set(1536, 1536); const q = def.area ?? 120; Object.assign(l.shadow.camera, { left: -q, right: q, top: q, bottom: -q, near: 10, far: 620 }); l.shadow.bias = -.0007; l.shadow.normalBias = .26; l.shadow.radius = 2; l.target.position.copy(blanco); e.add(l, l.target); }
  if (def.abajo) { const l = new T.DirectionalLight('#fff4e4', def.abajo); l.position.set(60, -200, 160); e.add(l, new T.HemisphereLight('#ffffff', '#ffe2b0', def.abajo * .4)); }
  const c = new T.PerspectiveCamera(26, W / H, 20, 1600), F = { naranja: '#f98a2c', amarillo: '#ffbd1f', crema: '#f6e3c6', cielo: '#bfe0f2', verde: '#bfe09a', gris: '#dfe3e8' }[def.fondo] || def.fondo, k = new T.Color(F).convertLinearToSRGB(); pinta.uniforms.fondo.value.set(k.r, k.g, k.b);
  set = { e, sol, cielo, c, blanco, cada, cuadro, def, seguir, ga, el, d };
}
const metales = o => o.traverse(x => { for (const q of [x.material].flat()) if (q?.metalness > .5 && q.envMap !== env) { q.envMap = env; q.envMapIntensity = .92; q.needsUpdate = true; } });
export function tomar(t, n = 20, paso = 0) {
  const { e, sol, cielo, c, cada, cuadro, def, seguir } = set, b0 = set.blanco; cuadro?.(t); metales(e);
  R.setRenderTarget(suma); R.setClearColor(0, 0); R.clear(); junta.uniforms.k.value = 1 / n; quad.material = junta;
  for (let i = 0; i < n; i++) {
    const tt = t + paso * (i / n - .5) * .55; cada?.(Math.min(1, Math.max(0, tt)));
    const [ga, el, d, bx = 0, by = 0, bz = 0] = seguir ? seguir(tt) : [0, 0, 0], g = (set.ga + ga) * PI / 180, h = (set.el + el) * PI / 180, D = set.d + d, blanco = V(b0.x + bx, b0.y + by, b0.z + bz); c.position.set(blanco.x + Math.sin(g) * Math.cos(h) * D, blanco.y + Math.sin(h) * D, blanco.z + Math.cos(g) * Math.cos(h) * D); c.lookAt(blanco);
    const a = i * 2.39996, r = Math.sqrt((i + .5) / n), q = V(-95 + Math.cos(a) * r * 62, 215 + Math.sin(a) * r * 40, 150 + Math.sin(a * 1.7) * r * 50).applyAxisAngle(V(0, 1, 0), g * .7); sol.position.copy(sol.target.position).add(q);
    const b = i * 2.39996 * 1.618 + .7, u = Math.sqrt(1 - ((i * .61803) % 1) * .96), w = Math.sqrt(1 - u * u); cielo.position.copy(cielo.target.position).add(V(Math.cos(b) * w, u, Math.sin(b) * w * .8 + .35).normalize().multiplyScalar(260).applyAxisAngle(V(0, 1, 0), g * .7));
    c.setViewOffset(W, H, (i * .7548777) % 1 - .5, (i * .5698403) % 1 - .5, W, H); c.updateMatrixWorld();
    R.setRenderTarget(rt); R.setClearColor(0, 0); R.clear(); R.render(e, c); R.autoClear = false; R.setRenderTarget(suma); R.render(qesc, qcam); R.autoClear = true;
  }
  const vel = def.velo ? Math.min(1, Math.max(0, Math.min(t / def.velo, (1 - t) / def.velo))) : 1; pinta.uniforms.velo.value = vel * vel * (3 - 2 * vel);
  quad.material = pinta; R.setRenderTarget(null); R.clear(); R.render(qesc, qcam); return R.domElement;
}
