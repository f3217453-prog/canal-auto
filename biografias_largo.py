"""
Biografias largas (5-10 min, 16:9) para un canal faceless. Usa mindblown.py como motor (subida, registro, GitHub).

DISENO "DATOS REALES" (sin Wikipedia):
  1. Gemini con Google Search investiga al personaje y devuelve hechos concretos + las paginas que uso.
  2. El codigo DESCARGA esas paginas y comprueba por su cuenta cada hecho: solo pasa si sus cifras, fechas y nombres
     aparecen en >= 2 dominios fiables DISTINTOS (Britannica, BBC, Reuters, AP, federaciones, .gov/.edu...).
     Wikipedia, wikis de fans, redes y blogs estan bloqueados como fuente.
  3. El guion se escribe SOLO con los hechos confirmados. Cada frase cita los hechos que usa y el codigo comprueba que
     sus numeros y nombres salen de esos hechos. Sin citas inventadas ni cifras nuevas.
  4. Si no hay suficientes hechos confirmados, NO se publica (se pasa a otro personaje).
  5. El video se sube en privado y se programa 24 h despues (REVISION_HORAS) para que lo revises con la tabla de hechos.

Ningun sistema garantiza un 100 % ni un 99 % de acierto: esto reduce mucho el error, pero la revision humana sigue
siendo la ultima barrera. Ver el resumen de cada ejecucion (pestana Summary) con cada afirmacion y sus fuentes.
"""
import os
os.environ.setdefault("REVISION_HORAS", "24")   # revision humana por defecto
import re
import io
import sys
import json
import time
import html
import random
import asyncio
import datetime
import unicodedata
from urllib.parse import urlparse, quote

import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import mindblown as mb
from personajes import P as PERSONAJES

ANCHO, ALTO, FPS = 1920, 1080, int(os.environ.get("FPS_LARGO", "24"))
MIN_FUENTES = int(os.environ.get("MIN_FUENTES", "2"))             # dominios distintos que deben confirmar un hecho
MIN_HECHOS = int(os.environ.get("MIN_HECHOS", "22"))              # hechos confirmados para poder escribir el guion
MIN_PALABRAS = int(os.environ.get("MIN_PALABRAS", "700"))         # ~5 min de voz
MAX_DIBUJOS = int(os.environ.get("MAX_DIBUJOS", "18"))
SOLO_DOSSIER = os.environ.get("SOLO_DOSSIER", "1").strip() != "0"  # 1 = no usa Gemini para investigar: solo personajes con dossier
MIN_HECHOS_DOSSIER = int(os.environ.get("MIN_HECHOS_DOSSIER", "18"))
CARPETA_DOSSIER = os.environ.get("CARPETA_DOSSIER", "investigaciones")
SEG_POR_IMAGEN = float(os.environ.get("SEG_POR_IMAGEN", "7.5"))
VOZ_LARGO = os.environ.get("VOZ_LARGO", "en-US-AndrewNeural")
SUBIR = os.environ.get("SUBIR", "1").strip() != "0"
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
UA = {"User-Agent": "Mozilla/5.0 (compatible; BiografiasBot/1.0; +https://github.com/f3217453-prog/canal-auto)"}

# ---------------------------------------------------------------- fuentes fiables
FIABLES = (
    "britannica.com", "bbc.com", "bbc.co.uk", "reuters.com", "apnews.com", "nytimes.com", "theguardian.com",
    "washingtonpost.com", "wsj.com", "npr.org", "espn.com", "si.com", "fifa.com", "uefa.com", "olympics.com",
    "olympedia.org", "nba.com", "basketball-reference.com", "nfl.com", "mlb.com", "atptour.com", "wtatennis.com",
    "formula1.com", "fia.com", "transfermarkt.com", "rsssf.org", "nobelprize.org", "nasa.gov", "si.edu",
    "smithsonianmag.com", "loc.gov", "archives.gov", "history.com", "biography.com", "forbes.com", "bloomberg.com",
    "time.com", "newyorker.com", "economist.com", "ft.com", "cnbc.com", "guinnessworldrecords.com",
    "grammy.com", "rollingstone.com", "billboard.com", "oscars.org", "imdb.com", "royal.uk", "nationalgeographic.com",
    "nature.com", "science.org", "mathshistory.st-andrews.ac.uk", "fcbarcelona.com", "realmadrid.com",
    "manutd.com", "juventus.com", "psg.fr", "mlssoccer.com",
)
BLOQUEADOS = ("wikipedia.org", "wikimedia.org", "wikidata.org", "fandom.com", "wikia.com", "reddit.com", "quora.com",
              "medium.com", "blogspot.", "wordpress.", "pinterest.", "tiktok.", "facebook.", "instagram.", "twitter.com",
              "x.com", "youtube.com", "youtu.be", "tumblr.", "substack.", "answers.com", "wikihow.com")


