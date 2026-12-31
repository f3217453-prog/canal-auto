#!/usr/bin/env python3
"""Video largo (8-10 min, 16:9; formatos: top 10, 8 datos, historia explicada) para el canal Mind Blown: animales, oceano, espacio, ciencia, cuerpo humano, records.

Todo automatico, sin archivos extra:
  1. Elige un tema de la lista TEMAS (sin repetir) y pide a Gemini el guion (2-3 llamadas en total, sin busqueda de Google).
  2. Revisa el guion: una pasada de verificacion de Gemini + filtros mecanicos (sin cifras dudosas, sin temas de riesgo).
  3. Voz con edge-tts (frase a frase, con pausas y reintentos).
  4. Clips de Pexels HORIZONTALES de 6-10 s, sin repetir ninguno ni dentro del video ni respecto al historial del repo.
  5. Personaje "Mindy" (robot-cerebro dibujado por codigo): grande en la intro, pequeno en la esquina, con la boca al ritmo de la voz.
  6. Subtitulos, numero en pantalla (#10 ... #1), miniatura, capitulos, subida (privada + publicacion programada si REVISION_HORAS > 0).

Reutiliza el motor de Mind Blown (mindblown.py) y las piezas de biografias_largo.py. Ambos deben estar en la raiz del repo.
"""
import io
import json
import math
import os
import random
import re
import subprocess
import sys
import time

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import mindblown as mb
import biografias_largo as bl

# --- Proteccion: algunas versiones de Pillow lanzan "y1 must be greater than or equal to y0" en rounded_rectangle
# con cajas muy bajas o radios casi iguales a la mitad de la altura. Se limita el radio y, si aun asi falla, se usa un rectangulo.
_rr_original = ImageDraw.ImageDraw.rounded_rectangle


def _rr_seguro(self, xy, radius=0, fill=None, outline=None, width=1, **kw):
    try:
        x0, y0, x1, y1 = [float(v) for v in xy]
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        r = max(0.0, min(float(radius), (min(x1 - x0, y1 - y0) / 2.0) * 0.9))
        w = max(1, min(int(width), int(max(1, (min(x1 - x0, y1 - y0) / 2.0) - 1))))
        return _rr_original(self, (x0, y0, x1, y1), r, fill=fill, outline=outline, width=w, **kw)
    except ValueError:
        return self.rectangle(xy if (xy[2] >= xy[0] and xy[3] >= xy[1]) else (min(xy[0], xy[2]), min(xy[1], xy[3]), max(xy[0], xy[2]), max(xy[1], xy[3])),
                              fill=fill, outline=outline)


ImageDraw.ImageDraw.rounded_rectangle = _rr_seguro


ANCHO, ALTO, FPS = bl.ANCHO, bl.ALTO, bl.FPS
SUBIR = os.environ.get("SUBIR", "1").strip() != "0"
USAR_MASCOTA = os.environ.get("USAR_MASCOTA", "1").strip() != "0"
PERSONAJE = os.environ.get("PERSONAJE", "persona").strip().lower()   # persona (presentador ilustrado) | robot (Mindy)
CLIP_LARGO_MIN = float(os.environ.get("CLIP_LARGO_MIN_S", "6"))
CLIP_LARGO_MAX = float(os.environ.get("CLIP_LARGO_MAX_S", "10"))
MIN_PALABRAS_TOP = int(os.environ.get("MIN_PALABRAS_TOP", "900"))
MAX_PALABRAS_TOP = int(os.environ.get("MAX_PALABRAS_TOP", "1500"))
INTRO_MASCOTA_S = float(os.environ.get("INTRO_MASCOTA_S", "7"))
FFMPEG = None

TEMAS = [
    "animals that can survive things that should kill them", "animals that look fake but are completely real",
    "deep sea creatures that should not exist", "what is hiding at the bottom of the ocean", "animals that are smarter than you think",
    "harmless looking animals you should never touch", "animals with senses humans can barely imagine",
    "why the ocean is still almost unexplored", "planets where the weather is pure nightmare", "space objects so strange they sound invented",
    "what you would see falling into a black hole", "how tiny Earth really is compared to the universe",
    "things your brain does without telling you", "your body does strange things while you sleep",
    "prehistoric giants that make modern animals look tiny", "monsters that ruled the oceans before sharks got big",
    "places on Earth that look like another planet", "natural phenomena that look like special effects",
    "creatures that glow in total darkness", "animals that can regrow parts of their bodies",
    "the strangest ways animals hunt their prey", "tiny animals with ridiculous superpowers",
    "living things older than the pyramids", "what lives inside caves cut off for thousands of years",
    "animal builders that put engineers to shame", "the longest and hardest journeys animals make",
    "how animals survive the coldest places on Earth", "plants that hunt, move and trick animals",
    "octopuses and why they seem alien", "sharks and the facts movies get wrong",
    "ants and their secret superorganism", "crows, ravens and the minds of birds",
    "volcanoes and the strangest things they create", "lightning, storms and the sky's strangest tricks",
    "the moon and what would change without it", "Jupiter and Saturn's strangest moons",
    "dinosaur facts that changed what we thought we knew", "mimicry: animals that are masters of disguise",
    "the loudest, fastest and strongest animals alive", "rivers and lakes that behave in impossible ways",
]

# ---------------------------------------------------------------- 1) guion
FORMATOS = {
    "top": dict(n=10, regresiva=True, badge="TOP 10", etiqueta=lambda n: f"#{n}", frases="6-8",
                que='a countdown video titled around: "Top 10 {tema}"',
                orden="Countdown from #10 to #1, each entry stronger than the last. The #1 entry must pay off the promise made in the hook.",
                titulo='starts with "Top 10"', pregunta="which entry surprised them most"),
    "datos": dict(n=8, regresiva=False, badge="8 FACTS", etiqueta=lambda n: f"FACT {n}", frases="8-10",
                  que='a facts video: "8 mind-blowing facts about {tema}"',
                  orden="Facts numbered 1 to 8 in the order they are told, the last one the most surprising, paying off the promise made in the hook.",
                  titulo='contains the number 8 and the word facts, e.g. "8 Facts About ... That Sound Fake"', pregunta="which fact surprised them most"),
    "historia": dict(n=6, regresiva=False, badge="MIND BLOWN", etiqueta=lambda n: "", frases="10-12",
                     que='an explainer told as a story about ONE single fascinating subject inside this theme: {tema}. Six chapters: the setup, the mystery, how it really works, the surprising twist, why it matters, what comes next',
                     orden="Chapters 1 to 6 in story order, each chapter with a clear chapter name. Build curiosity: every chapter ends with a question that the next one answers. The last chapter pays off the hook.",
                     titulo='is a curiosity question or starts with "The Strange Truth About" (no list numbers)', pregunta="what they would like to learn about next"),
    "quepasaria": dict(n=6, regresiva=False, badge="WHAT IF?", etiqueta=lambda n: "", frases="10-12",
                        que='a "What would happen if..." thought-experiment video about ONE single curious scenario inside this theme: {tema}. Use only real science to reason step by step (nothing that endangers or harms people, no disaster fiction). Six stages: the setup, the first effect, the strange second effect, the big turning point, the most surprising consequence, what it teaches us',
                        orden="Stages 1 to 6 in order, each stage with a short stage name. The consequences escalate. The last stage pays off the hook.",
                        titulo='starts with "What If" and describes the scenario (no list numbers)', pregunta="what scenario they want explained next"),
    "versus": dict(n=6, regresiva=False, badge="WHO WINS?", etiqueta=lambda n: f"ROUND {n}", frases="8-10",
                   que='a face-off video: six "who would win" or "which is bigger/faster/stronger" matchups between two animals, natural phenomena or space objects inside this theme: {tema}. Compare real traits (speed, size, senses, strength). No gore, no cruelty, no human victims',
                   orden="Rounds 1 to 6. The entry name is the matchup, for example Orca vs Great White. In every round give two real facts for each side, then declare a clear winner and explain why. The last round is the most surprising and pays off the hook.",
                   titulo='asks who wins or which is stronger/bigger/faster (no list numbers)', pregunta="who they think should be in the next face-off"),
    "escala": dict(n=8, regresiva=False, badge="HOW BIG?", etiqueta=lambda n: f"{n}/8", frases="8-9",
                   que='a size-comparison video: from the smallest to the biggest, eight real things inside this theme: {tema}. Make the scale feel huge with simple comparisons (a bus, a football field, a city block, a grain of sand)',
                   orden="Entries 1 to 8 ordered strictly from smallest to biggest. Each entry gives its size in rounded numbers and a vivid comparison. The last entry is the biggest and pays off the hook.",
                   titulo='is about how big or how small things really are, e.g. "How Big Are These ...? (Size Comparison)"', pregunta="what they want to see compared next"),
}
FMT_ID = "top"
FMT = FORMATOS["top"]


