#!/usr/bin/env python3
"""Top 10 largo (8-10 min, 16:9) para el canal Mind Blown: animales, oceano, espacio, ciencia, cuerpo humano, records.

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
from PIL import Image, ImageDraw, ImageFont

import mindblown as mb
import biografias_largo as bl

ANCHO, ALTO, FPS = bl.ANCHO, bl.ALTO, bl.FPS
SUBIR = os.environ.get("SUBIR", "1").strip() != "0"
USAR_MASCOTA = os.environ.get("USAR_MASCOTA", "1").strip() != "0"
CLIP_LARGO_MIN = float(os.environ.get("CLIP_LARGO_MIN_S", "6"))
CLIP_LARGO_MAX = float(os.environ.get("CLIP_LARGO_MAX_S", "10"))
MIN_PALABRAS_TOP = int(os.environ.get("MIN_PALABRAS_TOP", "900"))
MAX_PALABRAS_TOP = int(os.environ.get("MAX_PALABRAS_TOP", "1500"))
INTRO_MASCOTA_S = float(os.environ.get("INTRO_MASCOTA_S", "7"))
FFMPEG = None

TEMAS = [
    "deep-sea creatures that look like aliens", "strangest animals on Earth", "fastest animals in the world",
    "animals with real superpowers", "most extreme places on Earth", "mysteries of our solar system",
    "strangest planets ever discovered", "incredible facts about the human body", "giant dinosaurs and prehistoric monsters",
    "world records that sound fake", "oldest living things on Earth", "mind-blowing facts about space",
    "animals that can survive almost anything", "the biggest things in the universe", "ocean mysteries scientists are still studying",
    "insects with unbelievable abilities", "most powerful forces of nature", "birds with amazing skills",
    "extreme weather phenomena", "plants that seem impossible", "the smartest animals", "amazing caves and underground worlds",
    "the tiniest animals in the world", "ancient sea monsters", "black holes and cosmic giants", "animals with the strangest senses",
    "natural wonders that look unreal", "the most colorful animals", "animals that live in extreme cold",
    "animals that live in the hottest places", "incredible animal migrations", "the strangest ways animals hunt",
    "the heaviest and tallest animals ever", "fascinating facts about the moon and the sun", "creatures of the deepest ocean trenches",
    "animals that glow in the dark", "unbelievable facts about the brain", "the strongest animals for their size",
    "mysterious lakes, rivers and waterfalls", "amazing facts about volcanoes and earthquakes",
]

# ---------------------------------------------------------------- 1) guion
PROMPT_TOP = """You are a scriptwriter for a faceless YouTube channel about mind-blowing facts. Write the voice-over for an 8-9 minute countdown video titled around: "Top 10 {tema}".