def dominio(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def dominio_fiable(url_o_host: str) -> bool:
    host = dominio(url_o_host) if "/" in url_o_host else url_o_host.lower()
    if not host or any(b in host for b in BLOQUEADOS):
        return False
    if any(host == d or host.endswith("." + d) for d in FIABLES):
        return True
    return host.endswith((".gov", ".edu", ".gov.uk", ".ac.uk", ".gob.es", ".gob.mx"))


def dominio_base(host: str) -> str:
    """Un solo 'dominio' por sitio (news.bbc.co.uk y www.bbc.com cuentan como bbc)."""
    partes = host.split(".")
    if len(partes) >= 3 and partes[-2] in ("co", "com", "gov", "ac", "org") and len(partes[-1]) == 2:
        return partes[-3]
    return partes[-2] if len(partes) >= 2 else host


# ---------------------------------------------------------------- texto y comprobaciones
def _sin_acentos(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def _norm(s: str) -> str:
    s = _sin_acentos(str(s)).lower()
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    return re.sub(r"[^a-z0-9.% ]+", " ", s)


def numeros(s: str) -> set:
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", str(s))
    return {n.rstrip(".") for n in re.findall(r"\d+(?:\.\d+)?", t)}


_COMUNES = set("""the a an he she it they his her their its in on at after before when while during as but and or so if then
this that these those there here from with without of for to by into over under also later once now today yet still
january february march april may june july august september october november december monday tuesday wednesday
thursday friday saturday sunday i we you what why how who where one two three""".split())


def nombres(s: str) -> set:
    """Palabras con mayuscula que no son la primera de la frase ni palabras comunes."""
    out = set()
    for frase in re.split(r"(?<=[.!?])\s+|\n", str(s)):
        palabras = re.findall(r"[A-Za-zÀ-ÿ][\wÀ-ÿ'’\-]*", frase)
        for i, w in enumerate(palabras):
            if w[0].isupper() and (i > 0 or w.isupper() and len(w) > 1):
                n = _norm(w).strip().rstrip("s") if _norm(w).strip() not in _COMUNES else ""
                if n and n not in _COMUNES and len(n) > 2:
                    out.add(_norm(w).strip())
    return {n for n in out if n and n not in _COMUNES}


def _palabras_clave(s: str) -> set:
    return {w for w in _norm(s).split() if len(w) > 4 and w not in _COMUNES}


def _apellido(nombre: str) -> str:
    limpio = re.sub(r"\(.*?\)|\bJr\.?\b", "", nombre).split()
    return _norm(limpio[-1]).strip() if limpio else ""


def confirma(hecho: str, paginas: dict, persona: str) -> list:
    """Dominios (distintos) cuyas paginas contienen TODAS las cifras del hecho y casi todos sus nombres."""
    nums, noms, claves = numeros(hecho), nombres(hecho), _palabras_clave(hecho)
    ap = _apellido(persona)
    ok = []
    for dom, pag in paginas.items():
        txt = pag["norm"]
        if ap and ap not in txt:
            continue
        if any(not re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d])", txt) for n in nums):
            continue
        if noms:
            cubiertos = sum(1 for n in noms if n in txt)
            if cubiertos / len(noms) < 0.8:
                continue
        if not nums and not noms:
            if not claves or sum(1 for w in claves if w in txt) / len(claves) < 0.7:
                continue
        ok.append(dom)
    return ok


RIESGO_VIVOS = re.compile(
    r"\b(allegedly|alleged|accus\w*|rumou?rs?|scandal\w*|lawsuit\w*|sued|arrest\w*|divorc\w*|affair\w*|abus\w*|assault\w*|"
    r"rape\w*|cancer|illness\w*|disease\w*|addict\w*|rehab\w*|bankrupt\w*|net worth|tax (?:evasion|fraud)|investigat\w*|"
    r"convict\w*|prison|jail\w*|controvers\w*|girlfriend|boyfriend|wife|husband|married|marriage|pregnan\w*|"
    r"children|son|daughter|suicide|overdose|depress\w*|therapy|lawsuits?)\b", re.I)
RIESGO_TODOS = re.compile(r"\b(suicide|overdose|rape\w*|assault\w*|sexual\w*|abus\w*)\b", re.I)


def hecho_riesgoso(texto: str, vivo: bool) -> bool:
    return bool((RIESGO_VIVOS if vivo else RIESGO_TODOS).search(texto))


# ---------------------------------------------------------------- 1) investigacion con fuentes reales
def _gemini_busqueda(prompt: str, max_tokens: int = 8192) -> dict:
    """Gemini + Google Search. Devuelve el texto y las paginas que Gemini uso (groundingChunks)."""
    body = {"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens}}
    for modelo in mb.MODELOS_GEMINI:
        try:
            r = None
            for intento in range(3):
                r = requests.post(mb.GEMINI_URL.format(modelo=modelo, clave=mb.GEMINI_API_KEY), json=body, timeout=180)
                if r.status_code != 429 or intento == 2:
                    break
                print(f"Aviso busqueda ({modelo}): 429, espero {30 * (intento + 1)} s y reintento", flush=True)
                time.sleep(30 * (intento + 1))
            if r.status_code != 200:
                motivo = ""
                try:
                    motivo = str(r.json().get("error", {}).get("message", ""))[:400]
                except Exception:
                    motivo = r.text[:400]
                motivo = motivo.replace(mb.GEMINI_API_KEY, "***")
                print(f"Aviso busqueda ({modelo}): HTTP {r.status_code} -> {motivo}", flush=True)
                continue
            cand = (r.json().get("candidates") or [{}])[0]
            texto = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", [])).strip()
            chunks = [c.get("web", {}) for c in cand.get("groundingMetadata", {}).get("groundingChunks", [])]
            if texto:
                return {"texto": texto, "chunks": [c for c in chunks if c.get("uri")]}
        except Exception as e:
            print(f"Aviso busqueda ({modelo}): {mb._limpio(e)}", flush=True)
    return {"texto": "", "chunks": []}


def _texto_de_html(h: str) -> str:
    h = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h))


def descargar_paginas(chunks: list, maximo: int = 24) -> dict:
    """{dominio_base: {url, norm}} de las paginas FIABLES que Gemini uso. Una por dominio (la mas larga)."""
    paginas = {}
    for c in chunks[:maximo * 2]:
        try:
            r = requests.get(c["uri"], headers=UA, timeout=20, allow_redirects=True)
            url = r.url
            if r.status_code != 200 or not dominio_fiable(url):
                continue
            if "html" not in r.headers.get("Content-Type", "html").lower():
                continue
            texto = _texto_de_html(r.text)[:120_000]
            if len(texto) < 800:
                continue
            base = dominio_base(dominio(url))
            if base not in paginas or len(texto) > len(paginas[base]["texto"]):
                paginas[base] = {"url": url, "texto": texto, "norm": _norm(texto)}
        except Exception:
            continue
    print(f"Paginas fiables descargadas: {len(paginas)} ({', '.join(sorted(paginas))})", flush=True)
    return paginas


PROMPT_INVESTIGAR = """Research {nombre} using Google Search. Prefer primary or official sources and major news/reference outlets
(Britannica, BBC, Reuters, AP, official federations and league sites, Nobel Prize, NASA, universities, government archives).
Do NOT use Wikipedia, fan wikis, social media, forums or blogs.

Write 45 distinct, concrete, verifiable facts about {nombre}'s life and career, in chronological order, ONE per line starting with "- ".
Each fact must be a single sentence with a precise date, place, number, title, award or documented event.
Include: birth and early life, how they started, first big break, key achievements with exact figures, the biggest professional
setback or hardest period, where they stand today (or how their life ended and their legacy), and one or two of their most
discussed professional decisions.
{extra}
Never write an opinion, a quote, a rumour or a fact you are not sure about. If you cannot verify something, leave it out."""

EXTRA_VIVOS = ("{nombre} is alive: write ONLY professional and public facts (career, results, business, public decisions). "
               "No private life, family, relationships, health, money rumours, legal matters, accusations or controversies.")
EXTRA_FALLECIDOS = ("Keep it family-friendly: no graphic details of death, no sexual content, no unproven rumours. "
                    "Mention how the life ended in one neutral sentence only if it is well documented.")


def investigar(nombre: str, vivo: bool):
    """Devuelve (hechos_confirmados, paginas). Cada hecho: {id, texto, fuentes:[dominios]}."""
    extra = (EXTRA_VIVOS if vivo else EXTRA_FALLECIDOS).format(nombre=nombre)
    res = _gemini_busqueda(PROMPT_INVESTIGAR.format(nombre=nombre, extra=extra))
    lineas = [re.sub(r"^[-*\d.\s]+", "", l).strip() for l in res["texto"].splitlines() if l.strip().startswith(("-", "*"))]
    lineas = [l for l in lineas if 25 <= len(l) <= 400]
    print(f"Hechos propuestos: {len(lineas)} | paginas citadas por Gemini: {len(res['chunks'])}", flush=True)
    paginas = descargar_paginas(res["chunks"])
    hechos, descartados = [], 0
    for l in lineas:
        if hecho_riesgoso(l, vivo):
            descartados += 1
            continue
        doms = confirma(l, paginas, nombre)
        if len(doms) >= MIN_FUENTES:
            hechos.append({"id": len(hechos) + 1, "texto": l, "fuentes": doms})
        else:
            descartados += 1
    print(f"Hechos confirmados por >= {MIN_FUENTES} fuentes: {len(hechos)} | descartados: {descartados}", flush=True)
    return hechos, paginas