def elegir_formato() -> str:
    manual = os.environ.get("FORMATO", "").strip().lower()
    if manual in FORMATOS:
        return manual
    return random.choices(["top", "datos", "historia", "quepasaria", "versus", "escala"], weights=[3, 2, 2, 2, 2, 2])[0]


PROMPT_BASE = """You are a scriptwriter for a faceless YouTube channel about mind-blowing facts. Write the voice-over for an 8-9 minute video: {que}.

HARD RULES
- English. Short spoken sentences (9-18 words). Total 1000-1350 words.
- Every claim must be a well-established fact that you are highly confident about. Prefer general statements. When you give a number, ROUND it or say "about", "more than", "nearly". No decimals, no exact long figures, no records you are unsure about.
- No living people, no politics, no tragedies, no medical advice, no violence against humans, no conspiracy ideas, no "scientists say" without being sure.
- No quotation marks anywhere. No emojis. No URLs.
- {orden}
- Exactly {n} entries. Each entry: {frases} sentences. Start with the name of the thing or the chapter idea, then the surprising fact, then why it matters, and end with a small cliffhanger toward the next entry (except the last).
- Retention: every second entry add a short pattern interrupt sentence such as "But here is where it gets strange." Never say "like and subscribe" before the end.\n- TONE: sound like an excited friend telling a story, never like a textbook. Talk to the viewer as you. Use vivid everyday comparisons, a little light humor, and a few quick questions such as Can you guess why?
- "hook": 4 short sentences. Sentence 1: the single most jaw-dropping concrete fact or image of the video, with no lead-in words. Sentence 2: tease the FIRST thing they are about to see and say it will surprise them (for example: The very first animal can freeze solid and walk away). Sentence 3: promise that the last one is even crazier. Sentence 4: a challenge such as Try to guess it before we get there. No greeting, no channel name, never start with Have you ever wondered or In this video.
- The first entry must be strong: its first sentence delivers what the hook teased.
- "intro": 1 short sentence max, or an empty list. No greeting.
- "cierre": 2-3 sentences: one memorable idea, then ask viewers {pregunta} in the comments, then invite them to subscribe for more.
- "busquedas": for each entry exactly 4 DIFFERENT stock-footage search phrases (2-4 words each, concrete and filmable, in English, e.g. "anglerfish deep sea", "octopus camouflage"). Never use abstract words.
- "busquedas_hook": 3 phrases, "busquedas_generales": 4 generic phrases about the topic.
- "titulo": max 62 characters, {titulo}, curiosity but truthful. Name a concrete subject (octopus, black hole, deep sea) instead of generic words like amazing facts. The first 40 characters must already make someone curious. "titulos_alt": 3 alternatives. "miniatura": 2-4 words in capitals for the thumbnail.
- "descripcion": 2-3 sentences for the YouTube description. The first sentence names the main subject with the words people would search for, and raises curiosity. No links, no hashtags.
- "hashtags": 3 specific hashtags about this video (one word each, starting with #). "etiquetas": 12 search phrases people would type to find this video, only about what the video really shows.

Return ONLY this JSON (no markdown):
{{"titulo": "...", "titulos_alt": ["...", "...", "..."], "miniatura": "...", "descripcion": "...", "hashtags": ["#a", "#b", "#c"], "etiquetas": ["..."],
 "hook": ["..."], "intro": ["..."],
 "entradas": [{{"n": 1, "nombre": "2-5 words", "texto": ["sentence", "..."], "busquedas": ["a", "b", "c", "d"]}}, ... {n} entries in the order they are told, numbered as described above],
 "cierre": ["..."], "busquedas_hook": ["a", "b", "c"], "busquedas_generales": ["a", "b", "c", "d"]}}"""


def prompt_guion(tema: str) -> str:
    return PROMPT_BASE.format(que=FMT["que"].format(tema=tema), orden=FMT["orden"], n=FMT["n"], frases=FMT["frases"],
                              pregunta=FMT["pregunta"], titulo=FMT["titulo"])


PROMPT_VERIF = """You are a strict fact-checker for a popular-science video. Below are the entries of a script as JSON.
For each sentence: keep it if it is certainly true. If it is doubtful, exaggerated or too precise, REWRITE it into a safer, more general sentence that is certainly true (round numbers, use "about" or "more than", or remove the number). Never add new risky claims. Keep the same JSON structure, the same entries and about the same number of sentences, keep the spoken style, no quotation marks.
Return ONLY the JSON with the key "entradas" (same format as the input).

INPUT:
{entradas}"""

RIESGO = re.compile(r"\b(suicid\w*|overdose|rape\w*|sexual\w*|abus\w*|terror\w*|massacre|genocide|nazi\w*|hitler|trump|biden|putin)\b", re.I)


def numero_dudoso(t: str) -> bool:
    """Cifras con falsa precision: decimales, o numeros >= 100 que no sean redondos (los anos 1000-2100 se aceptan)."""
    if re.search(r"\d[.,]\d", t) and not re.search(r"\d,\d{3}\b", t):
        return True
    for m in re.finditer(r"\d[\d,]*", t):
        n = int(m.group(0).replace(",", "") or 0)
        if n >= 100 and n % 10 != 0 and not (1000 <= n <= 2100):
            return True
    return False


def _limpia(t: str) -> str:
    t = re.sub(r"[\"“”«»]", "", str(t))
    t = re.sub(r"https?://\S+", "", t)
    return re.sub(r"\s+", " ", t).strip()


def _frases_ok(lista, minimo=1) -> list:
    out = []
    for t in lista if isinstance(lista, list) else []:
        t = _limpia(t)
        if not t or RIESGO.search(t) or numero_dudoso(t) or len(t.split()) > 30:
            continue
        out.append(t)
    return out if len(out) >= minimo else []


def _descripcion_ok(t) -> str:
    t = re.sub(r"#\w+", "", _limpia(t or "")).strip()
    return "" if RIESGO.search(t) else t[:600]


def _hashtags_ok(lista) -> list:
    out = []
    for h in lista if isinstance(lista, list) else []:
        h = "#" + re.sub(r"[^A-Za-z0-9]", "", str(h))
        if 3 < len(h) <= 30 and not RIESGO.search(h[1:]) and h.lower() not in [x.lower() for x in out]:
            out.append(h)
    return out[:3]


def _etiquetas_ok(lista) -> list:
    """Etiquetas limpias, sin repetir y sin pasar de 450 caracteres en total (YouTube admite 500)."""
    out, total = [], 0
    for e in lista if isinstance(lista, list) else []:
        e = re.sub(r"[^A-Za-z0-9 '\-]", "", str(e)).strip().lower()
        if 3 <= len(e) <= 40 and e not in out and not RIESGO.search(e) and total + len(e) + 3 <= 450:
            out.append(e); total += len(e) + 3
    return out[:15]


def depurar_guion(g: dict):
    """Limpia y valida el guion de Gemini. Devuelve (guion, motivo): guion=None si no es publicable."""
    if not isinstance(g, dict):
        return None, "no es JSON"
    entradas = g.get("entradas")
    N = FMT["n"]
    if not isinstance(entradas, list) or len(entradas) != N:
        return None, f"no hay {N} entradas"
    orden = list(range(N, 0, -1)) if FMT["regresiva"] else list(range(1, N + 1))
    entradas = sorted((e for e in entradas if isinstance(e, dict)), key=lambda e: orden.index(int(e.get("n", 0) or 0)) if int(e.get("n", 0) or 0) in orden else 99)
    if [int(e.get("n", 0) or 0) for e in entradas] != orden:
        return None, "numeracion incorrecta"
    limpias = []
    for e in entradas:
        texto = _frases_ok(e.get("texto"), 5)
        if not texto:
            return None, f"entrada #{e.get('n')} con pocas frases validas"
        qs = [q for q in (_limpia(q) for q in e.get("busquedas", [])) if 1 <= len(q.split()) <= 5][:5]
        nombre = _limpia(e.get("nombre", "")) or f"Part {e.get('n')}"
        if RIESGO.search(nombre):
            return None, f"nombre de riesgo en #{e.get('n')}"
        limpias.append({"n": int(e["n"]), "nombre": nombre[:48], "texto": texto, "busquedas": qs})
    hook = _frases_ok(g.get("hook"), 2)
    cierre = _frases_ok(g.get("cierre"), 1)
    if not hook or not cierre:
        return None, "hook o cierre vacios"
    palabras = sum(len(t.split()) for t in hook + _frases_ok(g.get("intro"), 0) + cierre) \
        + sum(len(t.split()) for e in limpias for t in e["texto"])
    if not (MIN_PALABRAS_TOP <= palabras <= MAX_PALABRAS_TOP):
        return None, f"{palabras} palabras (esperadas {MIN_PALABRAS_TOP}-{MAX_PALABRAS_TOP})"
    titulos = [_limpia(t)[:70] for t in [g.get("titulo", "")] + list(g.get("titulos_alt", []) or []) if t]
    titulos = [t for t in titulos if t and not mb.titulo_roto(t) and not RIESGO.search(t)]
    if not titulos:
        return None, "sin titulo publicable"
    qs = lambda k: [q for q in (_limpia(x) for x in g.get(k, []) or []) if 1 <= len(q.split()) <= 5]
    return {"titulos": titulos, "miniatura": _limpia(g.get("miniatura", ""))[:28] or FMT["badge"], "hook": hook,
            "intro": _frases_ok(g.get("intro"), 0)[:2], "entradas": limpias, "cierre": cierre,
            "busquedas_hook": qs("busquedas_hook")[:4], "busquedas_generales": qs("busquedas_generales")[:6],
            "palabras": palabras, "descripcion": _descripcion_ok(g.get("descripcion")), "hashtags": _hashtags_ok(g.get("hashtags")),
            "etiquetas": _etiquetas_ok(g.get("etiquetas"))}, ""