HARD RULES
- English. Short spoken sentences (9-18 words). Total 1000-1350 words.
- Every claim must be a well-established fact that you are highly confident about. Prefer general statements. When you give a number, ROUND it or say "about", "more than", "nearly". No decimals, no exact long figures, no records you are unsure about.
- No living people, no politics, no tragedies, no medical advice, no violence against humans, no conspiracy ideas, no "scientists say" without being sure.
- No quotation marks anywhere. No emojis. No URLs.
- Countdown from #10 to #1, each entry stronger than the last. The #1 entry must pay off the promise made in the hook.
- Each entry: 6-8 sentences. Start with the name of the thing, then the surprising fact, then why it matters, end with a small cliffhanger toward the next entry (except #1).
- "hook": 3-4 sentences, the first one must be a bold concrete claim or question, then promise that #1 will be the most surprising, no greeting, no channel name.
- "intro": 1-2 sentences max, no greeting.
- "cierre": 2-3 sentences: one memorable idea, then ask viewers which entry surprised them most in the comments, then invite them to subscribe for more.
- "busquedas": for each entry exactly 4 DIFFERENT stock-footage search phrases (2-4 words each, concrete and filmable, in English, e.g. "anglerfish deep sea", "octopus camouflage"). Never use abstract words.
- "busquedas_hook": 3 phrases, "busquedas_generales": 4 generic phrases about the topic.
- "titulo": max 62 characters, starts with "Top 10", curiosity but truthful. "titulos_alt": 3 alternatives. "miniatura": 2-4 words in capitals for the thumbnail.

Return ONLY this JSON (no markdown):
{{"titulo": "...", "titulos_alt": ["...", "...", "..."], "miniatura": "...",
 "hook": ["..."], "intro": ["..."],
 "entradas": [{{"n": 10, "nombre": "2-5 words", "texto": ["sentence", "..."], "busquedas": ["a", "b", "c", "d"]}}, ... down to n=1],
 "cierre": ["..."], "busquedas_hook": ["a", "b", "c"], "busquedas_generales": ["a", "b", "c", "d"]}}"""

PROMPT_VERIF = """You are a strict fact-checker for a popular-science video. Below are the entries of a Top 10 script as JSON.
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


def depurar_guion(g: dict):
    """Limpia y valida el guion de Gemini. Devuelve (guion, motivo): guion=None si no es publicable."""
    if not isinstance(g, dict):
        return None, "no es JSON"
    entradas = g.get("entradas")
    if not isinstance(entradas, list) or len(entradas) != 10:
        return None, "no hay 10 entradas"
    entradas = sorted((e for e in entradas if isinstance(e, dict)), key=lambda e: -int(e.get("n", 0) or 0))
    if [int(e.get("n", 0) or 0) for e in entradas] != list(range(10, 0, -1)):
        return None, "numeracion incorrecta"
    limpias = []
    for e in entradas:
        texto = _frases_ok(e.get("texto"), 5)
        if not texto:
            return None, f"entrada #{e.get('n')} con pocas frases validas"
        qs = [q for q in (_limpia(q) for q in e.get("busquedas", [])) if 1 <= len(q.split()) <= 5][:5]
        nombre = _limpia(e.get("nombre", "")) or f"Number {e.get('n')}"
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
    return {"titulos": titulos, "miniatura": _limpia(g.get("miniatura", ""))[:28] or "TOP 10", "hook": hook,
            "intro": _frases_ok(g.get("intro"), 0)[:2], "entradas": limpias, "cierre": cierre,
            "busquedas_hook": qs("busquedas_hook")[:4], "busquedas_generales": qs("busquedas_generales")[:6],
            "palabras": palabras}, ""


def generar_guion(tema: str):
    """Hasta 3 intentos de guion (cada intento = 1 llamada) + 1 llamada de verificacion sobre el mejor."""
    for intento in range(3):
        texto = mb._gemini_texto(PROMPT_TOP.format(tema=tema), temperature=0.8, max_tokens=14000, timeout=240)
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
        if sorted(nuevas) == list(range(1, 11)) and all(nuevas.values()):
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


def visuales_de_bloque(banco: Banco, bid: str, total: float, consultas: list, rotulo: str, k: int) -> list:
    """Segmentos [{'tipo': 'video'|'imagen', 'ruta', 'dur'}] que cubren `total` segundos con clips de 6-10 s."""
    segs, falta = [], total
    n_prev = max(1, round(total / ((CLIP_LARGO_MIN + CLIP_LARGO_MAX) / 2)))
    obj = min(CLIP_LARGO_MAX, max(CLIP_LARGO_MIN, total / n_prev))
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
        d = min(falta, CLIP_LARGO_MAX)
        segs.append({"tipo": "imagen", "ruta": ruta, "dur": d, "bloque": bid})
        falta -= d
    return segs


# ---------------------------------------------------------------- 3) personaje "Mindy" (robot-cerebro dibujado por codigo)
def dibujar_mindy(tam: int, abierta: float = 0.0, parpadeo: bool = False, t: float = 0.0) -> Image.Image:
    """RGBA tam x tam. `abierta` 0-1 abre la boca; `t` mueve la antena y el balanceo."""
    S = tam * 2
    u = S / 100.0
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dy = math.sin(t * 2.2) * 1.4 * u
    tinta = (38, 28, 72, 255)
    lw = max(2, int(1.3 * u))
    # cuerpo (hombros)
    d.rounded_rectangle((26 * u, 80 * u + dy, 74 * u, 100 * u), 6 * u, fill=(124, 77, 255, 255), outline=tinta, width=lw)
    d.ellipse((46 * u, 86 * u + dy, 54 * u, 94 * u + dy), fill=(255, 214, 64, 255), outline=tinta, width=max(1, lw - 1))
    # antena
    d.line((50 * u, 20 * u + dy, 50 * u, 8 * u + dy), fill=tinta, width=lw)
    pulso = 0.5 + 0.5 * math.sin(t * 5)
    c = (255, int(190 + 50 * pulso), int(60 + 60 * pulso), 255)
    d.ellipse((45 * u, 1 * u + dy, 55 * u, 11 * u + dy), fill=c, outline=tinta, width=lw)
    # cupula de cerebro
    d.ellipse((20 * u, 12 * u + dy, 80 * u, 54 * u + dy), fill=(172, 128, 255, 255), outline=tinta, width=lw)
    for box in ((28, 16, 52, 40), (48, 16, 72, 40), (34, 24, 66, 50)):
        d.arc(tuple(v * u + (dy if i % 2 else 0) for i, v in enumerate(box)), 200, 340, fill=(104, 60, 214, 255), width=lw)
    d.ellipse((30 * u, 18 * u + dy, 42 * u, 26 * u + dy), fill=(214, 190, 255, 255))
    # cabeza
    d.rounded_rectangle((16 * u, 40 * u + dy, 84 * u, 88 * u + dy), 15 * u, fill=(244, 244, 252, 255), outline=tinta, width=lw)
    d.rounded_rectangle((23 * u, 48 * u + dy, 77 * u, 82 * u + dy), 10 * u, fill=(24, 20, 56, 255))
    # ojos
    alto_ojo = 2.2 * u if parpadeo else 11 * u
    for cx in (38, 62):
        d.ellipse(((cx - 6) * u, 58 * u + dy - alto_ojo / 2 + 5.5 * u, (cx + 6) * u, 58 * u + dy + alto_ojo / 2 + 5.5 * u),
                  fill=(92, 225, 255, 255))
        if not parpadeo:
            d.ellipse(((cx - 3.5) * u, 56.5 * u + dy, (cx - 0.5) * u, 59.5 * u + dy), fill=(255, 255, 255, 255))
    # mejillas y boca
    for cx in (28, 72):
        d.ellipse(((cx - 2.5) * u, 70 * u + dy, (cx + 2.5) * u, 74 * u + dy), fill=(255, 130, 170, 255))
    ab = max(0.0, min(1.0, abierta))
    h = (1.6 + 8.5 * ab) * u
    d.rounded_rectangle((43 * u, 71 * u + dy, 57 * u, 71 * u + dy + h), min(h / 2, 4 * u), fill=(255, 120, 150, 255), outline=(255, 255, 255, 255), width=max(1, lw - 1))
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
    from moviepy.editor import VideoClip
    cache = {}
    def cuadro(t):
        k = int(round((t + t_ini) * FPS))
        if cache.get("k") != k:
            ab = float(env[min(k, len(env) - 1)]) if len(env) else 0.0
            parp = ((t + t_ini) % 3.4) < 0.14
            cache["k"], cache["a"] = k, np.array(dibujar_mindy(tam, ab, parp, t + t_ini))
        return cache["a"]
    dur = t_fin - t_ini
    rgb = VideoClip(lambda t: cuadro(t)[:, :, :3], duration=dur)
    msc = VideoClip(lambda t: cuadro(t)[:, :, 3] / 255.0, ismask=True, duration=dur)
    return rgb.set_mask(msc).set_start(t_ini).set_position(pos)


# ---------------------------------------------------------------- 4) montaje
def _insignia(n: int, nombre: str) -> Image.Image:
    f1, f2 = ImageFont.truetype(bl.FUENTE, 92), ImageFont.truetype(bl.FUENTE, 46)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    ancho_nombre = int(tmp.textlength(nombre.upper(), font=f2))
    w = 40 + int(tmp.textlength(f"#{n}", font=f1)) + 34 + ancho_nombre + 30
    im = Image.new("RGBA", (min(w, ANCHO - 120), 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width, 130), 28, fill=(20, 14, 48, 205))
    x = 24
    d.text((x, 65), f"#{n}", font=f1, fill=(255, 214, 64), anchor="lm", stroke_width=4, stroke_fill=(0, 0, 0))
    x += int(tmp.textlength(f"#{n}", font=f1)) + 30
    d.text((x, 65), nombre.upper(), font=f2, fill=(255, 255, 255), anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def armar_top10(segs: list, frases: list, audio_path: str, entradas: list, salida: str):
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
    capas, t0 = [], 0.0
    # subtitulos (mismo estilo que los largos de biografias)
    for f in frases:
        palabras = f["t"].split()
        trozos = [palabras[i:i + 9] for i in range(0, len(palabras), 9)] or [[]]
        pesos = [max(1, sum(len(w) for w in tr)) for tr in trozos]
        voz = f["dur"] - (0.7 if f is frases[-1] else 0.22)
        t = t0
        for tr, p in zip(trozos, pesos):
            d = max(0.4, voz * p / sum(pesos))
            if tr:
                im = bl._subtitulo(" ".join(tr))
                capas.append(ImageClip(np.array(im)).set_start(t).set_duration(d).set_position(("center", ALTO - im.height - 70)))
            t += d
        t0 += f["dur"]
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
            capas.append(clip_mascota(env, 0.0, min(INTRO_MASCOTA_S, total), tam_g, (ANCHO - tam_g - 80, ALTO - tam_g - 170)))
            if total > INTRO_MASCOTA_S + 1:
                capas.append(clip_mascota(env, INTRO_MASCOTA_S, total, tam_p, (ANCHO - tam_p - 50, ALTO - tam_p - 330)))
        except Exception as e:
            print(f"Aviso mascota: {type(e).__name__}: {mb._limpio(e)}", flush=True)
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
    f_top = ImageFont.truetype(bl.FUENTE, 150)
    d.text((48, 58), "TOP 10", font=f_top, fill=(255, 64, 64), stroke_width=8, stroke_fill=(255, 255, 255))
    f = ImageFont.truetype(bl.FUENTE, 104)
    lineas = bl._partir(texto.upper(), f, 760, d)[:3]
    y = 250
    for l in lineas:
        d.text((48, y), l, font=f, fill=(255, 214, 64), stroke_width=7, stroke_fill=(0, 0, 0)); y += 118
    if USAR_MASCOTA:
        m = dibujar_mindy(430, 0.8, False, 1.0)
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
            caps.append(f"{mmss(ini[b])} #{e['n']} {e['nombre']}")
    if "cierre" in ini:
        caps.append(f"{mmss(ini['cierre'])} Final thoughts")
    resumen = " ".join(g["hook"][:2])
    return (f"{resumen}\n\n" + "\n".join(caps) + "\n\nWhich one surprised you the most? Tell us in the comments!\n\n"
            "Stock footage: Pexels (pexels.com). Narration is a synthetic voice and the mascot is an AI-assisted cartoon.\n\n"
            "#facts #top10 #science")[:4900]


def escribir_resumen(tema, titulo, g, video_id=None):
    texto = (f"### Top 10 largo: {titulo}\nTema: {tema}\n" + (f"https://youtu.be/{video_id}\n" if video_id else "")
             + f"\nPalabras: {g['palabras']}\n\nTitulos alternativos:\n" + "\n".join(f"- {t}" for t in g["titulos"][1:])
             + "\n\nEntradas (revisalas si quieres antes de que se publique):\n"
             + "\n".join(f"- #{e['n']} {e['nombre']}: {' '.join(e['texto'])[:160]}..." for e in g["entradas"]) + "\n")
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
    print("Top 10 largo - Mind Blown", flush=True)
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
            consultas, rotulo = e["busquedas"] + g["busquedas_generales"], f"#{e['n']} | {e['nombre']}"
        elif bid == "cierre":
            consultas, rotulo = g["busquedas_generales"] + g["busquedas_hook"], "THANKS FOR WATCHING | Mind Blown"
        else:
            consultas, rotulo = g["busquedas_hook"] + g["busquedas_generales"], "TOP 10 | " + tema.upper()[:30]
        s = visuales_de_bloque(banco, bid, por_bloque[bid], consultas, rotulo, k)
        print(f"  {bid}: {por_bloque[bid]:.0f} s -> {sum(1 for x in s if x['tipo'] == 'video')} clips, "
              f"{sum(1 for x in s if x['tipo'] != 'video')} imagenes", flush=True)
        segs += s
    n_video = sum(1 for s in segs if s["tipo"] == "video")
    print(f"Clips usados: {n_video} (todos distintos) | imagenes de relleno: {len(segs) - n_video}", flush=True)
    if n_video < len(segs) * 0.5:
        raise SystemExit("Menos de la mitad del video tiene clips de Pexels: no se publica (revisa PEXELS_API_KEY y las busquedas).")

    video = armar_top10(segs, frases, audio, g["entradas"], "video_top10.mp4")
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
    tags = list(dict.fromkeys(["top 10", "facts", "mind blown", "science", "amazing facts"] + [w for w in tema.split() if len(w) > 4][:6]))
    escribir_resumen(tema, titulo, g)
    if not SUBIR:
        print("SUBIR=0: video generado, no se sube.", flush=True)
        return video
    vid = mb.subir_youtube(video, titulo, descripcion, tags, mini, sintetico=True)
    mb.actualizar_historial_clips(banco.usados & {x for x in banco.usados}, banco.evitar)
    mb.actualizar_contador(episodio + 1)
    mb.registrar_video({"episodio": episodio, "fecha": mb._utcnow().isoformat(timespec="seconds"), "video_id": vid,
                        "titulo": titulo, "duracion_s": round(dur, 1), "tema": tema, "tipo": "largo_top10",
                        "palabras": g["palabras"], "clips": n_video, "revision_horas": mb.REVISION_HORAS,
                        "version": "top10-1.0"})
    escribir_resumen(tema, titulo, g, vid)
    return vid


if __name__ == "__main__":
    main()
