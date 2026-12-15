"""Completa el texto de los cursos que llegaron sin temario o sin resultados.

Pide la página pública de cada curso, respetando robots.txt, sin iniciar sesión
y sin saltar controles. Si la página se arma en el navegador, la abre una vez
con Chrome sin ventana. El texto queda en data/intermedio/cursos/paginas.json,
que no se publica: solo sirve de evidencia para leer qué enseña cada curso.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import urllib.robotparser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

from . import config, rea
from .texto import normalizar

DIR = config.INTERMEDIO / "cursos"
PAGINAS = DIR / "paginas.json"
AGENTE = "Mozilla/5.0 (compatible; validador-de-enlaces)"
CHROME = [Path("C:/Program Files/Google/Chrome/Application/chrome.exe")]
MINIMO = 400  # menos texto que esto: la página no dijo nada útil
BLOQUEO = re.compile(r"just a moment|client challenge|incapsula|access denied|captcha|verify you are human|pagina web bloqueada")
SESION = re.compile(r"login|signin|sign-in|/auth|acceso-usuario", re.I)


def _texto(html: str) -> str:
    from bs4 import BeautifulSoup

    s = BeautifulSoup(html, "html.parser")
    for t in s(["script", "style", "noscript", "nav", "footer", "header", "svg", "form", "iframe"]):
        t.decompose()
    lineas, vistas = [], set()
    for x in s.get_text("\n").splitlines():
        x = " ".join(x.split())
        if len(x) > 2 and x not in vistas:
            vistas.add(x)
            lineas.append(x)
    return "\n".join(lineas)


def _robots(url: str, cache: dict) -> bool:
    p = urlparse(url)
    if p.netloc not in cache:
        rp = urllib.robotparser.RobotFileParser()
        try:
            pet = urllib.request.Request(f"{p.scheme}://{p.netloc}/robots.txt", headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(pet, timeout=15) as r:
                rp.parse(r.read(300_000).decode("utf-8", "ignore").splitlines())
        except urllib.error.HTTPError as e:
            rp.parse(["User-agent: *", "Disallow: /"] if e.code in (401, 403) else [])
        except Exception:
            rp.parse([])
        cache[p.netloc] = rp
    return cache[p.netloc].can_fetch(AGENTE, url)


def _chrome(url: str) -> str:
    exe = next((c for c in CHROME if c.exists()), None)
    if not exe:
        return ""
    perfil = tempfile.mkdtemp(prefix="temario_")
    try:
        r = subprocess.run([str(exe), "--headless=new", "--disable-gpu", f"--user-data-dir={perfil}", "--no-first-run",
                            "--virtual-time-budget=12000", "--dump-dom", url], capture_output=True, timeout=60)
        return r.stdout.decode("utf-8", "ignore")
    except subprocess.TimeoutExpired:
        return ""
    finally:
        shutil.rmtree(perfil, ignore_errors=True)


def _una(url: str, cache: dict) -> dict:
    if not _robots(url, cache):
        return {"estado": "robots.txt no lo permite", "texto": ""}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept-Language": "es"}), timeout=25) as r:
            final, tipo, cuerpo = r.geturl(), r.headers.get("Content-Type", ""), r.read(3_000_000)
    except Exception as e:
        return {"estado": f"no abrió ({getattr(e, 'code', type(e).__name__)})", "texto": ""}
    if SESION.search(final) and not SESION.search(url):
        return {"estado": "pide iniciar sesión", "texto": ""}
    if "html" not in tipo:
        return {"estado": "no es una página", "texto": ""}
    t, via = _texto(cuerpo.decode("utf-8", "ignore")), "directa"
    if len(t) < MINIMO:
        t, via = _texto(_chrome(url)), "navegador"
    if BLOQUEO.search(normalizar(t[:600])):
        return {"estado": "bloquea la consulta automática", "texto": ""}
    return {"estado": "leída" if len(t) >= MINIMO else "sin contenido útil", "via": via, "texto": t[:20_000]}


def direccion(c: dict) -> str:
    """Dónde leer el temario: en la página del aliado cuando Academia solo redirige a ella."""
    return c["url_aliado"] or c["url"]


def completar() -> dict:
    cursos = json.loads((rea.REA / "cursos.json").read_text(encoding="utf-8"))
    hechas = json.loads(PAGINAS.read_text(encoding="utf-8")) if PAGINAS.exists() else {}
    por_sitio = defaultdict(list)
    for c in cursos:
        u = direccion(c)
        if not (c["contenidos"] and c["resultados_aprendizaje"]) and u not in hechas:
            por_sitio[urlparse(u).netloc].append(u)
    robots: dict = {}

    def sitio(urls):
        sal = {}
        for u in dict.fromkeys(urls):
            sal[u] = _una(u, robots)
            time.sleep(1.5)  # un sitio a la vez y despacio
        return sal

    with ThreadPoolExecutor(8) as ex:
        for s in ex.map(sitio, sorted(por_sitio.values(), key=len, reverse=True)):
            hechas.update(s)
    # texto idéntico en varias direcciones: es la portada o un aviso, no el curso
    rep = Counter(v["texto"] for v in hechas.values() if v["texto"])
    for v in hechas.values():
        if v["texto"] and rep[v["texto"]] > 1:
            v["estado"], v["texto"] = "misma página para varios cursos", ""
    DIR.mkdir(parents=True, exist_ok=True)
    PAGINAS.write_text(json.dumps(hechas, ensure_ascii=False, indent=0), encoding="utf-8")
    return dict(Counter(v["estado"] for v in hechas.values()))