def generar_guion(tema: str):
    """Hasta 3 intentos de guion (cada intento = 1 llamada) + 1 llamada de verificacion sobre el mejor."""
    for intento in range(3):
        texto = mb._gemini_texto(prompt_guion(tema), temperature=0.8, max_tokens=14000, timeout=240)
        g, motivo = depurar_guion(mb._json_de(texto, "{"))
        if g:
            break
        print(f"Guion intento {intento + 1}: descartado ({motivo})", flush=True)
    else:
        return None
    try:   # verificacion: una segunda lectura critica del mismo modelo (reduce errores, no es una garantia)
        entradas = [{"n": e["n"], "nombre": e["nombre"], "texto": e["texto"]} for e in g["entradas"]]
        t2 = mb._gemini_texto(PROMPT_VERIF.format(entradas=json.dumps({"entradas": entradas}, ensure_ascii=False)),
                              temperature=0.1, max_tokens=12000, timeout=240)
        r = mb._json_de(t2, "{") or {}
        nuevas = {int(e["n"]): _frases_ok(e.get("texto"), 5) for e in r.get("entradas", []) if isinstance(e, dict) and e.get("n")}
        if sorted(nuevas) == list(range(1, FMT["n"] + 1)) and all(nuevas.values()):
            cambios = 0
            for e in g["entradas"]:
                if nuevas[e["n"]] != e["texto"]:
                    cambios += 1
                e["texto"] = nuevas[e["n"]]
            g["palabras"] = sum(len(t.split()) for t in g["hook"] + g["intro"] + g["cierre"]) \
                + sum(len(t.split()) for e in g["entradas"] for t in e["texto"])
            print(f"Verificacion del guion: {cambios} entradas reescritas por Gemini.", flush=True)
        else:
            print("Verificacion del guion: respuesta incompleta, se conserva el original.", flush=True)
    except Exception as e:
        print(f"Aviso verificacion: {mb._limpio(e)}", flush=True)
    if not (MIN_PALABRAS_TOP * 0.85 <= g["palabras"] <= MAX_PALABRAS_TOP):
        print(f"Guion tras verificar: {g['palabras']} palabras, fuera de rango.", flush=True)
        return None
    return g


def bloques_de(g: dict) -> list:
    """Bloques para la voz (mismo formato que biografias_largo.generar_voz)."""
    b = [{"id": "hook", "frases": [{"t": t} for t in g["hook"]]}]
    if g["intro"]:
        b.append({"id": "intro", "frases": [{"t": t} for t in g["intro"]]})
    for e in g["entradas"]:
        b.append({"id": f"e{e['n']}", "frases": [{"t": t} for t in e["texto"]]})
    b.append({"id": "cierre", "frases": [{"t": t} for t in g["cierre"]]})
    return b


# ---------------------------------------------------------------- 2) clips de Pexels: horizontales, largos, sin repetir
def _ffmpeg() -> str:
    global FFMPEG
    if FFMPEG is None:
        try:
            import imageio_ffmpeg
            FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            FFMPEG = "ffmpeg"
    return FFMPEG


def buscar_pexels(consulta: str) -> list:
    for intento in range(3):
        try:
            r = requests.get("https://api.pexels.com/videos/search", headers={"Authorization": mb.PEXELS_API_KEY}, timeout=30,
                             params={"query": consulta, "per_page": 15, "orientation": "landscape", "size": "medium"})
            if r.status_code == 429:
                time.sleep(20 * (intento + 1)); continue
            if r.status_code != 200:
                print(f"   aviso Pexels '{consulta}': HTTP {r.status_code}", flush=True)
                return []
            return r.json().get("videos", [])
        except Exception as e:
            print(f"   aviso Pexels '{consulta}': {mb._limpio(e)}", flush=True)
            time.sleep(3)
    return []


def enlace_hd(v: dict):
    archivos = [f for f in v.get("video_files", []) if str(f.get("file_type", "video/mp4")) == "video/mp4" and f.get("link")]
    buenos = [f for f in archivos if (f.get("width") or 0) >= 1280 and (f.get("width") or 0) >= (f.get("height") or 0)]
    if buenos:
        return min(buenos, key=lambda f: abs((f.get("width") or 0) - 1920))["link"]
    return max(archivos, key=lambda f: f.get("width") or 0)["link"] if archivos else None


def preparar_clip(origen: str, destino: str, dur: float) -> bool:
    """Recorta a `dur` s, 1920x1080 (llena el cuadro), 24 fps, sin audio."""
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-i", origen, "-t", f"{dur:.2f}", "-an",
           "-vf", f"scale={ANCHO}:{ALTO}:force_original_aspect_ratio=increase,crop={ANCHO}:{ALTO},fps={FPS},format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", destino]
    try:
        subprocess.run(cmd, check=True, timeout=180)
        return os.path.exists(destino) and os.path.getsize(destino) > 20_000
    except Exception as e:
        print(f"   aviso ffmpeg: {mb._limpio(e)}", flush=True)
        return False


class Banco:
    """Elige clips de Pexels sin repetir: ni dentro del video, ni los del historial del repo."""
    def __init__(self, evitar: set, carpeta="clips_top10"):
        self.evitar, self.usados, self.carpeta, self.n = set(evitar), set(), carpeta, 0
        os.makedirs(carpeta, exist_ok=True)
        self.cache = {}

    def candidatos(self, consulta: str) -> list:
        if consulta not in self.cache:
            self.cache[consulta] = [v for v in buscar_pexels(consulta)
                                    if mb._coincide_con_consulta(v.get("url", ""), consulta)]
        return self.cache[consulta]

    def tomar(self, consultas: list, dur: float, minimo_dur: float = 4.0):
        """Devuelve (ruta_clip_preparado, duracion_real, id) o None. Marca el id como usado."""
        for q in consultas:
            for v in self.candidatos(q):
                vid = str(v.get("id", ""))
                if not vid or vid in self.evitar or vid in self.usados:
                    continue
                dur_v = float(v.get("duration") or 0)
                if dur_v < minimo_dur:
                    continue
                enlace = enlace_hd(v)
                if not enlace:
                    continue
                self.n += 1
                bruto, listo = f"{self.carpeta}/raw_{self.n}.mp4", f"{self.carpeta}/seg_{self.n}.mp4"
                try:
                    with requests.get(enlace, stream=True, timeout=90) as resp:
                        resp.raise_for_status()
                        with open(bruto, "wb") as f:
                            for trozo in resp.iter_content(chunk_size=1 << 16):
                                f.write(trozo)
                    real = min(dur, dur_v)
                    if preparar_clip(bruto, listo, real):
                        self.usados.add(vid)
                        os.remove(bruto)
                        return listo, real, vid
                except Exception as e:
                    print(f"   aviso descarga clip {vid}: {mb._limpio(e)}", flush=True)
                self.usados.add(vid)   # no insistir con un clip que falla
        return None


