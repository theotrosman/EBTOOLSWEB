"""Uso: cine.py hoja clave… (muestras, 4 cuadros cada una) · cine.py video clave… (mp4 + tapa) · cine.py giro clave…"""
import sys, base64, subprocess, io, os, time, threading, http.server, functools
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
import imageio_ffmpeg
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); SAL = os.path.join(RAIZ, "assets", "3d"); modo, *claves = sys.argv[1:]
class S(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(S, directory=RAIZ)); threading.Thread(target=srv.serve_forever, daemon=True).start()
W, H = (480, 360) if modo == "hoja" else (800, 600)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=metal", "--enable-gpu"]); g = b.new_page(viewport={"width": W, "height": H}); err = []
    g.on("pageerror", lambda e: (err.append(str(e)), print("ERROR", e))); g.on("console", lambda m: m.type == "error" and print("consola:", m.text[:300]))
    g.goto(f"http://127.0.0.1:{srv.server_port}/taller3d/cine.html"); g.wait_for_function("window.listo", timeout=20000); g.evaluate("([w,h])=>abrirCine(w,h)", [W, H])
    todas = g.evaluate("LISTAS"); claves = [k for k in todas if not claves or any(k == c or (c.endswith("*") and k.startswith(c[:-1])) for c in claves)]
    foto = lambda t, n, paso, *a: base64.b64decode(g.evaluate("a=>tomar(...a)", [t, n, paso, *a]))
    if modo == "hoja":
        T4 = [.08, .34, .6, .86]; col = 2 if len(claves) > 5 else 1; fil = -(-len(claves) // col); w, h = 300, 225; o = Image.new("RGB", (col * (w * 4 + 12), fil * (h + 16)), "white"); d = ImageDraw.Draw(o)
        for i, k in enumerate(claves):
            try: g.evaluate("k=>montar(k)", k)
            except Exception as e: print(k, str(e)[:300]); continue
            for j, t in enumerate(T4): o.paste(Image.open(io.BytesIO(foto(t, 14, 0))).resize((w, h)), ((i % col) * (w * 4 + 12) + j * w, (i // col) * (h + 16) + 14))
            d.text(((i % col) * (w * 4 + 12) + 4, (i // col) * (h + 16) + 1), k, fill="black")
        o.save(os.path.join(AQUI, "muestra.png")); print(o.size, len(claves))
    elif modo in ("giro", "disco"):
        sal = SAL
        for k in claves:
            t0 = time.time(); g.evaluate("k=>montar(k)", k); t = g.evaluate("k=>C[k].tapa??.5", k)
            if modo == "disco":
                Image.open(io.BytesIO(foto(0, 60, 0, "image/png"))).convert("RGB").resize((520, 390), Image.LANCZOS).save(f"{sal}/{k}.webp", quality=84, method=6); print(k, flush=True); continue
            h = Image.new("RGB", (560 * 5, 420 * 4))
            for j in range(20):
                g.evaluate("a=>{window.GIRO=a}", (10 - j) * 5.5); h.paste(Image.open(io.BytesIO(foto(t, 24, 0))).resize((560, 420), Image.LANCZOS), (j % 5 * 560, j // 5 * 420))
            g.evaluate("window.GIRO=0"); h.save(f"{sal}/{k}-giro.webp", quality=66, method=5); print(f"{k}: {time.time()-t0:.1f}s {os.path.getsize(f'{sal}/{k}-giro.webp')//1024}K", flush=True)
    else:
        sal = SAL; ff = imageio_ffmpeg.get_ffmpeg_exe()
        for k in claves:
            t0 = time.time(); dur = g.evaluate("k=>montar(k)", k); fps = 25; N = round(dur * fps)
            q = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "28", "-preset", "slow", "-tune", "animation", "-movflags", "+faststart", "-an", f"{sal}/{k}.mp4"], stdin=subprocess.PIPE)
            for i in range(N): q.stdin.write(foto(i / N, 20, 1 / N))
            q.stdin.close(); q.wait(); fija = Image.open(io.BytesIO(foto(g.evaluate("k=>C[k].tapa??.5", k), 60, 0, "image/png"))).convert("RGB"); fija.save(f"{sal}/{k}.webp", quality=78, method=6); fija.resize((208, 156), Image.LANCZOS).save(f"{sal}/{k}-mini.webp", quality=74, method=6)
            print(f"{k}: {time.time()-t0:.1f}s mp4 {os.path.getsize(f'{sal}/{k}.mp4')//1024}K tapa {os.path.getsize(f'{sal}/{k}.webp')//1024}K", flush=True)
    b.close()