# ---------------------------------------------------------------- 2) guion SOLO con hechos confirmados
PROMPT_GUION = """You are a documentary scriptwriter for a faceless YouTube channel (voice-over only). Write a biography script about {nombre}
of {palabras} words spoken, in English, using ONLY the numbered verified facts below.

VERIFIED FACTS (the ONLY source of information you may use):
{hechos}

HARD RULES
- Never add a fact, number, date, name, place, quote or emotion that is not in the facts. No invented quotes: do not use quotation marks.
- Short sentences for voice-over. Each sentence is one object (see format). "hecho" sentences must list the fact ids they use in "h"
  and may only contain numbers and names that appear in those facts.
- "analisis" sentences give YOUR interpretation of what the facts show (hedged: "this suggests", "in other words"); they contain NO digits and
  no names except {nombre}'s or names that appear in the facts. Include at least one analysis sentence per block.
- "transicion" sentences are short re-hooks ("But that was only the beginning.") with no facts. Use one every ~60-90 seconds.
- Every block ends by opening a question that the next block answers.
{extra}

STRUCTURE (blocks in this order, ids exactly as written)
1. "hook" (about 100 words): the contrast between their start and where they are now (or ended), then 4 promises as short phrases
   (max 6 words each) that the next blocks resolve IN ORDER. Put them in "promesas" as well.
2. "origenes": resolves promise 1.
3. "salto": the first big breakthrough and what it brought; resolves promise 2.
4. "crisis": the biggest documented setback or hardest period (professional only if the person is alive); resolves promise 3.
5. "presente": legacy or current standing and their most discussed decision/moment; resolves promise 4.
6. "cierre" (max 55 words): one final idea and a bridge to another video.

VISUALS: every sentence has "v": {{"tipo": "foto"|"dibujo"|"tarjeta", "d": "..."}}
- foto: search words for a real licensed photo of the person or place (e.g. "{nombre} 2014 match").
- dibujo: a SYMBOLIC illustration, 12-20 words, with NO faces and NO likeness of any real person (objects, places, silhouettes, symbols).
- tarjeta: a text card "BIG TEXT | small caption" using a date, number or place that appears in the facts.
Mix them: roughly 35% foto, 40% dibujo, 25% tarjeta.

ALSO RETURN: 5 titles (max 70 characters, a curiosity promise this script really delivers; no lies) and 3 thumbnail ideas
({{"texto": "2-4 WORDS ALL CAPS", "visual": "..."}}).

Return ONLY valid JSON, no markdown:
{{"titulos": ["..."], "miniaturas": [{{"texto": "...", "visual": "..."}}], "promesas": ["...", "...", "...", "..."],
"bloques": [{{"id": "hook", "frases": [{{"t": "...", "tipo": "hecho", "h": [1], "v": {{"tipo": "foto", "d": "..."}}}}]}}, "...origenes, salto, crisis, presente, cierre..."]}}"""

BLOQUES = ["hook", "origenes", "salto", "crisis", "presente", "cierre"]
CAPITULOS = {"hook": "Intro", "origenes": "Origins", "salto": "The breakthrough", "crisis": "The crisis",
             "presente": "Legacy", "cierre": "Final thoughts"}


def validar_frase(f: dict, hechos_por_id: dict, nombres_ok: set, persona: str, vivo: bool) -> str:
    """'' si la frase es valida; si no, el motivo."""
    t = str(f.get("t", "")).strip()
    if not t or len(t.split()) > 45:
        return "vacia o demasiado larga"
    if re.search(r"[\"“”]", t):
        return "usa comillas (cita inventada)"
    if hecho_riesgoso(t, vivo):
        return "tema de riesgo"
    tipo = f.get("tipo")
    ids = [i for i in f.get("h", []) if isinstance(i, int)]
    if tipo == "hecho":
        if not ids or any(i not in hechos_por_id for i in ids):
            return "hecho sin ids validos"
        citado = " ".join(hechos_por_id[i]["texto"] for i in ids)
        if not numeros(t) <= numeros(citado):
            return f"numeros que no estan en los hechos citados: {sorted(numeros(t) - numeros(citado))}"
    elif tipo in ("analisis", "transicion"):
        if re.search(r"\d", t):
            return "cifras en una frase sin hecho"
    else:
        return "tipo desconocido"
    ajenos = nombres(t) - nombres_ok
    if ajenos:
        return f"nombres que no estan en los hechos: {sorted(ajenos)}"
    return ""


PROMPT_JUEZ = """You are a strict fact-checker. The VERIFIED FACTS below are the only allowed evidence.
{hechos}

For each numbered sentence decide whether EVERYTHING it states is directly supported by the verified facts (the ids it cites are
a hint, any fact may support it). Interpretive sentences ("this suggests...") are supported only if they follow plainly from the facts
and add no new claim, name, date or number. Transition sentences must contain no factual claim.
{items}

Return ONLY JSON: {{"no_respaldadas": [numbers of the unsupported sentences]}}"""
JUEZ_OBLIGATORIO = os.environ.get("JUEZ_OBLIGATORIO", "1").strip() != "0"


def juez_semantico(g: dict, hechos: list) -> bool:
    """Segundo control (semantico) sobre las frases que pasaron las comprobaciones mecanicas: Gemini marca las que no se
    desprenden de los hechos y se eliminan. Devuelve False si no se pudo ejecutar el control."""
    lista = "\n".join(f"{h['id']}. {h['texto']}" for h in hechos)
    todas = [(b, f) for b in g["bloques"] for f in b["frases"]]
    caen = set()
    for ini in range(0, len(todas), 50):
        lote = todas[ini:ini + 50]
        items = "\n".join(f"{ini + i + 1}. {f['t']} (cites: {','.join(map(str, f.get('h', []))) or 'none'})"
                          for i, (_, f) in enumerate(lote))
        r = None
        for _ in range(2):
            r = mb._json_de(mb._gemini_texto(PROMPT_JUEZ.format(hechos=lista, items=items), temperature=0.0, max_tokens=1500))
            if isinstance(r, dict) and isinstance(r.get("no_respaldadas"), list):
                break
            r = None
        if r is None:
            return False
        caen |= {int(n) for n in r["no_respaldadas"] if str(n).isdigit() or isinstance(n, int)}
    for n in sorted(caen):
        if 1 <= n <= len(todas):
            print(f"   juez: frase eliminada -> {todas[n - 1][1]['t'][:90]}", flush=True)
    for b in g["bloques"]:
        b["frases"] = [f for f in b["frases"] if todas.index(next(t for t in todas if t[1] is f)) + 1 not in caen]
    return True