def visuales_de_bloque(banco: Banco, bid: str, total: float, consultas: list, rotulo: str, k: int,
                       cmin: float = CLIP_LARGO_MIN, cmax: float = CLIP_LARGO_MAX) -> list:
    """Segmentos [{'tipo': 'video'|'imagen', 'ruta', 'dur'}] que cubren `total` segundos con clips de 6-10 s."""
    segs, falta = [], total
    n_prev = max(1, round(total / ((cmin + cmax) / 2)))
    obj = min(cmax, max(cmin, total / n_prev))
    while falta > 0.15:
        quiero = min(obj, falta)
        if falta - quiero < 2.0:       # no dejar un cabo suelto de menos de 2 s
            quiero = falta
        res = banco.tomar(consultas, quiero, minimo_dur=min(quiero, 5.0))
        if res:
            ruta, real, _ = res
            segs.append({"tipo": "video", "ruta": ruta, "dur": real, "bloque": bid})
            falta -= real
            continue
        # sin clip nuevo: dibujo (si hay token) o tarjeta con el rotulo. Nunca se repite un clip.
        ruta = bl.dibujo_ia(f"{rotulo}, nature documentary illustration, no text", 900 + k * 10 + len(segs)) \
            if (bl.MAX_DIBUJOS > 0 and os.environ.get("HF_TOKEN", "x") not in ("", "x")) else None
        ruta = ruta or bl.tarjeta(rotulo, 900 + k * 10 + len(segs))
        d = min(falta, cmax)
        segs.append({"tipo": "imagen", "ruta": ruta, "dur": d, "bloque": bid})
        falta -= d
    return segs


# ---------------------------------------------------------------- 3) personaje "Mindy" (robot-cerebro dibujado por codigo)
def _mezcla(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))