def redactar_guion(nombre: str, vivo: bool, hechos: list):
    """Devuelve el dict del guion con solo frases validas, o None si no se puede."""
    por_id = {h["id"]: h for h in hechos}
    nombres_ok = set()
    for h in hechos:
        nombres_ok |= nombres(h["texto"])
    nombres_ok |= {_norm(w).strip() for w in re.findall(r"[\wÀ-ÿ'’\-]+", nombre)} | {_norm(nombre).strip()}
    lista = "\n".join(f"{h['id']}. {h['texto']}" for h in hechos)
    extra = ("- This person is alive: no private life, family, health, legal or controversial matters; only documented professional facts.\n"
             if vivo else "- Family-friendly tone.\n")
    prompt = PROMPT_GUION.format(nombre=nombre, palabras="1100-1400", hechos=lista, extra=extra)
    mejor = None
    for intento in range(3):
        texto = mb._gemini_texto(prompt, temperature=0.6, max_tokens=14000, timeout=240)
        g = mb._json_de(texto)
        if not g or not isinstance(g.get("bloques"), list):
            print(f"Guion: JSON invalido (intento {intento + 1})", flush=True)
            continue
        malas, total = [], 0
        for b in g["bloques"]:
            ok = []
            for f in b.get("frases", []):
                total += 1
                motivo = validar_frase(f, por_id, nombres_ok, nombre, vivo)
                if motivo:
                    malas.append((f.get("t", "")[:90], motivo))
                else:
                    ok.append(f)
            b["frases"] = ok
        ids_b = [b.get("id") for b in g["bloques"]]
        if ids_b == BLOQUES and not juez_semantico(g, hechos):
            print("El control semantico no se pudo ejecutar" + (": no se publica." if JUEZ_OBLIGATORIO else "."), flush=True)
            if JUEZ_OBLIGATORIO:
                return None
        palabras = sum(len(f["t"].split()) for b in g["bloques"] for f in b["frases"])
        print(f"Guion intento {intento + 1}: {total} frases, {len(malas)} rechazadas, {palabras} palabras", flush=True)
        for t, m in malas[:6]:
            print(f"   rechazada: {t} -> {m}", flush=True)
        if ids_b == BLOQUES and palabras >= MIN_PALABRAS and len(malas) <= max(3, total * 0.12):
            mejor = g
            break
        if ids_b == BLOQUES and (mejor is None or palabras > mejor.get("_palabras", 0)):
            g["_palabras"] = palabras
            mejor = g
        prompt = PROMPT_GUION.format(nombre=nombre, palabras="1200-1500", hechos=lista, extra=extra) + (
            "\nIMPORTANT: your previous draft had sentences rejected for: " + "; ".join(sorted({m for _, m in malas})[:5])
            + ". Stay strictly inside the facts and write a little longer.\n")
    if not mejor:
        return None
    palabras = sum(len(f["t"].split()) for b in mejor["bloques"] for f in b["frases"])
    if palabras < MIN_PALABRAS:
        print(f"Guion demasiado corto ({palabras} palabras < {MIN_PALABRAS}): no se publica", flush=True)
        return None
    mejor["palabras"] = palabras
    return mejor


# ---------------------------------------------------------------- 2b) MODO DOSSIER (sin Gemini)
# Un dossier es un archivo JSON preparado fuera del codigo (investigado y escrito en el chat con Claude):
#   {"personaje", "vivo", "area", "fuentes": [urls], "hechos": [{"id", "texto"}], "guion": {...mismo formato que Gemini...}}
# El codigo NO se fia del dossier: descarga las paginas de "fuentes", comprueba cada hecho (>= MIN_FUENTES dominios
# fiables distintos con todas sus cifras y nombres) y valida cada frase del guion contra los hechos confirmados.
def _slug(nombre: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _sin_acentos(nombre).lower()).strip("-")


def ruta_dossier(nombre: str):
    for carpeta in (CARPETA_DOSSIER, "."):
        ruta = os.path.join(carpeta, f"dossier_{_slug(nombre)}.json")
        if os.path.isfile(ruta):
            return ruta
    return None


def cargar_dossier(nombre: str):
    ruta = ruta_dossier(nombre)
    if not ruta:
        return None
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        print(f"Dossier encontrado: {ruta}", flush=True)
        return d
    except Exception as e:
        print(f"Dossier ilegible ({ruta}): {mb._limpio(e)}", flush=True)
        return None


def dossiers_disponibles() -> list:
    """Nombres de personajes de la lista que tienen dossier."""
    return [p for p in PERSONAJES if ruta_dossier(p[0])]


def descargar_urls(urls: list, minimo: int = 400) -> dict:
    """{dominio_base: {url, texto, norm}} para las URLs dadas, con diagnostico por URL. Una pagina por dominio (la mas larga)."""
    paginas = {}
    for u in urls:
        try:
            r = requests.get(u, headers=UA, timeout=25, allow_redirects=True)
            url = r.url
            if r.status_code != 200:
                print(f"   x {dominio(u)}: HTTP {r.status_code}", flush=True)
                continue
            if not dominio_fiable(url):
                print(f"   x {dominio(url)}: dominio no fiable", flush=True)
                continue
            if "html" not in r.headers.get("Content-Type", "html").lower():
                print(f"   x {dominio(url)}: no es HTML", flush=True)
                continue
            texto = _texto_de_html(r.text)[:150_000]
            if len(texto) < minimo:
                print(f"   x {dominio(url)}: pagina vacia o muy corta ({len(texto)})", flush=True)
                continue
            base = dominio_base(dominio(url))
            print(f"   ok {dominio(url)} ({len(texto)} caracteres)", flush=True)
            if base not in paginas or len(texto) > len(paginas[base]["texto"]):
                paginas[base] = {"url": url, "texto": texto, "norm": _norm(texto)}
        except Exception as e:
            print(f"   x {dominio(u)}: {mb._limpio(e)}", flush=True)
    print(f"Paginas fiables descargadas: {len(paginas)} ({', '.join(sorted(paginas))})", flush=True)
    return paginas


def verificar_dossier(d: dict, nombre: str, vivo: bool):
    """Devuelve (hechos_confirmados, paginas, fallidos). Los ids se conservan: el guion los cita."""
    urls = [u for u in dict.fromkeys(d.get("fuentes", [])) if isinstance(u, str) and u.startswith("http")]
    paginas = descargar_urls(urls)
    hechos, fallidos = [], []
    for h in d.get("hechos", []):
        try:
            hid, texto = int(h["id"]), str(h["texto"]).strip()
        except Exception:
            continue
        if hecho_riesgoso(texto, vivo):
            fallidos.append((hid, texto, "tema de riesgo"))
            continue
        doms = confirma(texto, paginas, nombre)
        if len(doms) >= MIN_FUENTES:
            hechos.append({"id": hid, "texto": texto, "fuentes": doms})
        else:
            fallidos.append((hid, texto, f"solo {len(doms)} fuente(s): {', '.join(doms) or 'ninguna'}"))
    print(f"Hechos del dossier: {len(hechos) + len(fallidos)} | confirmados por >= {MIN_FUENTES} fuentes: {len(hechos)} "
          f"| no confirmados: {len(fallidos)}", flush=True)
    for hid, texto, motivo in fallidos:
        print(f"   NO CONFIRMADO #{hid} ({motivo}): {texto[:110]}", flush=True)
    return hechos, paginas, fallidos


def guion_de_dossier(d: dict, hechos: list, nombre: str, vivo: bool):
    """Valida el guion del dossier frase por frase contra los hechos confirmados. Devuelve el guion o None."""
    g = d.get("guion")
    if not isinstance(g, dict) or not isinstance(g.get("bloques"), list):
        print("El dossier no trae guion valido.", flush=True)
        return None
    por_id = {h["id"]: h for h in hechos}
    nombres_ok = set()
    for h in hechos:
        nombres_ok |= nombres(h["texto"])
    nombres_ok |= {_norm(w).strip() for w in re.findall(r"[\wÀ-ÿ'’\-]+", nombre)} | {_norm(nombre).strip()}
    malas, total = [], 0
    for b in g["bloques"]:
        ok = []
        for f in b.get("frases", []):
            total += 1
            motivo = validar_frase(f, por_id, nombres_ok, nombre, vivo)
            if motivo:
                malas.append((f.get("t", "")[:90], motivo))
            else:
                ok.append(f)
        b["frases"] = ok
    if [b.get("id") for b in g["bloques"]] != BLOQUES:
        print("El guion del dossier no tiene los 6 bloques en orden.", flush=True)
        return None
    palabras = sum(len(f["t"].split()) for b in g["bloques"] for f in b["frases"])
    print(f"Guion del dossier: {total} frases, {len(malas)} rechazadas, {palabras} palabras", flush=True)
    for t, m in malas:
        print(f"   rechazada: {t} -> {m}", flush=True)
    if any(len(b["frases"]) < 3 for b in g["bloques"]):
        print("Algun bloque quedo casi vacio (hechos sin confirmar): no se publica.", flush=True)
        return None
    if len(malas) > max(6, total * 0.30):
        print("Demasiadas frases rechazadas: no se publica.", flush=True)
        return None
    if palabras < MIN_PALABRAS:
        print(f"Guion demasiado corto ({palabras} palabras < {MIN_PALABRAS}): no se publica.", flush=True)
        return None
    g["palabras"] = palabras
    return g


def resumen_fallidos(fallidos: list):
    if not fallidos:
        return
    texto = ("\n#### Hechos del dossier NO confirmados (se descartaron y sus frases se quitaron del guion)\n\n"
             + "\n".join(f"- #{i}: {t[:140]} ({m})" for i, t, m in fallidos) + "\n")
    ruta = os.environ.get("GITHUB_STEP_SUMMARY")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(texto)


# ---------------------------------------------------------------- 3) voz
PAUSA_TTS = float(os.environ.get("PAUSA_TTS", "0.6"))          # espera entre frases: evita que Microsoft limite las conexiones
ESPERAS_TTS = [4, 8, 15, 25, 40, 60]                            # reintentos con espera creciente


VOZ_ALT = ["en-US-ChristopherNeural", "en-US-GuyNeural"]


def limpiar_para_voz(t: str) -> str:
    """Deja solo letras, numeros y puntuacion basica (los simbolos raros hacen que el servicio de voz corte la conexion)."""
    t = t.replace("&", " and ").replace("%", " percent").replace("°", " degrees ").replace("–", "-").replace("—", ", ")
    t = re.sub(r"[^A-Za-z0-9\s.,;:?!'\-]", " ", t)
    return re.sub(r"\s+", " ", t).strip() or "Okay."


async def _tts_frase(texto, ruta, voz):
    # Mismo camino que ya funciona en los Shorts (mb._tts: flujo con WordBoundary), con la velocidad algo mas calmada.
    await mb._tts(texto, ruta, voz, "-3%", "+0Hz")


def generar_voz(guion: dict, carpeta="audio_largo"):
    """Una voz por frase (asi se sabe cuando suena cada una). Devuelve (lista de frases con 'dur', ruta del audio final)."""
    from moviepy.editor import AudioFileClip, AudioClip, concatenate_audioclips
    os.makedirs(carpeta, exist_ok=True)
    clips, frases, n = [], [], 0
    import numpy as np
    silencio = lambda s: AudioClip(lambda t: np.zeros((len(t), 2)) if hasattr(t, '__len__') else np.zeros(2), duration=s, fps=44100)
    for b in guion["bloques"]:
        for i, f in enumerate(b["frases"]):
            ruta = f"{carpeta}/f{n:04d}.mp3"
            ultimo = ""
            limpio = limpiar_para_voz(f["t"])
            # intentos: texto original -> texto limpio -> voces alternativas -> espera larga y de nuevo la voz principal
            plan = [(f["t"], VOZ_LARGO, 2), (limpio, VOZ_LARGO, 4), (limpio, VOZ_ALT[0], 6), (limpio, VOZ_ALT[1], 8),
                    (limpio, VOZ_LARGO, 25), (limpio, VOZ_ALT[0], 45), (limpio, VOZ_LARGO, 60)]
            for intento, (txt, voz, espera) in enumerate(plan):
                try:
                    asyncio.run(_tts_frase(txt, ruta, voz))
                    if os.path.getsize(ruta) < 800:
                        raise RuntimeError("audio vacio")
                    if voz != VOZ_LARGO:
                        print(f"   frase {n}: se uso la voz alternativa {voz}", flush=True)
                    break
                except Exception as e:
                    ultimo = f"{type(e).__name__}: {mb._limpio(e)}"[:300]
                    print(f"Aviso voz frase {n} (intento {intento + 1}, {voz}): {ultimo}", flush=True)
                    print(f"   texto: {txt[:160]!r}", flush=True)
                    time.sleep(espera)
            else:
                raise RuntimeError(f"No se pudo generar la voz en la frase {n} ({VOZ_LARGO}): {ultimo} | texto: {f['t'][:120]!r}")
            time.sleep(PAUSA_TTS)
            a = AudioFileClip(ruta)
            pausa = 0.7 if i == len(b["frases"]) - 1 else 0.22
            f["dur"] = a.duration + pausa
            f["bloque"] = b["id"]
            clips += [a, silencio(pausa)]
            frases.append(f)
            n += 1
    audio = concatenate_audioclips(clips)
    salida = "audio_largo.wav"
    audio.write_audiofile(salida, fps=44100, logger=None)
    return frases, salida