def _pegar_grad(im, box, forma, c_luz, c_sombra, luz=(0.35, 0.28), radio=0):
    """Relleno con degradado radial (efecto 3D). forma: 'elipse' | 'rect'."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    w, h = max(4, x1 - x0), max(4, y1 - y0)
    yy, xx = np.mgrid[0:h, 0:w].astype("float32")
    dx = (xx / w - luz[0]); dy = (yy / h - luz[1])
    k = np.clip(np.sqrt(dx * dx + dy * dy) / 0.95, 0, 1) ** 1.2
    arr = np.zeros((h, w, 4), "uint8")
    for i in range(3):
        arr[..., i] = (c_luz[i] + (c_sombra[i] - c_luz[i]) * k).astype("uint8")
    arr[..., 3] = 255
    m = Image.new("L", (w, h), 0); md = ImageDraw.Draw(m)
    if forma == "elipse": md.ellipse((0, 0, w - 1, h - 1), fill=255)
    else: md.rounded_rectangle((0, 0, w - 1, h - 1), int(radio), fill=255)
    g = Image.fromarray(arr, "RGBA"); g.putalpha(m)
    im.alpha_composite(g, (x0, y0))

def _borde(im, box, forma, col, lw, radio=0):
    d = ImageDraw.Draw(im); b = tuple(int(v) for v in box)
    if forma == "elipse": d.ellipse(b, outline=col, width=lw)
    else: d.rounded_rectangle(b, int(radio), outline=col, width=lw)

def _brillo(im, box, col, blur):
    cap = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(cap).ellipse(box, fill=col)
    im.alpha_composite(cap.filter(ImageFilter.GaussianBlur(blur)))

def dibujar_mindy(tam, abierta=0.0, parpadeo=False, t=0.0, ss=3):
    S = tam * ss; u = S / 100.0
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tinta = (30, 20, 62, 255); lw = max(3, int(1.15 * u))
    ab = max(0.0, min(1.0, abierta))
    fl = math.sin(t * 2.0) * 1.8 * u            # flotacion
    ec = 1.0 + 0.035 * ab                        # estira al hablar
    # sombra en el suelo (se encoge al subir)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((30 * u, 95.5 * u, 70 * u, 99.5 * u), fill=(0, 0, 0, int(95 - 20 * math.sin(t * 2.0))))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.5 * u)))
    # llama del propulsor
    ll = 0.6 + 0.4 * math.sin(t * 17)
    jet = Image.new("RGBA", (S, S), (0, 0, 0, 0)); jd = ImageDraw.Draw(jet)
    jd.ellipse((41 * u, 92 * u + fl, 59 * u, (99 + 4 * ll) * u + fl), fill=(90, 220, 255, 170))
    jd.ellipse((45 * u, 92 * u + fl, 55 * u, (96 + 3 * ll) * u + fl), fill=(255, 255, 255, 230))
    im.alpha_composite(jet.filter(ImageFilter.GaussianBlur(1.2 * u)))
    ay = 76 * u + fl
    saluda = t < 3.2 or (math.sin(t * 0.9) > 0.8)
    ang = math.sin(t * 9) if saluda else 0.0
    def brazo(p0, p1, mano):
        d = ImageDraw.Draw(im)
        d.line((*p0, *p1), fill=tinta, width=int(7.4 * u)); d.line((*p0, *p1), fill=(226, 220, 255, 255), width=int(5 * u))
        d.ellipse((p1[0] - 5.6 * u, p1[1] - 5.6 * u, p1[0] + 5.6 * u, p1[1] + 5.6 * u), fill=tinta)
        _pegar_grad(im, (p1[0] - 4.6 * u, p1[1] - 4.6 * u, p1[0] + 4.6 * u, p1[1] + 4.6 * u), "elipse", (255, 255, 255), (206, 200, 240))
    brazo((30 * u, ay + 3 * u), (15 * u, ay + 16 * u), False)       # izquierdo (detras)
    if not saluda:
        brazo((70 * u, ay + 3 * u), (85 * u, ay + 16 * u), True)
    # cuerpo
    _pegar_grad(im, (29 * u, 76 * u + fl, 71 * u, 97 * u + fl), "rect", (176, 130, 255), (84, 44, 200), radio=9 * u)
    _borde(im, (29 * u, 76 * u + fl, 71 * u, 97 * u + fl), "rect", tinta, lw, 9 * u)
    gl = 0.5 + 0.5 * math.sin(t * 4)
    _brillo(im, (40 * u, 80 * u + fl, 60 * u, 94 * u + fl), (255, 220, 90, int(70 + 60 * gl)), 2.2 * u)
    _pegar_grad(im, (44 * u, 82.5 * u + fl, 56 * u, 93.5 * u + fl), "elipse", (255, 250, 170), (255, 170, 40))
    _borde(im, (44 * u, 82.5 * u + fl, 56 * u, 93.5 * u + fl), "elipse", tinta, lw - 1)
    # cabeza (esfera achatada)
    hb = (11 * u, 33 * u + fl, 89 * u, 91 * u + fl)
    _pegar_grad(im, hb, "rect", (255, 255, 255), (178, 182, 224), luz=(0.3, 0.2), radio=24 * u)
    _borde(im, hb, "rect", tinta, lw, 24 * u)
    for x0 in (4.5, 89):     # auriculares
        _pegar_grad(im, (x0 * u, 54 * u + fl, (x0 + 6.5) * u, 74 * u + fl), "rect", (170, 120, 255), (90, 50, 210), radio=3.2 * u)
        _borde(im, (x0 * u, 54 * u + fl, (x0 + 6.5) * u, 74 * u + fl), "rect", tinta, lw - 1, 3.2 * u)
    # pantalla
    pb = (18 * u, 43 * u + fl, 82 * u, 85 * u + fl)
    _pegar_grad(im, pb, "rect", (56, 48, 124), (14, 10, 42), luz=(0.5, 0.15), radio=15 * u)
    _borde(im, pb, "rect", (10, 6, 28, 255), max(2, lw - 1), 15 * u)
    # ojos grandes con iris, pupila y brillos
    oh = (3.2 if parpadeo else 15.5) * u * (1 - 0.12 * ab)
    mira = math.sin(t * 0.8) * 1.6 * u
    for cx in (36, 64):
        cx_ = cx * u + mira * 0.6; cy = 62 * u + fl
        _brillo(im, (cx_ - 11 * u, cy - oh / 2 - 3 * u, cx_ + 11 * u, cy + oh / 2 + 3 * u), (70, 215, 255, 95), 2.6 * u)
        if parpadeo:
            ImageDraw.Draw(im).rounded_rectangle((cx_ - 7.5 * u, cy - 1.4 * u, cx_ + 7.5 * u, cy + 1.4 * u), 1.4 * u, fill=(120, 235, 255, 255))
            continue
        _pegar_grad(im, (cx_ - 7.6 * u, cy - oh / 2, cx_ + 7.6 * u, cy + oh / 2), "elipse", (190, 250, 255), (30, 150, 235), luz=(0.5, 0.2))
        pr = 3.6 * u
        ImageDraw.Draw(im).ellipse((cx_ - pr + mira * 0.4, cy - pr + 1.2 * u, cx_ + pr + mira * 0.4, cy + pr + 1.2 * u), fill=(12, 36, 96, 255))
        d = ImageDraw.Draw(im)
        d.ellipse((cx_ - 5.2 * u, cy - 6.4 * u, cx_ - 1.2 * u, cy - 2.4 * u), fill=(255, 255, 255, 255))
        d.ellipse((cx_ + 1.8 * u, cy + 2.2 * u, cx_ + 4.2 * u, cy + 4.6 * u), fill=(255, 255, 255, 200))
    # cejas
    d = ImageDraw.Draw(im); sube = (1.2 + 2.6 * ab) * u
    d.line((29 * u, 49.5 * u + fl - sube * 0.2, 43 * u, 48 * u + fl - sube), fill=(160, 235, 255, 255), width=int(1.6 * u))
    d.line((57 * u, 48 * u + fl - sube, 71 * u, 49.5 * u + fl - sube * 0.2), fill=(160, 235, 255, 255), width=int(1.6 * u))
    # mejillas
    for cx in (26.5, 73.5):
        _brillo(im, ((cx - 3.8) * u, 71 * u + fl, (cx + 3.8) * u, 77 * u + fl), (255, 110, 170, 190), 1.0 * u)
    # boca (visemas)
    mx0, mx1, my = 43 * u, 57 * u, 72 * u + fl
    d = ImageDraw.Draw(im)
    if ab < 0.12:
        d.arc((mx0, my - 3.4 * u, mx1, my + 4.4 * u), 15, 165, fill=(255, 140, 170, 255), width=int(1.7 * u))
    else:
        hh = (1.6 + 9.5 * ab) * u; ww = (1 - 0.18 * ab)
        c0 = 50 * u
        bx0, bx1 = c0 - 7 * u * ww, c0 + 7 * u * ww
        d.rounded_rectangle((bx0, my, bx1, my + hh), min(hh / 2, 6 * u), fill=(110, 16, 54, 255), outline=(255, 150, 180, 255), width=max(2, lw - 1))
        if ab > 0.3:
            d.ellipse((bx0 + 2.6 * u, my + hh - 3.6 * u, bx1 - 2.6 * u, my + hh + 0.6 * u), fill=(255, 105, 140, 255))
        if ab > 0.2:
            d.rounded_rectangle((bx0 + 1.6 * u, my + 0.5 * u, bx1 - 1.6 * u, my + 2.4 * u), 1 * u, fill=(255, 255, 255, 255))
    # reflejo de cristal
    rf = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(rf).polygon([(22 * u, 46 * u + fl), (42 * u, 46 * u + fl), (30 * u, 66 * u + fl), (22 * u, 66 * u + fl)], fill=(255, 255, 255, 40))
    im.alpha_composite(rf)
    # cupula de cristal con cerebro luminoso dentro
    db = (24 * u, 2.5 * u + fl, 76 * u, 39 * u + fl)
    d = ImageDraw.Draw(im)
    _brillo(im, (db[0] - 4 * u, db[1] - 4 * u, db[2] + 4 * u, db[3] + 2 * u), (190, 120, 255, int(60 + 40 * math.sin(t * 3))), 3.2 * u)
    _pegar_grad(im, db, "elipse", (200, 235, 255), (110, 140, 235), luz=(0.3, 0.2))
    cb = (29 * u, 7 * u + fl, 71 * u, 36 * u + fl)
    _pegar_grad(im, cb, "elipse", (255, 170, 230), (170, 80, 230), luz=(0.35, 0.25))
    pul = 0.5 + 0.5 * math.sin(t * 3.4)
    _brillo(im, (36 * u, 12 * u + fl, 64 * u, 30 * u + fl), (255, 230, 255, int(80 + 90 * pul)), 3 * u)
    d = ImageDraw.Draw(im); pl = (120, 40, 190, 255)
    d.line((50 * u, 8 * u + fl, 50 * u, 25 * u + fl), fill=pl, width=int(1.1 * u))
    for box, a0, a1 in (((31, 9, 50, 26), 190, 350), ((50, 9, 69, 26), 190, 350), ((33, 18, 50, 36), 200, 340), ((50, 18, 67, 36), 200, 340)):
        d.arc(tuple(v * u + (fl if i % 2 else 0) for i, v in enumerate(box)), a0, a1, fill=pl, width=int(1.1 * u))
    # chispas
    for k in range(3):
        ph = (t * 1.6 + k / 3.0) % 1.0
        sx = (36 + 28 * ((k * 0.37 + ph * 0.9) % 1.0)) * u; sy = (27 - 16 * ph) * u + fl
        r = (1.6 * (1 - ph)) * u
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 255, 200, int(255 * (1 - ph))))
    # cristal: borde y reflejos
    d.ellipse(db, outline=(235, 245, 255, 235), width=lw)
    d.arc((db[0] + 3 * u, db[1] + 2.5 * u, db[0] + 26 * u, db[1] + 20 * u), 200, 285, fill=(255, 255, 255, 235), width=int(1.8 * u))
    d.ellipse((db[0] + 38 * u, db[1] + 6 * u, db[0] + 41 * u, db[1] + 9 * u), fill=(255, 255, 255, 230))
    d.ellipse((db[0] - 0.3 * u, db[1] + 28 * u, db[0] + 53.7 * u, db[1] + 40 * u), outline=None)
    # brazo derecho (delante, saluda)
    hx, hy = 72 * u, ay + 3 * u
    ex, ey = 91 * u + 2.5 * u * ang, ay - 9 * u + 4 * u * ang if saluda else ay + 16 * u
    if saluda:
        brazo((hx, hy), (ex, ey), True)
    # inclinacion suave de cabeza/cuerpo y squash
    rot = math.sin(t * 1.3) * 2.2 + 3.0 * ab * math.sin(t * 7)
    im = im.rotate(rot, resample=Image.BICUBIC, center=(S / 2, S * 0.95))
    return im.resize((tam, tam), Image.LANCZOS)


PIEL_L, PIEL_S = (255, 214, 182), (214, 160, 124)
PELO, PELO_L = (52, 34, 28), (104, 70, 52)

def dibujar_host(tam, abierta=0.0, parpadeo=False, t=0.0, ss=3):
    S = tam * ss; u = S / 100.0
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ab = max(0.0, min(1.0, abierta))
    resp = math.sin(t * 1.6) * 0.9 * u                 # respiracion (hombros)
    asent = (math.sin(t * 5.5) * 0.7 + 0.3) * ab * 1.1 * u   # cabeceo al hablar
    dx = math.sin(t * 0.7) * 0.9 * u
    lw = max(2, int(0.9 * u)); tinta = (40, 26, 30, 255)
    # sombra tras el busto
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((12 * u, 94 * u, 88 * u, 101 * u), fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(1.6 * u)))
    # torso: sudadera
    tb = (8 * u, 72 * u - resp, 90 * u, 112 * u)
    _pegar_grad(im, tb, "rect", (110, 96, 236), (58, 44, 150), luz=(0.4, 0.1), radio=22 * u)
    _borde(im, tb, "rect", (30, 22, 80, 255), lw, 22 * u)
    d = ImageDraw.Draw(im)
    # cuello y camiseta
    nb = (40 * u, 56 * u + asent, 60 * u, 78 * u - resp)
    _pegar_grad(im, nb, "rect", (232, 182, 148), (178, 126, 96), luz=(0.5, 0.2), radio=5 * u)
    d.polygon([(38 * u, 74 * u - resp), (62 * u, 74 * u - resp), (50 * u, 90 * u - resp)], fill=(246, 244, 255, 255), outline=(30, 22, 80, 255))
    d.polygon([(43 * u, 74 * u - resp), (57 * u, 74 * u - resp), (50 * u, 83 * u - resp)], fill=(226, 170, 138, 255))
    d.line((37 * u, 74 * u - resp, 50 * u, 91 * u - resp), fill=(30, 22, 80, 255), width=lw)
    d.line((63 * u, 74 * u - resp, 50 * u, 91 * u - resp), fill=(30, 22, 80, 255), width=lw)
    for x in (46, 54):   # cordones
        d.line((x * u, 86 * u - resp, x * u, 97 * u - resp), fill=(240, 240, 255, 255), width=int(0.9 * u))
    # --- cabeza (todo se desplaza con asent/dx)
    oy = asent
    # pelo (atras)
    _pegar_grad(im, (25 * u + dx, 7 * u + oy, 75 * u + dx, 50 * u + oy), "elipse", PELO_L, PELO, luz=(0.3, 0.15))
    # orejas
    for x0 in (24.2, 71.8):
        _pegar_grad(im, (x0 * u + dx, 41 * u + oy, (x0 + 4) * u + dx, 54 * u + oy), "elipse", (240, 196, 162), (200, 148, 116))
        _borde(im, (x0 * u + dx, 41 * u + oy, (x0 + 4) * u + dx, 54 * u + oy), "elipse", (150, 100, 78, 255), max(1, lw - 1))
    # cara
    fb = (27 * u + dx, 16 * u + oy, 73 * u + dx, 68 * u + oy)
    _pegar_grad(im, fb, "elipse", PIEL_L, PIEL_S, luz=(0.38, 0.3))
    _borde(im, fb, "elipse", (160, 106, 82, 255), max(1, lw - 1))
    d = ImageDraw.Draw(im)
    # flequillo con tupe
    pts = [(25, 36), (24, 22), (30, 11), (44, 6), (58, 6.5), (70, 12), (76, 24), (75, 38), (71, 30), (66, 22), (56, 20), (46, 23), (36, 24), (31, 28)]
    pts = [((x * u + dx), (y * u + oy)) for x, y in pts]
    d.polygon(pts, fill=PELO, outline=(28, 18, 14, 255))
    d.polygon([(30 * u + dx, 13 * u + oy), (46 * u + dx, 8 * u + oy), (58 * u + dx, 9 * u + oy), (48 * u + dx, 12 * u + oy)], fill=PELO_L)
    d.line((36 * u + dx, 20 * u + oy, 60 * u + dx, 17.5 * u + oy), fill=(86, 58, 44, 255), width=int(0.8 * u))
    # cejas
    sube = (0.5 + 2.4 * ab) * u
    for x0, x1, a in ((33, 45, 1), (55, 67, -1)):
        y0 = (33.2 if a == 1 else 32.4) * u - sube * (0.2 if a == 1 else 1.0)
        y1 = (32.4 if a == 1 else 33.2) * u - sube * (1.0 if a == 1 else 0.2)
        d.line((x0 * u + dx, y0 + oy, x1 * u + dx, y1 + oy), fill=(48, 30, 24, 255), width=int(1.9 * u))
    # ojos
    mira = math.sin(t * 0.6) * 0.9 * u
    for cx in (39, 61):
        cxp = cx * u + dx; cy = 41.5 * u + oy
        if parpadeo:
            d.arc((cxp - 4.4 * u, cy - 2.2 * u, cxp + 4.4 * u, cy + 2.2 * u), 10, 170, fill=(70, 40, 32, 255), width=int(1.3 * u))
            continue
        d.ellipse((cxp - 4.6 * u, cy - 3.2 * u, cxp + 4.6 * u, cy + 3.2 * u), fill=(252, 250, 250, 255), outline=(150, 100, 82, 255), width=max(1, lw - 1))
        _pegar_grad(im, (cxp - 2.7 * u + mira, cy - 2.7 * u, cxp + 2.7 * u + mira, cy + 2.7 * u), "elipse", (150, 96, 54), (60, 34, 20), luz=(0.4, 0.3))
        d = ImageDraw.Draw(im)
        d.ellipse((cxp - 1.2 * u + mira, cy - 1.2 * u, cxp + 1.2 * u + mira, cy + 1.2 * u), fill=(14, 8, 8, 255))
        d.ellipse((cxp - 1.6 * u + mira, cy - 2.2 * u, cxp - 0.2 * u + mira, cy - 0.8 * u), fill=(255, 255, 255, 255))
        d.arc((cxp - 4.7 * u, cy - 3.8 * u, cxp + 4.7 * u, cy + 2.6 * u), 195, 345, fill=(40, 24, 20, 255), width=int(1.1 * u))
    # nariz
    d.arc((46.4 * u + dx, 45 * u + oy, 53.6 * u + dx, 54 * u + oy), 20, 160, fill=(170, 112, 88, 255), width=int(1.0 * u))
    _brillo(im, (48 * u + dx, 46 * u + oy, 52 * u + dx, 50 * u + oy), (255, 236, 220, 110), 0.8 * u)
    d = ImageDraw.Draw(im)
    # mejillas
    for cx in (33.5, 66.5):
        _brillo(im, ((cx - 3.8) * u + dx, 50.5 * u + oy, (cx + 3.8) * u + dx, 56 * u + oy), (255, 130, 120, 70), 1.2 * u)
    d = ImageDraw.Draw(im)
    # boca (visemas)
    mx = 50 * u + dx; my = 59 * u + oy
    if ab < 0.1:
        d.arc((mx - 6 * u, my - 4 * u, mx + 6 * u, my + 3.2 * u), 15, 165, fill=(168, 74, 80, 255), width=int(1.4 * u))
    else:
        w = (4.6 + 1.6 * (1 - ab)) * u; h = (1.2 + 6.8 * ab) * u
        d.rounded_rectangle((mx - w, my - 0.6 * u, mx + w, my - 0.6 * u + h), min(h / 2, 4 * u), fill=(96, 26, 40, 255), outline=(150, 62, 70, 255), width=max(1, lw - 1))
        d.rounded_rectangle((mx - w + 0.9 * u, my - 0.6 * u + 0.3 * u, mx + w - 0.9 * u, my - 0.6 * u + min(h, 2.4 * u)), 0.8 * u, fill=(252, 250, 248, 255))
        if ab > 0.35:
            d.ellipse((mx - w * 0.6, my - 0.6 * u + h - 2.6 * u, mx + w * 0.6, my - 0.6 * u + h + 0.4 * u), fill=(214, 96, 110, 255))
    # gafas redondas
    for cx in (39, 61):
        cxp = cx * u + dx; cy = 41.5 * u + oy
        d.ellipse((cxp - 7.6 * u, cy - 6.8 * u, cxp + 7.6 * u, cy + 6.8 * u), outline=(36, 30, 52, 255), width=int(1.3 * u))
        d.arc((cxp - 6 * u, cy - 5.4 * u, cxp + 6 * u, cy + 5.4 * u), 205, 255, fill=(255, 255, 255, 190), width=int(1.0 * u))
    d.line((46.6 * u + dx, 40.6 * u + oy, 53.4 * u + dx, 40.6 * u + oy), fill=(36, 30, 52, 255), width=int(1.2 * u))
    for s_ in (-1, 1):
        d.line((50 * u + s_ * 15.4 * u + dx, 40.8 * u + oy, 50 * u + s_ * 23.4 * u + dx, 43.5 * u + oy), fill=(36, 30, 52, 255), width=int(1.1 * u))
    rot = math.sin(t * 1.1) * 1.2 + 1.6 * ab * math.sin(t * 6)
    im = im.rotate(rot, resample=Image.BICUBIC, center=(S / 2, S * 0.9))
    return im.resize((tam, tam), Image.LANCZOS)


def envolvente_voz(audio_path: str, fps: int) -> np.ndarray:
    """Apertura de boca (0-1) por fotograma, a partir del volumen de la voz."""
    raw = subprocess.run([_ffmpeg(), "-loglevel", "error", "-i", audio_path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         check=True, capture_output=True, timeout=300).stdout
    m = np.abs(np.frombuffer(raw, dtype="<i2").astype("float32"))
    paso = 8000.0 / fps
    n = int(len(m) / paso)
    e = np.array([m[int(i * paso):max(int((i + 1) * paso), int(i * paso) + 1)].mean() for i in range(n)]) if n else np.zeros(1)
    ref = float(np.percentile(e, 92)) or 1.0
    e = np.clip(e / ref, 0, 1) ** 0.75
    return np.convolve(e, np.array([0.25, 0.5, 0.25]), mode="same")


def clip_mascota(env: np.ndarray, t_ini: float, t_fin: float, tam: int, pos: tuple):
    """Mindy animada: boca segun la voz (6 niveles), parpadeo, flotacion y saludo. Se dibuja a ~12 imagenes/s con cache."""
    from moviepy.editor import VideoClip
    cache = {}
    ss = 3 if tam >= 400 else 2
    def cuadro(t):
        k = int(round((t + t_ini) * FPS))
        ab = float(env[min(k, len(env) - 1)]) if len(env) else 0.0
        nivel = int(round(ab * 5))
        paso = int((t + t_ini) * 12)
        parp = ((t + t_ini) % 3.4) < 0.14
        clave = (nivel, paso, parp)
        if clave not in cache:
            if len(cache) > 40:
                u_ = cache.get("ultimo"); cache.clear(); cache["ultimo"] = u_
            dib = dibujar_host if PERSONAJE == "persona" else dibujar_mindy
            try:
                cache[clave] = np.array(dib(tam, nivel / 5.0, parp, paso / 12.0, ss))
            except Exception as e:   # un fallo al dibujar un cuadro nunca debe tumbar el video: se repite el ultimo bueno
                print(f"Aviso personaje (cuadro {paso}): {type(e).__name__}: {mb._limpio(e)}", flush=True)
                cache[clave] = cache.get("ultimo") if cache.get("ultimo") is not None else np.zeros((tam, tam, 4), "uint8")
        cache["ultimo"] = cache[clave]
        return cache[clave]
    dur = t_fin - t_ini
    rgb = VideoClip(lambda t: cuadro(t)[:, :, :3], duration=dur)
    msc = VideoClip(lambda t: cuadro(t)[:, :, 3] / 255.0, ismask=True, duration=dur)
    return rgb.set_mask(msc).set_start(t_ini).set_position(pos)


# ---------------------------------------------------------------- subtitulos palabra por palabra
_TIEMPOS = {}
_tts_base = bl._tts_frase


async def _tts_con_tiempos(texto, ruta, voz):
    mb._PALABRAS_TTS = getattr(mb, "_PALABRAS_TTS", [])
    mb._PALABRAS_TTS.clear()
    await _tts_base(texto, ruta, voz)
    _TIEMPOS[os.path.basename(ruta)] = list(mb._PALABRAS_TTS)


bl._tts_frase = _tts_con_tiempos


def linea_de_tiempo(frases: list) -> list:
    """[(ini, fin, [palabras del grupo], indice de la palabra que suena)] para todo el video."""
    out, t0 = [], 0.0
    for n, f in enumerate(frases):
        palabras = f["t"].split()
        if not palabras:
            t0 += f["dur"]; continue
        voz = max(0.3, f["dur"] - 0.22)
        marcas = _TIEMPOS.get(f"f{n:04d}.mp3", [])
        if marcas:   # reparte las marcas de la voz sobre las palabras del texto
            inicios = [marcas[min(len(marcas) - 1, int(i * len(marcas) / len(palabras)))][1] for i in range(len(palabras))]
        else:        # sin marcas: proporcional al largo de cada palabra
            pesos = [len(p) + 2 for p in palabras]
            inicios = [voz * sum(pesos[:i]) / sum(pesos) for i in range(len(palabras))]
        grupos, actual = [], []
        for i, p in enumerate(palabras):
            actual.append(i)
            largo = sum(len(palabras[k]) + 1 for k in actual)
            if len(actual) >= 4 or largo >= 22 or p[-1] in ".,;:?!":
                grupos.append(actual); actual = []
        if actual:
            grupos.append(actual)
        for g in grupos:
            for k, i in enumerate(g):
                ini = t0 + inicios[i]
                fin = t0 + (inicios[i + 1] if i + 1 < len(palabras) else voz)
                out.append((ini, max(ini + 0.05, fin), tuple(palabras[x] for x in g), k))
        t0 += f["dur"]
    return out


def dibujar_subtitulo(grupo: tuple, activa: int) -> Image.Image:
    """Franja ANCHO x 170: texto grande en mayusculas y la palabra que suena sobre una caja amarilla."""
    palabras = [p.upper().rstrip(".,;:") for p in grupo]
    tam = 82
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    while True:
        f = ImageFont.truetype(bl.FUENTE, tam)
        anchos = [tmp.textlength(p, font=f) for p in palabras]
        hueco = tmp.textlength(" ", font=f) + 16
        total = sum(anchos) + hueco * (len(palabras) - 1)
        if total <= ANCHO - 200 or tam <= 40:
            break
        tam -= 4
    im = Image.new("RGBA", (ANCHO, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = (ANCHO - total) / 2
    for i, (p, w) in enumerate(zip(palabras, anchos)):
        if i == activa:
            d.rounded_rectangle((x - 16, 28, x + w + 16, 142), 22, fill=(255, 214, 10, 255))
            d.text((x, 85), p, font=f, fill=(18, 14, 30), anchor="lm")
        else:
            d.text((x, 85), p, font=f, fill=(255, 255, 255), anchor="lm", stroke_width=7, stroke_fill=(0, 0, 0))
        x += w + hueco
    return im


def clip_subtitulos(frases: list, total: float):
    import bisect
    from moviepy.editor import VideoClip
    linea = linea_de_tiempo(frases)
    inicios = [x[0] for x in linea]
    vacio = np.zeros((170, ANCHO, 4), "uint8")
    cache = {}

    def cuadro(t):
        i = bisect.bisect_right(inicios, t) - 1
        if i < 0 or t >= linea[i][1]:
            return vacio
        clave = (linea[i][2], linea[i][3])
        if clave not in cache:
            if len(cache) > 30:
                cache.clear()
            cache[clave] = np.array(dibujar_subtitulo(*clave))
        return cache[clave]

    rgb = VideoClip(lambda t: cuadro(t)[:, :, :3], duration=total)
    msc = VideoClip(lambda t: cuadro(t)[:, :, 3] / 255.0, ismask=True, duration=total)
    return rgb.set_mask(msc).set_position((0, ALTO - 230))


# ---------------------------------------------------------------- 4) montaje
def _insignia(n: int, nombre: str) -> Image.Image:
    f1, f2 = ImageFont.truetype(bl.FUENTE, 92), ImageFont.truetype(bl.FUENTE, 46)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    etq = FMT["etiqueta"](n)
    ancho_nombre = int(tmp.textlength(nombre.upper(), font=f2))
    w = 40 + (int(tmp.textlength(etq, font=f1)) + 34 if etq else 0) + ancho_nombre + 30
    im = Image.new("RGBA", (min(w, ANCHO - 120), 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width, 130), 28, fill=(20, 14, 48, 205))
    x = 24
    if etq:
        d.text((x, 65), etq, font=f1, fill=(255, 214, 64), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0))
        x += int(tmp.textlength(etq, font=f1)) + 30
    d.text((x, 65), nombre.upper(), font=f2, fill=(255, 255, 255), anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def _titular(texto: str) -> Image.Image:
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    tam = 150
    while tmp.textlength(texto.upper(), font=ImageFont.truetype(bl.FUENTE, tam)) > ANCHO - 200 and tam > 60:
        tam -= 6
    f = ImageFont.truetype(bl.FUENTE, tam)
    im = Image.new("RGBA", (ANCHO, tam + 60), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((ANCHO / 2, (tam + 60) / 2), texto.upper(), font=f, fill=(255, 214, 10), anchor="mm",
                            stroke_width=10, stroke_fill=(0, 0, 0))
    return im


def armar_top10(segs: list, frases: list, audio_path: str, entradas: list, salida: str, titular: str = ""):
    from moviepy.editor import (VideoFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips, AudioFileClip,
                                CompositeAudioClip, afx)
    base = []
    for s in segs:
        if s["tipo"] == "video":
            c = VideoFileClip(s["ruta"], audio=False).set_duration(s["dur"])
        else:
            c = ImageClip(np.array(bl.lienzo(s["ruta"], ""))).set_duration(s["dur"])
            c = CompositeVideoClip([c.set_position("center")], size=(ANCHO, ALTO), bg_color=(0, 0, 0)).set_duration(s["dur"])
        base.append(c)
    video = concatenate_videoclips(base, method="chain")
    capas = []
    # insignia #N + nombre durante toda la entrada
    ini_b, fin_b, t = {}, {}, 0.0
    for f in frases:
        ini_b.setdefault(f["bloque"], t); t += f["dur"]; fin_b[f["bloque"]] = t
    for e in entradas:
        b = f"e{e['n']}"
        if b in ini_b:
            im = _insignia(e["n"], e["nombre"])
            capas.append(ImageClip(np.array(im)).set_start(ini_b[b]).set_duration(fin_b[b] - ini_b[b]).set_position((50, 44)))
    # personaje
    total = video.duration
    if USAR_MASCOTA:
        try:
            env = envolvente_voz(audio_path, FPS)
            tam_g, tam_p = 560, 300
            capas.append(clip_mascota(env, 0.0, min(INTRO_MASCOTA_S, total), tam_g, (ANCHO - tam_g - 50, ALTO - tam_g - 235)))
            if total > INTRO_MASCOTA_S + 1:
                capas.append(clip_mascota(env, INTRO_MASCOTA_S, total, tam_p, (ANCHO - tam_p - 50, ALTO - tam_p - 330)))
        except Exception as e:
            print(f"Aviso mascota: {type(e).__name__}: {mb._limpio(e)}", flush=True)
    if titular:
        im_t = _titular(titular)
        capas.append(ImageClip(np.array(im_t)).set_start(0).set_duration(min(2.5, total)).set_position(("center", 70)))
    capas.append(clip_subtitulos(frases, video.duration))   # al final: siempre por encima del presentador
    final = CompositeVideoClip([video] + capas, size=(ANCHO, ALTO), bg_color=(0, 0, 0)).set_duration(total)
    voz_a = AudioFileClip(audio_path)
    pistas = [voz_a]
    try:
        m = mb.descargar_musica()
        if m:
            pistas.append(AudioFileClip(m).fx(afx.audio_loop, duration=voz_a.duration).volumex(0.07))
    except Exception as e:
        print(f"Aviso musica: {mb._limpio(e)}", flush=True)
    final = final.set_audio(CompositeAudioClip(pistas).set_duration(voz_a.duration)).set_duration(min(total, voz_a.duration))
    final.write_videofile(salida, fps=FPS, codec="libx264", audio_codec="aac", preset=mb.X264_PRESET,
                          threads=2, bitrate="4500k", logger=None)
    return salida


# ---------------------------------------------------------------- 5) miniatura, descripcion, resumen
def miniatura_top10(base_png: str, texto: str, salida="miniatura_top10.jpg") -> str:
    im = Image.open(base_png).convert("RGB")
    esc = max(1280 / im.width, 720 / im.height)
    im = im.resize((int(im.width * esc), int(im.height * esc)), Image.LANCZOS)
    im = im.crop(((im.width - 1280) // 2, (im.height - 720) // 2, (im.width + 1280) // 2, (im.height + 720) // 2))
    d = ImageDraw.Draw(im, "RGBA")
    for x in range(0, 820):
        d.line([(x, 0), (x, 720)], fill=(10, 6, 30, int(215 * (1 - x / 820))))
    f_top = ImageFont.truetype(bl.FUENTE, 150 if len(FMT["badge"]) <= 7 else 100)
    d.text((48, 58 if len(FMT["badge"]) <= 7 else 90), FMT["badge"], font=f_top, fill=(255, 64, 64), stroke_width=8, stroke_fill=(255, 255, 255))
    f = ImageFont.truetype(bl.FUENTE, 104)
    lineas = bl._partir(texto.upper(), f, 760, d)[:3]
    y = 250
    for l in lineas:
        d.text((48, y), l, font=f, fill=(255, 214, 64), stroke_width=7, stroke_fill=(0, 0, 0)); y += 118
    if USAR_MASCOTA:
        m = (dibujar_host if PERSONAJE == "persona" else dibujar_mindy)(430, 0.8, False, 1.0)
        im.paste(m, (1280 - 440, 720 - 430), m)
    im.save(salida, quality=92)
    return salida


def mmss(s: float) -> str:
    return f"{int(s // 60)}:{int(s % 60):02d}"


def construir_descripcion(tema: str, g: dict, frases: list) -> str:
    ini, t = {}, 0.0
    for f in frases:
        ini.setdefault(f["bloque"], t); t += f["dur"]
    caps = ["0:00 Intro"]
    for e in g["entradas"]:
        b = f"e{e['n']}"
        if b in ini:
            caps.append(f"{mmss(ini[b])} {(FMT['etiqueta'](e['n']) + ' ').lstrip()}{e['nombre']}")
    if "cierre" in ini:
        caps.append(f"{mmss(ini['cierre'])} Final thoughts")
    resumen = g.get("descripcion") or " ".join(g["hook"][:2])
    hashtags = list(g.get("hashtags") or [])
    for h in ("#facts", "#science", "#mindblown"):
        if len(hashtags) < 5 and h not in [x.lower() for x in hashtags]:
            hashtags.append(h)
    return (f"{resumen}\n\n" + "\n".join(caps) + "\n\nWhich one surprised you the most? Tell us in the comments and subscribe for more.\n\n"
            "Stock footage: Pexels (pexels.com).\n\n" + " ".join(hashtags))[:4900]


def escribir_resumen(tema, titulo, g, video_id=None):
    texto = (f"### Video largo ({FMT_ID}): {titulo}\nTema: {tema}\n" + (f"https://youtu.be/{video_id}\n" if video_id else "")
             + f"\nPalabras: {g['palabras']}\n\nTitulos alternativos:\n" + "\n".join(f"- {t}" for t in g["titulos"][1:])
             + "\n\nEntradas (revisalas si quieres antes de que se publique):\n"
             + "\n".join(f"- {FMT['etiqueta'](e['n']) or e['n']} {e['nombre']}: {' '.join(e['texto'])[:160]}..." for e in g["entradas"]) + "\n")
    print(texto, flush=True)
    ruta = os.environ.get("GITHUB_STEP_SUMMARY")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(texto)


# ---------------------------------------------------------------- 6) tema y main
def elegir_tema() -> str:
    manual = os.environ.get("TEMA_MANUAL", "").strip()
    if manual:
        return manual
    usados = {str(d.get("tema", "")) for d in mb._leer_registro() if str(d.get("tipo", "")) == "largo_top10"}
    libres = [t for t in TEMAS if t not in usados] or list(TEMAS)
    return random.choice(libres)


def main():
    global FMT, FMT_ID
    FMT_ID = elegir_formato(); FMT = FORMATOS[FMT_ID]
    print(f"Video largo - Mind Blown | formato: {FMT_ID}", flush=True)
    tema = elegir_tema()
    print(f"Tema: {tema}", flush=True)
    episodio = mb.leer_contador()
    g = generar_guion(tema)
    if not g:
        raise SystemExit("No se obtuvo un guion valido de Gemini: no se publica nada.")
    print(f"Guion listo: {g['palabras']} palabras | titulo: {g['titulos'][0]}", flush=True)

    frases, audio = bl.generar_voz({"bloques": bloques_de(g)}, carpeta="audio_top10")
    total = sum(f["dur"] for f in frases)
    print(f"Voz lista: {total:.0f} s", flush=True)
    if not (300 <= total <= 700):
        raise SystemExit(f"Duracion de la voz fuera de rango ({total:.0f} s): no se publica.")

    banco = Banco(mb.leer_historial_clips())
    print(f"Clips del historial a evitar: {len(banco.evitar)}", flush=True)
    por_bloque, orden, t = {}, [], 0.0
    for f in frases:
        if f["bloque"] not in por_bloque:
            por_bloque[f["bloque"]] = 0.0; orden.append(f["bloque"])
        por_bloque[f["bloque"]] += f["dur"]
    entradas = {f"e{e['n']}": e for e in g["entradas"]}
    segs = []
    for k, bid in enumerate(orden):
        if bid in entradas:
            e = entradas[bid]
            consultas, rotulo = e["busquedas"] + g["busquedas_generales"], f"{FMT['etiqueta'](e['n'])} | {e['nombre']}".strip(" |")
        elif bid == "cierre":
            consultas, rotulo = g["busquedas_generales"] + g["busquedas_hook"], "THANKS FOR WATCHING | Mind Blown"
        else:
            consultas, rotulo = g["busquedas_hook"] + g["busquedas_generales"], FMT["badge"] + " | " + tema.upper()[:30]
        s = visuales_de_bloque(banco, bid, por_bloque[bid], consultas, rotulo, k,
                               *((2.5, 3.5) if bid == "hook" else (CLIP_LARGO_MIN, CLIP_LARGO_MAX)))
        print(f"  {bid}: {por_bloque[bid]:.0f} s -> {sum(1 for x in s if x['tipo'] == 'video')} clips, "
              f"{sum(1 for x in s if x['tipo'] != 'video')} imagenes", flush=True)
        segs += s
    n_video = sum(1 for s in segs if s["tipo"] == "video")
    print(f"Clips usados: {n_video} (todos distintos) | imagenes de relleno: {len(segs) - n_video}", flush=True)
    if n_video < len(segs) * 0.5:
        raise SystemExit("Menos de la mitad del video tiene clips de Pexels: no se publica (revisa PEXELS_API_KEY y las busquedas).")

    video = armar_top10(segs, frases, audio, g["entradas"], "video_top10.mp4", titular=g["miniatura"])
    dur = bl.validar_largo(video)
    print(f"Video listo: {dur:.0f} s", flush=True)
    base = "base_miniatura_top10.png"
    from moviepy.editor import VideoFileClip
    try:
        with VideoFileClip(next(s["ruta"] for s in segs if s["tipo"] == "video"), audio=False) as c0:
            Image.fromarray(c0.get_frame(min(1.0, c0.duration / 2))).save(base)
        mini = miniatura_top10(base, g["miniatura"])
    except Exception as e:
        print(f"Aviso miniatura: {mb._limpio(e)}", flush=True)
        mini = None
    titulo = g["titulos"][0]
    descripcion = construir_descripcion(tema, g, frases)
    tags = list(dict.fromkeys(g.get("etiquetas", []) + ["facts", "mind blown", "science facts"]))[:18]
    escribir_resumen(tema, titulo, g)
    if not SUBIR:
        print("SUBIR=0: video generado, no se sube.", flush=True)
        return video
    vid = mb.subir_youtube(video, titulo, descripcion, tags, mini, sintetico=False)
    mb.actualizar_historial_clips(banco.usados & {x for x in banco.usados}, banco.evitar)
    mb.actualizar_contador(episodio + 1)
    mb.registrar_video({"episodio": episodio, "fecha": mb._utcnow().isoformat(timespec="seconds"), "video_id": vid,
                        "titulo": titulo, "duracion_s": round(dur, 1), "tema": tema, "tipo": "largo_top10", "formato": FMT_ID,
                        "palabras": g["palabras"], "clips": n_video, "revision_horas": mb.REVISION_HORAS,
                        "version": "largo-1.1"})
    escribir_resumen(tema, titulo, g, vid)
    return vid


if __name__ == "__main__":
    main()