# ---------------------------------------------------------------- 4) imagenes: fotos con licencia, dibujos, tarjetas
LICENCIAS_OK = re.compile(r"^(cc0|cc[ -]by(?![ -](?:nc|nd))|cc[ -]by[ -]sa|public domain|pd)", re.I)


def fotos_commons(nombre: str, carpeta="fotos_largo", maximo=14) -> list:
    """Fotos de Wikimedia Commons con licencia que permite uso comercial. [{ruta, credito}]."""
    os.makedirs(carpeta, exist_ok=True)
    ap = _apellido(nombre)
    vistas, out = set(), []
    for q in (nombre, f"{nombre} portrait"):
        try:
            r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=30, params={
                "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
                "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo",
                "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1920})
            paginas = (r.json().get("query") or {}).get("pages", {})
        except Exception as e:
            print(f"Aviso Commons: {mb._limpio(e)}", flush=True)
            continue
        for p in paginas.values():
            info = (p.get("imageinfo") or [{}])[0]
            meta = info.get("extmetadata", {})
            lic = (meta.get("LicenseShortName") or {}).get("value", "")
            titulo = p.get("title", "")
            if not LICENCIAS_OK.match(lic) or info.get("mime") not in ("image/jpeg", "image/png"):
                continue
            if (info.get("width") or 0) < 1000 or titulo in vistas or ap not in _norm(titulo + " " + (meta.get("ImageDescription") or {}).get("value", "")):
                continue
            vistas.add(titulo)
            autor = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", "")).strip()[:70] or "Unknown author"
            try:
                img = requests.get(info.get("thumburl") or info["url"], headers=UA, timeout=40)
                ruta = f"{carpeta}/foto_{len(out)}.jpg"
                Image.open(io.BytesIO(img.content)).convert("RGB").save(ruta, quality=92)
                out.append({"ruta": ruta, "credito": f"{autor} / {lic} / {info.get('descriptionurl', '')}",
                            "corto": f"Photo: {autor} ({lic})"})
            except Exception:
                continue
            if len(out) >= maximo:
                return out
    return out


NEG_DIBUJO = ("photograph, photorealistic, realistic human face, portrait, celebrity likeness, deformed, extra fingers, text, "
              "watermark, logo, scary, gore, blurry, low quality")


def dibujo_ia(desc: str, i: int, carpeta="dibujos_largo"):
    os.makedirs(carpeta, exist_ok=True)
    ruta = f"{carpeta}/d{i}.png"
    payload = {"inputs": ("hand-drawn ink and watercolor illustration, vintage storybook style, warm paper texture, "
                          f"one clear symbolic subject, no people's faces, no text: {desc}"),
               "parameters": {"width": 1344, "height": 768, "negative_prompt": NEG_DIBUJO}}
    headers = {"Authorization": f"Bearer {mb.HF_TOKEN}"}
    for base in ("https://router.huggingface.co/hf-inference/models", "https://api-inference.huggingface.co/models"):
        try:
            r = requests.post(f"{base}/{mb.HF_MODEL}", headers=headers, json=payload, timeout=120)
            if r.status_code == 200:
                Image.open(io.BytesIO(r.content)).convert("RGB").resize((ANCHO, ALTO), Image.LANCZOS).save(ruta)
                return ruta
            print(f"Aviso HF: HTTP {r.status_code}", flush=True)
        except Exception as e:
            print(f"Aviso HF: {mb._limpio(e)}", flush=True)
    return None


def tarjeta(texto: str, i: int, carpeta="tarjetas_largo") -> str:
    os.makedirs(carpeta, exist_ok=True)
    partes = [s.strip() for s in str(texto).split("|", 1)]
    grande, chico = partes[0], (partes[1] if len(partes) > 1 else "")
    grande = (grande or chico or "").upper()[:34]
    im = Image.new("RGB", (ANCHO, ALTO), (24, 30, 44))
    d = ImageDraw.Draw(im)
    for y in range(ALTO):
        c = int(24 + 22 * y / ALTO); d.line([(0, y), (ANCHO, y)], fill=(c, c + 8, c + 26))
    tam = 170 if len(grande) <= 12 else 120 if len(grande) <= 22 else 90
    f = ImageFont.truetype(FUENTE, tam)
    lineas = _partir(grande, f, ANCHO - 300, d)
    y = 380 - 60 * (len(lineas) - 1)
    for l in lineas:
        d.text((120, y), l, font=f, fill=(255, 255, 255)); y += tam + 10
    d.rectangle((120, y + 10, 260, y + 18), fill=(236, 170, 60))
    if chico:
        f2 = ImageFont.truetype(FUENTE, 54)
        y = y + 50
        for l in _partir(chico, f2, ANCHO - 300, d)[:3]:
            d.text((120, y), l, font=f2, fill=(236, 190, 110)); y += 70
    ruta = f"{carpeta}/t{i}.png"
    im.save(ruta)
    return ruta


def _partir(texto, fuente, ancho, d):
    out, cur = [], ""
    for w in texto.split():
        prueba = (cur + " " + w).strip()
        if d.textlength(prueba, font=fuente) <= ancho:
            cur = prueba
        else:
            if cur: out.append(cur)
            cur = w
    return out + ([cur] if cur else [])


def lienzo(ruta: str, credito: str = "") -> Image.Image:
    """16:9: la imagen entera (sin recortar caras) sobre su propio fondo desenfocado."""
    im = Image.open(ruta).convert("RGB")
    fondo = im.resize((ANCHO, ALTO), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
    fondo = Image.eval(fondo, lambda v: int(v * 0.45))
    esc = min(ANCHO / im.width, ALTO / im.height)
    if abs(esc * im.width - ANCHO) < 4 or abs(esc * im.height - ALTO) < 4:
        esc = max(ANCHO / im.width, ALTO / im.height) if abs(im.width / im.height - ANCHO / ALTO) < 0.04 else esc
    nuevo = im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.LANCZOS)
    fondo.paste(nuevo, ((ANCHO - nuevo.width) // 2, (ALTO - nuevo.height) // 2))
    if credito:
        d = ImageDraw.Draw(fondo)
        f = ImageFont.truetype(FUENTE, 22)
        d.text((24, 20), credito[:90], font=f, fill=(235, 235, 235), stroke_width=2, stroke_fill=(0, 0, 0))
    return fondo


def planificar_visuales(frases: list) -> list:
    """Agrupa frases hasta ~SEG_POR_IMAGEN segundos; cada grupo usa la imagen de su primera frase."""
    grupos, cur = [], None
    for f in frases:
        if cur is None:
            cur = {"v": f.get("v") or {"tipo": "dibujo", "d": "old paper and ink"}, "dur": 0.0, "bloque": f["bloque"]}
        cur["dur"] += f["dur"]
        if cur["dur"] >= SEG_POR_IMAGEN or f is frases[-1]:
            grupos.append(cur); cur = None
    if len(grupos) > 1 and grupos[-1]["dur"] < 2.5:
        grupos[-2]["dur"] += grupos.pop()["dur"]
    return grupos


def preparar_imagenes(grupos: list, nombre: str, fotos: list):
    usadas_dibujo, i_foto, creditos = 0, 0, []
    for k, g in enumerate(grupos):
        v, ruta, cred = g["v"], None, ""
        tipo = v.get("tipo")
        if tipo == "foto" and i_foto < len(fotos):
            ruta, cred = fotos[i_foto]["ruta"], fotos[i_foto]["corto"]
            creditos.append(fotos[i_foto]["credito"]); i_foto += 1
        elif tipo == "tarjeta":
            ruta = tarjeta(str(v.get("d", "")), k)
        if ruta is None and usadas_dibujo < MAX_DIBUJOS:
            ruta = dibujo_ia(str(v.get("d", "symbolic illustration")), k)
            usadas_dibujo += 1
        if ruta is None and i_foto < len(fotos):
            ruta, cred = fotos[i_foto]["ruta"], fotos[i_foto]["corto"]
            creditos.append(fotos[i_foto]["credito"]); i_foto += 1
        if ruta is None:
            ruta = tarjeta(f"{nombre.upper()} | the story continues", k)
        g["ruta"], g["credito"] = ruta, cred
    return list(dict.fromkeys(creditos))


# ---------------------------------------------------------------- 5) montaje 16:9
def _subtitulo(texto: str) -> Image.Image:
    f = ImageFont.truetype(FUENTE, 54)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lineas = _partir(texto, f, ANCHO - 360, tmp)
    alto = 74 * len(lineas) + 30
    im = Image.new("RGBA", (ANCHO - 200, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width, alto), 24, fill=(0, 0, 0, 150))
    for j, l in enumerate(lineas):
        d.text((im.width // 2, 15 + 74 * j + 37), l, font=f, fill=(255, 255, 255), anchor="mm",
               stroke_width=3, stroke_fill=(0, 0, 0))
    return im


def armar_largo(grupos: list, frases: list, audio_path: str, salida: str):
    import numpy as np
    from moviepy.editor import (ImageClip, CompositeVideoClip, concatenate_videoclips, AudioFileClip,
                                CompositeAudioClip, afx)
    base = []
    for k, g in enumerate(grupos):
        lienzo_img = lienzo(g["ruta"], g.get("credito", ""))
        c = ImageClip(np.array(lienzo_img)).set_duration(g["dur"])
        if not g["ruta"].startswith("tarjetas_largo"):
            z = 0.045 if k % 2 == 0 else -0.045
            c = c.resize(lambda t, d=g["dur"], z=z: 1 + z * (t / d) if z > 0 else 1.045 + z * (t / d))
            c = CompositeVideoClip([c.set_position("center")], size=(ANCHO, ALTO), bg_color=(0, 0, 0)).set_duration(g["dur"])
        base.append(c)
    video = concatenate_videoclips(base, method="chain")
    # subtitulos: trozos de <= 9 palabras repartidos por duracion de la frase
    subs, t0 = [], 0.0
    for f in frases:
        palabras = f["t"].split()
        trozos = [palabras[i:i + 9] for i in range(0, len(palabras), 9)] or [[]]
        pesos = [max(1, sum(len(w) for w in tr)) for tr in trozos]
        voz = f["dur"] - (0.7 if f is frases[-1] or False else 0.22)
        t = t0
        for tr, p in zip(trozos, pesos):
            d = max(0.4, voz * p / sum(pesos))
            if tr:
                im = _subtitulo(" ".join(tr))
                subs.append(ImageClip(np.array(im)).set_start(t).set_duration(d)
                            .set_position(("center", ALTO - im.height - 70)))
            t += d
        t0 += f["dur"]
    final = CompositeVideoClip([video] + subs, size=(ANCHO, ALTO), bg_color=(0, 0, 0)).set_duration(video.duration)
    voz = AudioFileClip(audio_path)
    pistas = [voz]
    try:
        m = mb.descargar_musica()
        if m:
            fondo = AudioFileClip(m).fx(afx.audio_loop, duration=voz.duration).volumex(0.07)
            pistas.append(fondo)
    except Exception as e:
        print(f"Aviso musica: {mb._limpio(e)}", flush=True)
    final = final.set_audio(CompositeAudioClip(pistas).set_duration(voz.duration))
    final.write_videofile(salida, fps=FPS, codec="libx264", audio_codec="aac", preset=mb.X264_PRESET,
                          threads=2, bitrate="4500k", logger=None)
    return salida


def validar_largo(ruta: str):
    from moviepy.editor import VideoFileClip
    if not os.path.exists(ruta) or os.path.getsize(ruta) < 1_000_000:
        raise RuntimeError("Video inexistente o demasiado pequeno")
    with VideoFileClip(ruta) as v:
        dur, tiene_audio, w, h = v.duration, v.audio is not None, v.w, v.h
    if not (240 <= dur <= 720):
        raise RuntimeError(f"Duracion fuera de rango: {dur:.0f}s")
    if not tiene_audio or w <= h:
        raise RuntimeError("Sin audio o no es horizontal")
    return dur


# ---------------------------------------------------------------- 6) miniatura, descripcion, resumen
def miniatura_largo(base: str, texto: str, salida="miniatura_largo.jpg") -> str:
    im = Image.open(base).convert("RGB")
    esc = max(1280 / im.width, 720 / im.height)
    im = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
    im = im.crop(((im.width - 1280) // 2, (im.height - 720) // 2, (im.width + 1280) // 2, (im.height + 720) // 2))
    d = ImageDraw.Draw(im, "RGBA")
    for y in range(360, 720):
        d.line([(0, y), (1280, y)], fill=(0, 0, 0, int(200 * (y - 360) / 360)))
    f = ImageFont.truetype(FUENTE, 120)
    lineas = _partir(texto.upper(), f, 1180, d)[:3]
    y = 700 - 130 * len(lineas)
    for l in lineas:
        d.text((50, y), l, font=f, fill=(255, 214, 64), stroke_width=7, stroke_fill=(0, 0, 0)); y += 130
    im.save(salida, quality=92)
    return salida


def mmss(s: float) -> str:
    return f"{int(s // 60)}:{int(s % 60):02d}"


def construir_descripcion(nombre, guion, frases, hechos, paginas, creditos):
    t0, inicios = 0.0, {}
    for f in frases:
        inicios.setdefault(f["bloque"], t0); t0 += f["dur"]
    capitulos = "\n".join(f"{mmss(inicios[b])} {CAPITULOS[b]}" for b in BLOQUES if b in inicios)
    resumen = " ".join(f["t"] for f in frases[:3])
    usadas = sorted({d for h in hechos for d in h["fuentes"]})
    fuentes = "\n".join(f"- {paginas[d]['url']}" for d in usadas if d in paginas)[:1500]
    cred = "\n".join(f"- {c}" for c in creditos[:12])
    hashtags = "#biography #history #documentary"
    return (f"{resumen}\n\n{capitulos}\n\nSources used to verify the facts:\n{fuentes}\n\n"
            + (f"Image credits (Wikimedia Commons):\n{cred}\n\n" if cred else "")
            + "Illustrations are AI-generated, symbolic and do not depict real people. Narration is a synthetic voice.\n\n"
            + hashtags)[:4900]


def escribir_resumen(nombre, titulo, guion, hechos, video_id=None):
    filas = "\n".join(f"| {h['id']} | {h['texto'][:140]} | {', '.join(h['fuentes'])} |" for h in hechos)
    texto = (f"### Video largo: {titulo}\nPersonaje: {nombre}\n" + (f"https://youtu.be/{video_id}\n" if video_id else "")
             + f"\nTitulos alternativos:\n" + "\n".join(f"- {t}" for t in guion.get("titulos", []))
             + "\n\nMiniaturas sugeridas:\n" + "\n".join(f"- {m.get('texto')}: {m.get('visual')}" for m in guion.get("miniaturas", []))
             + f"\n\nTABLA DE HECHOS (revisala antes de que se publique):\n\n| # | Hecho | Fuentes |\n|---|---|---|\n{filas}\n")
    print(texto, flush=True)
    ruta = os.environ.get("GITHUB_STEP_SUMMARY")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(texto)


# ---------------------------------------------------------------- 7) eleccion aleatoria sin repetir y main
def elegir_personajes(n: int = 4) -> list:
    manual = os.environ.get("PERSONAJE_MANUAL", "").strip()
    if manual:
        m = _norm(manual).strip()
        for p in PERSONAJES:                                   # 1) nombre exacto
            if _norm(p[0]).strip() == m:
                return [p]
        palabras = set(m.split())
        if palabras:                                           # 2) nombre parcial ("Einstein"): una sola coincidencia
            coinciden = [p for p in PERSONAJES if palabras <= set(_norm(p[0]).strip().split())]
            if len(coinciden) == 1:
                print(f"Nombre '{manual}' interpretado como '{coinciden[0][0]}'.", flush=True)
                return [coinciden[0]]
        return [(manual, True, "manual")]   # a mano y desconocido: se trata como vivo (reglas estrictas)
    usados = {str(d.get("personaje", "")) for d in mb._leer_registro() if str(d.get("tipo", "")) == "largo"
              or not SOLO_DOSSIER}
    base = dossiers_disponibles() if SOLO_DOSSIER else list(PERSONAJES)
    libres = [p for p in base if p[0] not in usados]
    if not libres and not SOLO_DOSSIER:
        libres = list(PERSONAJES)
    random.shuffle(libres)
    return libres[:n]


def main():
    print("Biografias largas - datos confirmados por >= 2 fuentes fiables"
          + (" (modo dossier: sin Gemini)" if SOLO_DOSSIER else ""), flush=True)
    candidatos = elegir_personajes()
    if not candidatos:
        print("No hay dossiers pendientes: sube un archivo dossier_<nombre>.json y vuelve a ejecutar.", flush=True)
        return None
    episodio = mb.leer_contador()
    for nombre, vivo, area in candidatos:
        print(f"\n=== Personaje: {nombre} ({'vivo' if vivo else 'fallecido'}) ===", flush=True)
        dossier = cargar_dossier(nombre)
        if dossier:
            vivo, area = bool(dossier.get("vivo", vivo)), str(dossier.get("area", area))
            hechos, paginas, fallidos = verificar_dossier(dossier, nombre, vivo)
            resumen_fallidos(fallidos)
            if len(hechos) < MIN_HECHOS_DOSSIER:
                print(f"Solo {len(hechos)} hechos confirmados (< {MIN_HECHOS_DOSSIER}): no se publica. "
                      "Revisa los NO CONFIRMADOS de arriba y las paginas descargadas.", flush=True)
                continue
            guion = guion_de_dossier(dossier, hechos, nombre, vivo)
            if not guion:
                continue
        elif SOLO_DOSSIER:
            print("Sin dossier para este personaje: se omite (SOLO_DOSSIER=1, no se usa Gemini).", flush=True)
            continue
        else:
            hechos, paginas = investigar(nombre, vivo)
            if len(hechos) < MIN_HECHOS:
                print(f"Solo {len(hechos)} hechos confirmados (< {MIN_HECHOS}): no hay base solida, se prueba otro personaje.", flush=True)
                mb.registrar_video({"episodio": episodio, "fecha": mb._utcnow().isoformat(timespec="seconds"),
                                    "personaje": nombre, "tipo": "largo_descartado", "hechos": len(hechos)})
                continue
            guion = redactar_guion(nombre, vivo, hechos)
            if not guion:
                mb.registrar_video({"episodio": episodio, "fecha": mb._utcnow().isoformat(timespec="seconds"),
                                    "personaje": nombre, "tipo": "largo_descartado", "motivo": "guion"})
                continue
        frases, audio = generar_voz(guion)
        grupos = planificar_visuales(frases)
        fotos = fotos_commons(nombre)
        creditos = preparar_imagenes(grupos, nombre, fotos)
        video = armar_largo(grupos, frases, audio, "video_largo.mp4")
        dur = validar_largo(video)
        titulos = [mb.limpiar_titulo(t) for t in guion.get("titulos", []) if isinstance(t, str)]
        titulo = next((t for t in titulos if len(t) <= 95 and not mb.titulo_roto(t)), f"The Real Story of {nombre}")
        mini = None
        try:
            idea = (guion.get("miniaturas") or [{}])[0].get("texto") or nombre
            base = next((g["ruta"] for g in grupos if not g["ruta"].startswith("tarjetas_largo")), grupos[0]["ruta"])
            mini = miniatura_largo(base, idea)
        except Exception as e:
            print(f"Aviso miniatura: {mb._limpio(e)}", flush=True)
        descripcion = construir_descripcion(nombre, guion, frases, hechos, paginas, creditos)
        tags = list(dict.fromkeys([nombre.lower(), f"{nombre.lower()} biography", f"{nombre.lower()} story", "biography",
                                   "documentary", "history", "life story", area]))
        escribir_resumen(nombre, titulo, guion, hechos)
        if not SUBIR:
            print("SUBIR=0: video generado, no se sube.", flush=True)
            return video
        vid = mb.subir_youtube(video, titulo, descripcion, tags, mini, sintetico=False)
        mb.actualizar_contador(episodio + 1)
        mb.registrar_video({"episodio": episodio, "fecha": mb._utcnow().isoformat(timespec="seconds"), "video_id": vid,
                            "titulo": titulo, "duracion_s": round(dur, 1), "personaje": nombre, "tipo": "largo",
                            "hechos": len(hechos), "palabras": guion["palabras"], "revision_horas": mb.REVISION_HORAS,
                            "version": "largo-1.0"})
        escribir_resumen(nombre, titulo, guion, hechos, vid)
        return vid
    raise SystemExit("Ningun personaje tuvo datos suficientes confirmados: no se publica nada hoy.")


if __name__ == "__main__":
    main()
