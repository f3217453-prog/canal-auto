"""
MindBlown - Pipeline Top 10 Viral Moments - Version 1.14

Top 10 de datos, records y comparaciones extremas.
Todo con material libre de derechos de Pexels.
Sin copyright, alta viralidad, formato entretenido.

Novedades v1.4:
- Los pesos de las categorias se ajustan solos segun las vistas reales (YouTube API).
- Subtitulos sincronizados palabra a palabra (Whisper word_timestamps).
- Idioma del video declarado como ingles (defaultLanguage / defaultAudioLanguage).

Novedades v1.5:
- Los hooks con mas vistas del canal se pasan al prompt como patron a imitar (sin copiar palabras).
- Interruptor para pausar el futbol (FUTBOL_ACTIVO=0).
Variables de entorno opcionales: FUTBOL_ACTIVO, YOUTUBE_API_KEY.

Novedades v1.6:
- Control de ritmo: separacion minima entre videos (MIN_HORAS_ENTRE_VIDEOS).
- El angulo y el estilo de gancho no se repiten en los ultimos 3 videos (menos 'plantilla').
Saltar el control de ritmo: TEMA_MANUAL (ejecucion manual) o FORZAR_PUBLICACION=1.

Novedades v1.7:
- 3 videos al dia, uno por franja: 11, 15 y 19 h de EE. UU. Este (HORAS_PUBLICACION_ET).
- Nunca se publica de madrugada (antes de la primera franja).

Novedades v1.8 (a partir de la auditoria del canal):
- Anti-repeticion en codigo: si el titulo propuesto repite uno ya publicado (mismo titulo, o
  mismo tema concreto en los ultimos 30 dias) se pide otro a Gemini. Antes solo se le pedia 'por favor'.
- Titulos rotos (cortados, muy cortos, terminados en 'of', 'the', "Shouldn"...) se rechazan y se
  regeneran. limpiar_titulo ya no corta a mitad de palabra.
- Futbol cada ~24 h (antes 44): los 3 Shorts de futbol de la muestra estaban entre los 8 mas vistos.
  Es una prueba: vuelve al valor anterior con HORAS_ENTRE_FUTBOL=44.
- El registro se lee de GitHub una sola vez por ejecucion (antes ~10 llamadas).
- Arreglo: el historial de clips de Pexels conserva los IDs MAS RECIENTES (antes, al ser un set,
  recortaba un subconjunto al azar).

Novedades v1.9 (imagen y personaje):
- Menos cortes: los clips de Pexels duran 3-5 s (antes 1.2-2.5 s) y, si hay imagen de IA, esa imagen
  se mantiene TODO el dato con un zoom lento en lugar de 2.5 s + clips sueltos. Se vuelve a lo anterior
  con IMAGEN_COMPLETA=0, CLIP_MIN_S=1.2 y CLIP_MAX_S=2.5.
- Imagenes que encajan con cada dato: Gemini escribe ademas un campo "imagen" (descripcion visual de
  12-20 palabras) por dato y ese texto es el que recibe el generador de imagenes.
- Personaje fijo (mascota.png en la raiz del repo, o MASCOTA_PATH): sale en una esquina y 'rebota'
  mientras se habla. Si el archivo no existe, no pasa nada.
- Voz fija opcional: VOZ_FIJA=en-US-AndrewNeural usa siempre la misma voz (identidad de personaje).
- Prueba A/B visual (AB_VISUAL=1 por defecto): los videos alternan por parejas entre el montaje v18
  (cortes rapidos) y el v19 (imagen completa, menos cortes). Se guarda en registro_videos.jsonl como
  'estilo_visual' y, con YOUTUBE_API_KEY, cada ejecucion imprime la mediana de vistas de cada estilo.
  AB_VISUAL=0 fuerza siempre el estilo que marquen IMAGEN_COMPLETA / CLIP_MIN_S / CLIP_MAX_S.

Novedades v1.10 (voz, imagen y gancho pensados para que la gente se quede):
- Voces: solo voces calidas/conversacionales de Microsoft (Andrew y Brian; Ava y Emma). Se guarda la voz de
  cada video ('voz_id') y el informe de los logs compara medianas por voz.
- Imagenes: un solo sujeto claro y centrado, rostro/ojos hacia la camara si es un animal, luz suave y
  ambiente positivo (nada de escenas caoticas, gore ni susto). Mismo criterio en el negative prompt.
- Gancho 'Did you know': nuevo estilo de apertura (una pregunta CONCRETA con un dato sorprendente, no
  generica), que sale en ~1 de cada 3 videos para poder medirlo contra los demas estilos.
- El informe A/B de los logs ahora compara estilo visual, estilo de gancho y voz (con YOUTUBE_API_KEY).

Novedades v1.11 (suscriptores y enfoque del canal):
- 'Follow' pasa a 'Subscribe' en los textos de pantalla, en el cierre hablado y en la descripcion:
  en YouTube el boton se llama Suscribirse y 'follow' es vocabulario de TikTok.
- Enfoque: tres pilares (animales/naturaleza, records y futbol). Pesan menos las categorias sueltas
  (curiosidades cotidianas, datos graciosos, comparaciones, datos varios): un canal con una promesa clara
  convierte mejor a suscriptores que una cuadricula de temas distintos.
- Fuera las busquedas de stock con ninos ('kids playing soccer', 'kids laughing'): salian menores en pantalla.

Novedades v1.14 (analisis de 20 Shorts de animales con 150 mil a 10 millones de vistas + datos propios):
- Titulos con el patron de los que mas funcionan: superlativo + categoria concreta ("Top 5 Most Dangerous Birds");
  'defy logic/reality/physics' queda PROHIBIDO (26 de 48 titulos del canal lo repetian: plantilla vacia y riesgo de
  contenido repetitivo).
- Categoria nueva animal_rankings con temas que ya funcionan en otros canales (aves peligrosas, animales raros,
  extintos, hibridos, criaturas del oceano profundo...).
- Formato nuevo "Top 5 largo" (~50-70 s): los Shorts de la competencia que mas venden duran 60-160 s. Entra como
  prueba A/B con peso bajo; el ajuste automatico por mediana de vistas decide si crece o desaparece.
- Gancho: Gemini escribe 6 candidatos y elige el mejor con una rubrica (MEJORAR_GANCHO=0 lo apaga).
- Numero de cuenta atras (#5, #4...) grande en pantalla mientras suena cada dato (NUMERO_EN_PANTALLA=0 lo apaga).
- Mas cortes: ninguna imagen dura mas de IMAGEN_MAX_S (4.5 s) sin un corte con zoom distinto.
- Clips de Pexels: solo si el enlace del clip nombra lo que se busca (antes entraban clips que no coincidian).
- Ritmo: 2 videos al dia (12 y 18 h ET) en vez de 3: YouTube dice que menos y mejores gana a volumen.

Novedades v1.13 (sin personaje dibujado + mas viral, segun la auditoria de la cuadricula de Shorts):
- SIN personaje por defecto (USAR_PERSONAJE=1 lo reactiva: presentador 3D/capas/mascota siguen en el codigo).
- ROTULO FIJO arriba durante TODO el video (ETIQUETA_FIJA): la cuadricula de Shorts muestra un fotograma al azar
  (con un subtitulo cortado como "SOLID FOR MONTHS"); con el rotulo, cualquier fotograma dice de que trata el video.
- Gancho VALIDADO (hook_valido): sin fragmentos colgados ("WAS 31 -0.", "INTERNAL STRUCTURES ALLOW"); si falla se
  reemplaza por uno derivado del titulo.
- Escenas: se permite nombrar el lugar/especie/objeto concreto en la busqueda de clips (la imagen debe coincidir con lo
  que se dice; antes "White House Christmas" mostraba un arbol cualquiera).
- Nicho enfocado: animales/naturaleza y records (FUTBOL_ACTIVO=0 por defecto).

Novedades v1.12 (revision del codigo + auditoria del canal):
- Registro de GitHub: se lee en bruto (la API normal devuelve el archivo VACIO a partir de 1 MB y el
  modo 'anexar' lo sobrescribia con una sola linea). Si no se puede leer, NO se escribe ni se publica.
- Historial de clips: solo se guardan los clips que SALIERON en el video (antes todo lo descargado) y se
  descargan 4 por busqueda (antes 15): ~70% menos descargas y el historial dura semanas, no 2 videos.
- Subtitulos con los tiempos de palabra de edge-tts: Whisper deja de ser necesario (queda de respaldo, import
  perezoso; USAR_WHISPER=1 lo fuerza). x264 'veryfast' (antes 'medium'): menos minutos de Actions.
- Subida reanudable (next_chunk) y REVISION_HORAS=N: sube en privado y YouTube lo publica solo N horas despues
  (ventana para revisarlo y borrarlo en Studio). 0 = publica al momento, como antes.
- Titulos: tope a la palabra 'defy' (se detecto en 26 de 48 Shorts), emoji que encaja con el tema (antes salia el
  de la categoria: 'Boiling Places' con el balon) y emoji de respaldo si falta.
- Formatos: pesos Top 3 / Top 5 configurables (PESO_TOP3, PESO_TOP5) y ajustados solos por la mediana de vistas.
- Verificacion de datos con la busqueda de Google (si el plan la permite; si no, como antes).
- Mascota: transparencia solo en el fondo (no borra ojos ni dientes) y boca que se abre y cierra al hablar si
  existe mascota_abierta.png (MASCOTA_ABIERTA_PATH).
- Musica: carpeta musica/ del repo (mp3) con prioridad sobre los enlaces de Pixabay; se valida la descarga.
- Si el registro de GitHub no se puede leer, el pipeline sale sin publicar (antes publicaba a ciegas).
- Miniatura: recorte central (antes solo se veia la parte superior). datetime.utcnow() reemplazado.
"""
import os
import datetime
import io
import re
import time
import random
import requests
import asyncio
import json
import base64
import statistics
import xml.etree.ElementTree as ET
from urllib.parse import quote
import edge_tts
from PIL import Image, ImageDraw, ImageFont, ImageOps
if not hasattr(Image, "ANTIALIAS"):  # v1.12: MoviePy 1.0.3 usa Image.ANTIALIAS, que Pillow >= 10 elimino
    Image.ANTIALIAS = Image.LANCZOS
from moviepy.editor import (
    VideoFileClip, AudioFileClip, CompositeVideoClip,
    ImageClip, concatenate_videoclips, concatenate_audioclips
)
from moviepy.audio.AudioClip import CompositeAudioClip
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PEXELS_API_KEY = os.environ["PEXELS_API_KEY"]
YOUTUBE_CLIENT_ID = os.environ["YOUTUBE_CLIENT_ID"]
YOUTUBE_CLIENT_SECRET = os.environ["YOUTUBE_CLIENT_SECRET"]
YOUTUBE_REFRESH_TOKEN = os.environ["YOUTUBE_REFRESH_TOKEN"]
HF_TOKEN = os.environ["HF_TOKEN"]

RESOLUCION = (1080, 1920)
HF_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"
MODELOS_GEMINI = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]

# Datos (vidIQ/YouTube): los primeros 3s deciden 'viewed vs swiped away'.
# La voz arranca en t=0 (sin silencio); el texto-gancho solo se superpone.
DURACION_HOOK = 0.0
DURACION_TEXTO_HOOK = 2.4
CLIP_MIN = float(os.environ.get("CLIP_MIN_S", "3.0"))   # v1.9: antes 1.2
CLIP_MAX = float(os.environ.get("CLIP_MAX_S", "5.0"))   # v1.9: antes 2.5
IMAGEN_MAX_S = float(os.environ.get("IMAGEN_MAX_S", "4.5"))  # v1.14: corte con zoom distinto cada tanto
NUMERO_EN_PANTALLA = os.environ.get("NUMERO_EN_PANTALLA", "1").strip() != "0"
MEJORAR_GANCHO = os.environ.get("MEJORAR_GANCHO", "1").strip() != "0"
IMAGEN_COMPLETA = os.environ.get("IMAGEN_COMPLETA", "1").strip() != "0"  # imagen IA durante todo el dato
MASCOTA_PATH = os.environ.get("MASCOTA_PATH", "mascota.png")
MASCOTA_ABIERTA_PATH = os.environ.get("MASCOTA_ABIERTA_PATH", "mascota_abierta.png")  # v1.12: pose con la boca abierta (opcional)
PRESENTADOR_PATH = os.environ.get("PRESENTADOR_PATH", "presentador.png")  # v1.13: presentador que abre el video (opcional)
PRESENTADOR_ABIERTA_PATH = os.environ.get("PRESENTADOR_ABIERTA_PATH", "presentador_abierta.png")
PRESENTADOR_GLB_DIR = os.environ.get("PRESENTADOR_GLB_DIR", "presentador_glb")  # v1.14: cabeza realista (.glb con blendshapes ARKit)
PRESENTADOR3D_DIR = os.environ.get("PRESENTADOR3D_DIR", "presentador3d")  # v1.13: presentador 3D (three.js + Playwright)
PRESENTADOR_NOMBRE = os.environ.get("PRESENTADOR_NOMBRE", "MAX  ·  MIND BLOWN")  # v1.13: rotulo bajo el presentador al inicio
PRESENTADOR_FPS = int(os.environ.get("PRESENTADOR_FPS", "30"))
PRESENTADOR_DIR = os.environ.get("PRESENTADOR_DIR", "presentador")  # v1.13: carpeta con las capas del presentador animado
PRESENTADOR_INTRO_SEG = float(os.environ.get("PRESENTADOR_INTRO_SEG", "3.0"))  # segundos en grande al inicio
MASCOTA_ALTO_MAX = int(os.environ.get("MASCOTA_ALTO_MAX", "300"))  # v1.12: altura maxima (px) para no pisar el gancho

# ---- v1.12: interruptores nuevos (todos opcionales; los valores por defecto son los recomendados) ----
X264_PRESET = os.environ.get("X264_PRESET", "veryfast")  # antes 'medium': 2-3 veces mas lento en Actions
REVISION_HORAS = float(os.environ.get("REVISION_HORAS", "0"))  # >0: sube en privado y programa la publicacion
MAX_DESCARGAS_POR_CONSULTA = int(os.environ.get("MAX_DESCARGAS_POR_CONSULTA", "4"))  # antes 15
CONSULTAS_GENERICAS = int(os.environ.get("CONSULTAS_GENERICAS", "6"))  # busquedas genericas por video (antes 12)
USAR_WHISPER = os.environ.get("USAR_WHISPER", "0").strip() == "1"  # 1 = Whisper en vez de los tiempos de edge-tts
VERIFICAR_CON_BUSQUEDA = os.environ.get("VERIFICAR_CON_BUSQUEDA", "1").strip() != "0"
MAX_DEFY_ULTIMOS = int(os.environ.get("MAX_DEFY_ULTIMOS", "0"))  # max. de titulos con 'defy' entre los 4 ultimos
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={clave}"


def _utcnow():
    """UTC sin zona horaria, igual que el antiguo datetime.utcnow() (obsoleto desde Python 3.12)."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def _limpio(e) -> str:
    """Texto de un error sin la clave de Gemini (las URL de la API la llevan dentro)."""
    t = f"{type(e).__name__}: {e}"
    return t.replace(GEMINI_API_KEY, "***") if GEMINI_API_KEY else t

NEGATIVE_PROMPT = (
    "deformed hands, extra fingers, mutated, blurry, watermark, text, "
    "logo, disfigured face, low quality, low resolution, duplicate, "
    "scary, creepy, gore, blood, cluttered background"
)

VOCES = [
    "en-US-AndrewNeural",
    "en-US-GuyNeural",
    "en-GB-RyanNeural",
    "en-AU-WilliamNeural",
    "en-US-ChristopherNeural",
    "en-GB-ThomasNeural",
    "en-US-JennyNeural",
    "en-GB-SoniaNeural",
]

# Una sola voz por video. Los videos alternan: episodio impar = voz de hombre,
# episodio par = voz de mujer (ver main). Dentro de cada genero se elige al azar.
# v1.10: solo voces calidas y conversacionales (Microsoft describe a Andrew como calida y cercana, a Ava como
# brillante y agradable y a Emma como amable y clara para explicar). Las demas se quitaron de la rotacion.
# Para volver al pool anterior basta con volver a anadir los nombres (o fijar una con VOZ_FIJA).
VOCES_HOMBRE = ["en-US-AndrewNeural", "en-US-BrianNeural"]
VOCES_MUJER = ["en-US-AvaNeural", "en-US-EmmaNeural"]

MUSICA = [
    "https://cdn.pixabay.com/download/audio/2022/03/15/audio_c8c8a73467.mp3",
    "https://cdn.pixabay.com/download/audio/2022/01/27/audio_d0c6ff1d24.mp3",
    "https://cdn.pixabay.com/download/audio/2021/11/25/audio_5bbc9a1a1c.mp3",
    "https://cdn.pixabay.com/download/audio/2021/08/09/audio_99bbbd8a4c.mp3",
    "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3",
    "https://cdn.pixabay.com/download/audio/2022/08/02/audio_884fe92c21.mp3",
    "https://cdn.pixabay.com/download/audio/2021/04/07/audio_c1a9a6a8c2.mp3",
    "https://cdn.pixabay.com/download/audio/2022/10/25/audio_946bc4b6b5.mp3",
]
VOLUMEN_MUSICA = 0.20  # antes 0.15 - un poco mas presente sin tapar la voz

CATEGORIAS = {
    "mind_blowing_facts": {
        "peso": 2,
        "tags_extra": ["didyouknow", "sciencefacts", "spacefacts", "oceanfacts",
                        "historyfacts", "bodyfacts", "randomfacts", "factsdaily"],
        "temas": [
            "facts about Earth that sound fake but are true",
            "space facts so extreme they sound fake but are true",
            "facts about the ocean that sound fake but are true",
            "history facts so wild they sound like fiction",
            "science facts that sound fake but are 100% true",
            "facts about the human body that sound fake but are true",
            "facts about time and the universe that break your brain",
        ],
        "consultas_broll": [
            "space galaxy stars universe", "deep ocean underwater",
            "earth aerial view planet", "science laboratory",
            "ancient ruins historical", "microscope cells science",
            "volcano aerial dramatic", "coral reef underwater",
            "northern lights aurora", "desert aerial drone",
            "glacier ice melting", "rainforest aerial",
        ],
        "color_sub": "#9B59B6",
        "emoji_titulo": "😱",
    },
    "animal_superpowers": {
        "peso": 6,
        "tags_extra": ["animalfacts", "wildlife", "animals", "nature",
                        "rareanimals", "animalkingdom", "wildanimals", "biology"],
        "temas": [
            "animal facts that sound fake but are true",
            "animal abilities that sound made up but are real",
            "the rarest animals on Earth and why they exist",
            "animal survival abilities that sound fake but are true",
            "the most intelligent animals and what they can really do",
            "animal senses that sound impossible but are real",
            "animals with real abilities that seem like superpowers",
        ],
        "consultas_broll": [
            "eagle hunting prey slow motion", "whale breaching ocean",
            "cheetah running fast", "octopus underwater",
            "lion hunting wildlife", "dolphin jumping ocean",
            "bear catching fish river", "wolves running pack",
            "shark underwater dramatic", "bird of prey diving",
            "elephant herd wildlife", "gorilla wildlife close up",
        ],
        "color_sub": "#FF8C00",
        "emoji_titulo": "🦁",
    },
    "human_achievements": {
        "peso": 2,
        "tags_extra": ["worldrecords", "engineering", "architecture", "records",
                        "extremesports", "humanachievements", "construction", "megastructures"],
        "temas": [
            "man-made structures that defy logic",
            "structures that seem physically impossible but exist",
            "world records that sound fake but are true",
            "engineering achievements that defy logic",
            "the most extreme structures humans have ever built",
            "human achievements that sound fake but are true",
            "records that seem impossible but were actually broken",
        ],
        "consultas_broll": [
            "extreme sports athlete", "skydiving aerial view",
            "mountain climbing extreme", "motorcycle stunt",
            "construction crane building", "bridge engineering",
            "rocket launch space", "athlete breaking record",
            "parkour urban extreme", "base jumping cliff",
            "swimming competition", "gymnastics athlete",
        ],
        "color_sub": "#FFD700",
        "emoji_titulo": "🏆",
    },
    "sports_records": {
        "peso": 2,
        "tags_extra": ["sportsfacts", "sports", "athletes", "olympics",
                        "sportsrecords", "fastest", "strongest", "sportstrivia"],
        "temas": [
            "sports records that sound fake but are true",
            "the most unbelievable feats in Olympic history",
            "athlete physical abilities that sound impossible but are real",
            "unbeatable sports records that may never be broken",
            "sports facts that sound made up but are real",
            "the fastest, strongest and highest feats in sports history",
            "strange sports and rules that sound fake but are real",
        ],
        "consultas_broll": [
            "athlete sprinting track slow motion", "basketball game slow motion",
            "soccer stadium crowd night", "weightlifting gym barbell",
            "marathon runners city", "swimmer underwater pool",
            "tennis serve slow motion", "cyclist road race",
            "stadium aerial night lights", "boxing training gym",
            "high jump athlete", "ski jumping winter",
        ],
        "color_sub": "#2ECC71",
        "emoji_titulo": "🥇",
    },
    "guinness_records": {
        "peso": 5,
        "tags_extra": ["guinnessworldrecords", "worldrecords", "records",
                        "recordbreaking", "weirdrecords", "biggest", "smallest",
                        "unbelievable"],
        "nota": "Not affiliated with Guinness World Records. Records can be broken, "
                "so figures may have changed since this video.",
        "temas": [
            "Guinness World Records that sound fake but are true",
            "the strangest Guinness World Records ever set",
            "the biggest and smallest things in Guinness World Records",
            "Guinness World Records for the human body",
            "record-breaking animals in Guinness World Records",
            "Guinness World Records in food and eating",
            "record-breaking things people built or collected",
        ],
        "consultas_broll": [
            "crowd cheering celebration", "trophy gold medal close up",
            "stopwatch timer close up", "giant skyscraper looking up",
            "hot air balloons sunrise", "strongman lifting heavy",
            "fireworks night sky", "huge pile of food close up",
            "world map globe spinning", "judge notebook clipboard",
            "confetti celebration slow motion", "stack of books library",
        ],
        "color_sub": "#F1C40F",
        "emoji_titulo": "📜",
    },
    "everyday_curiosities": {
        "peso": 0.5,
        "tags_extra": ["funfacts", "foodfacts", "moneyfacts", "techfacts",
                        "languagefacts", "everydayfacts", "factsyoudidntknow", "curiosities"],
        "temas": [
            "everyday objects with facts that sound fake but are true",
            "food facts that sound fake but are true",
            "facts about money that sound fake but are true",
            "facts about words and language that sound fake but are true",
            "facts about technology that sound fake but are true",
            "facts about your daily life that sound fake but are true",
        ],
        "consultas_broll": [
            "coffee beans close up", "cooking kitchen close up",
            "honey dripping slow motion", "city street time lapse",
            "coins money close up", "old books pages turning",
            "clock time lapse", "smartphone hands close up",
            "food market colorful", "sunrise window morning",
            "keyboard typing close up", "supermarket shelves",
        ],
        "color_sub": "#E67E22",
        "emoji_titulo": "🤔",
    },
    "natural_phenomena": {
        "peso": 4,
        "tags_extra": ["naturephenomena", "extremeweather", "earthfacts",
                        "naturedocumentary", "weatherfacts", "planetearth"],
        "temas": [
            "natural phenomena that sound fake but are real",
            "extreme weather events that sound fake but are true",
            "places on Earth that sound fake but are real",
            "natural events so rare they sound made up",
        ],
        "consultas_broll": [
            "extreme weather lightning storm", "tornado funnel cloud dramatic",
            "volcanic eruption lava", "aurora borealis night sky",
            "giant wave ocean storm", "earthquake destruction dramatic",
            "meteor shower night sky", "flood river overflow",
            "ice storm frozen tree", "desert sand storm",
            "waterspout ocean tornado", "hailstorm dramatic",
        ],
        "color_sub": "#00BFFF",
        "emoji_titulo": "🤯",
    },
    "extreme_comparisons": {
        "peso": 3,
        "tags_extra": ["comparison", "vs", "extremes", "sidebyside",
                        "worldfacts", "geography", "didyouknowfacts"],
        "temas": [
            "extreme comparisons that sound fake but are true",
            "the richest vs the poorest places on Earth",
            "the fastest vs the slowest things in nature",
            "extremes in the animal kingdom that sound made up",
        ],
        "consultas_broll": [
            "desert extreme heat", "arctic ice landscape",
            "skyscraper city aerial", "rural village aerial",
            "cheetah running fast", "sloth slow motion",
            "whale ocean giant", "hummingbird tiny fast",
            "ancient ruins historical", "modern city futuristic",
            "volcano aerial dramatic", "glacier ice melting",
        ],
        "color_sub": "#FF4444",
        "emoji_titulo": "🔥",
    },
}

# ---- Contenido nuevo: mas records, datos graciosos y cosas virales ----
CATEGORIAS["guinness_records"]["temas"] += [
    "the longest, tallest and heaviest records ever certified",
    "records set by people doing ordinary things for way too long",
    "the most ridiculous things anyone has ever turned into a world record",
    "animal records that humans can't even come close to",
    "food records that will make your stomach hurt",
    "record-breaking machines, robots and vehicles",
    "the youngest and oldest record holders ever",
    "world records that happened by accident",
]
CATEGORIAS["sports_records"]["temas"] += [
    "sports records so unbelievable that people thought they were typos",
    "the most absurd comebacks and upsets in sports history",
    "records by athletes that defy human biology",
    "the strangest rules and traditions in sports around the world",
]
CATEGORIAS["everyday_curiosities"]["temas"] += [
    "fun facts that will make you the star of any conversation",
    "fun facts about things you touch every single day",
    "fun facts that sound like jokes but are completely true",
    "fun facts about your phone, the internet and social media",
    "fun facts about sleep, dreams and your brain",
    "fun facts about colors, sounds and your senses",
]
CATEGORIAS["funny_fun_facts"] = {
    "peso": 4,
    "tags_extra": ["funfacts", "funnyfacts", "weirdfacts", "randomfacts",
                    "didyouknow", "factsyoudidntknow", "crazyfacts", "triviatime"],
    "temas": [
        "weird fun facts so funny you will want to send them to a friend",
        "true facts that sound like bad jokes",
        "the dumbest laws and rules that actually exist",
        "ridiculous true stories from history that sound made up",
        "fun facts about animals acting like tiny weirdos",
        "facts about food that will change how you see your lunch",
        "the strangest jobs and records people actually have",
        "facts so random they feel illegal to know",
    ],
    "consultas_broll": [
        "funny animal close up", "surprised face reaction", "confetti celebration slow motion",
        "cat funny", "dog funny face", "puppy playing", "colorful food close up",
        "crowd laughing", "dancing funny", "party fun", "monkey funny", "penguin walking",
    ],
    "color_sub": "#FF5CA8",
    "emoji_titulo": "😂",
}
CATEGORIAS["viral_world_records"] = {
    "peso": 4,
    "tags_extra": ["worldrecords", "guinnessworldrecords", "recordbreaker", "unbelievable",
                    "biggest", "fastest", "mostextreme", "crazyrecords"],
    "nota": "Not affiliated with Guinness World Records. Records can be broken, so figures "
            "may have changed since this video.",
    "temas": [
        "world records that everyone thinks are fake but are verified",
        "the most viral world records of all time",
        "record-breaking stunts that went viral around the world",
        "the craziest records ever set by one person",
        "world records that took years of insane dedication",
        "the biggest and most expensive things ever made",
        "records in nature that no human has ever beaten",
        "the fastest, tallest and deepest things ever recorded",
    ],
    "consultas_broll": [
        "crowd cheering celebration", "trophy gold medal close up", "stopwatch timer close up",
        "giant skyscraper looking up", "fireworks night sky", "athlete celebrating victory",
        "stadium crowd", "confetti celebration slow motion", "mountain summit climber",
        "race car speed", "huge crowd concert", "drone aerial city",
    ],
    "color_sub": "#FFB300",
    "emoji_titulo": "🏅",
}
# v1.11: tres pilares -> animales/naturaleza (animal_superpowers, natural_phenomena), records (guinness,
# viral_world_records, human_achievements) y futbol (cadencia aparte). Lo demas pesa poco.
for _k, _w in {"mind_blowing_facts": 1.5, "animal_superpowers": 8, "human_achievements": 0.5,
               "sports_records": 0.5, "guinness_records": 1.5, "everyday_curiosities": 0.3,
               "natural_phenomena": 4, "extreme_comparisons": 1, "funny_fun_facts": 1,
               "viral_world_records": 1.5}.items():
    CATEGORIAS[_k]["peso"] = _w

# v1.14: temas que ya funcionan en canales de animales con millones de vistas (solo el TEMA; el guion es propio).
CATEGORIAS["animal_rankings"] = {
    **CATEGORIAS["animal_superpowers"],
    "peso": 9,
    "temas": [
        "the most dangerous birds in the world", "the weirdest animals on Earth",
        "calm-looking animals that are secretly aggressive", "extinct animals scientists are trying to bring back",
        "hybrid animals that really exist", "animals that are the biggest of their kind",
        "the rarest white animals in the world", "terrifying creatures of the deep ocean that are real",
        "animals with abilities that seem to defy physics", "sea creatures that look like prehistoric monsters",
        "the smallest animals of their kind", "animals that survive where nothing should survive",
        "the loudest animals on Earth", "animals with the strangest ways of sleeping",
        "the fastest animals in the world and how they do it", "animals that can regrow body parts",
        "the most venomous creatures in the world", "animals with the strongest bite",
        "the smartest birds in the world", "animals that live the longest",
    ],
}

CONSULTAS_RESPALDO = [
    "dramatic nature cinematic", "slow motion water",
    "aerial drone landscape", "extreme weather dramatic",
]

# Formatos variables para dar mas ritmo y evitar que todo se sienta igual.
# Top 5 pesa mas porque suele retener mejor en Shorts (video mas corto y rapido).
FORMATOS = [
    # v1.12: en una muestra de 12 Shorts, 3 de los 4 mejores eran Top 5. Pesos casi iguales y ajuste automatico
    # por la mediana de vistas (ver ajustar_pesos_por_rendimiento). Se cambian con PESO_TOP3 / PESO_TOP5.
    {"nombre": "Top 3", "inicio": 3, "palabras": "30-42", "peso": float(os.environ.get("PESO_TOP3", "4"))},
    {"nombre": "Top 5", "inicio": 5, "palabras": "45-58", "peso": float(os.environ.get("PESO_TOP5", "5"))},
    {"nombre": "Top 10", "inicio": 10, "palabras": "100-130", "peso": 0},
    # v1.14: los Shorts de animales con mas vistas de otros canales duran 60-160 s. Prueba A/B con peso bajo: se
    # registra como "Top 5 largo" y el ajuste automatico (mediana de vistas) decide si sube o baja.
    {"nombre": "Top 5 largo", "titulo_nombre": "Top 5", "inicio": 5, "palabras": "105-130",
     "peso": float(os.environ.get("PESO_TOP5_LARGO", "2.5")),
     "regla_duracion": ("This video is the LONG format (about 50-70 seconds spoken): give EACH entry 3-4 sentences "
                        "(this overrides 'Each entry: 1-2 punchy sentences'): the fact, a surprising detail, a comparison "
                        "the viewer can picture, and a reaction. Plant a new surprise or a mini-cliffhanger every ~8 "
                        "seconds so nobody swipes away.")},
]
FORMATOS.append(
    # v1.15: formato RETO (inspirado en 'BODY TEST #30' de Mind Blown Official: 1,6K vistas en 7 h con un canal chico).
    # El espectador participa: pregunta con respuesta sorprendente, cuenta atras 3-2-1 y respuesta. Se mide aparte (A/B).
    {"nombre": "Reto", "titulo_nombre": "Quiz", "inicio": 3, "palabras": "50-65",
     "peso": float(os.environ.get("PESO_RETO", "3")),
     "patrones": [
         "Only 1 In 7 People Can Name These [Category]  (a stat-style promise about a CHALLENGE for the viewer)",
         "Can You Guess Which [Animal/Thing] Is Real? [Category] Quiz",
         "Animal IQ Test #[number 1-99]: Only 3% Get 3/3",
         "Most People Get This [Category] Question Wrong",
     ],
     "regla_duracion": ("This video is the CHALLENGE format (a quiz the viewer plays): replace the 'countdown' idea with "
                        "3 ROUNDS (n=3, 2, 1). Each round = ONE short question about the topic (max 12 words) whose true "
                        "answer is surprising, then the words 'Think about it. Three, two, one.', then the answer plus ONE "
                        "wild detail with a concrete number. The hook is a stat-style promise ('Only 1 in 7 people get "
                        "all three.') and must not reveal any answer. Round 1 is the hardest and ends with the Insanity "
                        "Meter. The closing line asks the viewer to comment their score (0, 1, 2 or 3). These rules override the cliffhanger and countdown rules.")},
)
REGLA_DURACION_CORTA = "Total spoken length: about 20-35 seconds; shorter beats longer."


# Angulos de narracion: cambian la ESTRUCTURA del guion entre videos para que
# no parezcan una misma plantilla (riesgo de 'contenido repetitivo' en YouTube).
ANGULOS = [
    "MYTH FLIP: each entry starts with a belief most people hold, then flips it with the real fact.",
    "SCALE SHOCK: compare each fact to something from everyday life so the viewer feels the size (e.g. 'that's like...').",
    "WOULD YOU SURVIVE: frame each entry as 'imagine you were there' and what it would do to a human.",
    "RANKED BY INSANITY: the narrator rates each entry out of 10 on the Insanity Meter, with a quick reason.",
    "THE UNFAIR ONES: each entry is an example of nature or the world being unfairly extreme, with a wry joke.",
    "PLOT TWIST: each entry begins like a normal fact, then takes a surprising turn in the last sentence.",
]


def obtener_tendencias() -> str:
    """Tendencias de HOY, todo automatico: 1) API de YouTube (vistas/hora) si hay
    YOUTUBE_API_KEY; 2) si no hay clave o falla, Gemini con busqueda de Google."""
    for nombre, fn in (("youtube", obtener_tendencias_youtube),
                       ("rss", obtener_tendencias_rss),
                       ("wikipedia", obtener_tendencias_wikipedia),
                       ("gemini", obtener_tendencias_gemini)):
        texto = fn()
        if texto:
            META["tend_fuente"] = nombre
            return texto
    META["tend_fuente"] = "ninguna"
    return ""


CONSULTAS_TENDENCIA = [
    "curiosidades animales", "datos curiosos", "naturaleza increible", "animales extremos",
    "fenomenos naturales", "sabias que", "records increibles", "ciencia curiosidades",
    "animales que no sabias", "el mar profundo",
]


_REGISTRO_CACHE = None  # v1.8: el registro se lee de GitHub una sola vez por ejecucion
_REGISTRO_ERROR = False  # v1.12: True si GitHub esta configurado pero el registro no se pudo leer


def _gh_headers(raw: bool = False) -> dict:
    h = {"Authorization": f"token {os.environ.get('GH_TOKEN', '')}"}
    if raw:
        h["Accept"] = "application/vnd.github.raw"  # contenido en bruto: tambien funciona con archivos > 1 MB
    return h


def _gh_leer_texto(ruta: str) -> tuple:
    """Lee un archivo del repo. Devuelve (texto, estado) con estado 'ok', 'no_existe', 'error' o 'sin_config'.
    v1.12: la lectura normal (JSON base64) devuelve el contenido VACIO en archivos de mas de 1 MB, asi que
    el registro parecia vacio y se rompian el anti-repeticion y el control de ritmo; con 'raw' llega entero."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not repo or not os.environ.get("GH_TOKEN", ""):
        return "", "sin_config"
    try:
        r = requests.get(f"https://api.github.com/repos/{repo}/contents/{ruta}",
                         headers=_gh_headers(raw=True), timeout=30)
        if r.status_code == 200:
            return r.content.decode("utf-8", errors="replace"), "ok"
        if r.status_code == 404:
            return "", "no_existe"
        print(f"Aviso GitHub leyendo {ruta}: HTTP {r.status_code}", flush=True)
    except Exception as e:
        print(f"Aviso GitHub leyendo {ruta}: {type(e).__name__}", flush=True)
    return "", "error"


def _leer_registro() -> list:
    """Registros de videos anteriores (repo de GitHub + copia local)."""
    global _REGISTRO_CACHE, _REGISTRO_ERROR
    if _REGISTRO_CACHE is not None:
        return list(_REGISTRO_CACHE)
    texto, estado = _gh_leer_texto("registro_videos.jsonl")
    lineas = texto.splitlines() if estado == "ok" else []
    if not lineas:
        try:
            with open("registro_videos.jsonl", encoding="utf-8") as f:
                lineas = f.read().splitlines()
        except Exception:
            pass
    if estado == "error" and not lineas:
        _REGISTRO_ERROR = True  # no hay forma de saber que se publico ya: puede_publicar_ahora() saldra sin publicar
    out = []
    for l in lineas:
        try:
            out.append(json.loads(l))
        except Exception:
            continue
    _REGISTRO_CACHE = out
    return list(out)


def _fuentes_usadas() -> set:
    """Titulos en espanol ya usados como inspiracion."""
    return {str(d.get("fuente_es", "")).strip().lower() for d in _leer_registro() if d.get("fuente_es")}


def _bloque_recientes(n: int = 14) -> str:
    """Pide a Gemini no repetir los temas de los ultimos videos (antes salian dos
    videos casi identicos seguidos, p. ej. 'Impossible Animal Senses' x2)."""
    titulos = [str(d.get("titulo", "")) for d in _leer_registro()[-n:] if d.get("titulo")]
    if not titulos:
        return ""
    lista = "\n".join(f"- {t}" for t in titulos)
    hooks = [str(d.get("hook", "")) for d in _leer_registro()[-n:] if d.get("hook")]
    bloque = ("ALREADY PUBLISHED RECENTLY (do NOT repeat these subjects or animals; pick something"
              " clearly different):\n" + lista + "\n")
    if hooks:
        bloque += ("RECENT HOOKS (your hook must NOT reuse their first words, wording or pattern):\n"
                   + "\n".join(f"- {h}" for h in hooks) + "\n")
    return bloque


# ===== CALIDAD DE TITULOS Y ANTI-REPETICION (v1.8) =====
_TIT_STOP = {
    "top", "the", "a", "an", "of", "that", "who", "to", "in", "on", "at", "for", "with", "and",
    "or", "but", "is", "was", "by", "from", "as", "you", "your", "this", "these", "those", "it",
    "its", "are", "be", "than", "more", "most",
}
_TIT_GANCHO = {
    "defy", "defies", "logic", "physics", "biology", "sound", "sounds", "fake", "jokes", "like",
    "nobody", "can", "explain", "unbeatable", "impossible", "insane", "bizarre", "facts", "fact",
    "secrets", "secret", "actually", "unfair", "wild", "extremes", "extreme", "records", "record",
    "real", "true", "shouldnt", "exist", "believe", "wont", "cant", "shock", "shocking", "crazy",
    "unbelievable", "mind", "blowing",
}
# Palabras con las que un titulo completo NO termina (frase cortada).
_TIT_COLGANTES = {
    "the", "a", "an", "of", "to", "in", "on", "at", "for", "with", "and", "or", "but", "is", "was",
    "are", "were", "by", "from", "as", "who", "that", "this", "these", "those", "his", "her",
    "their", "its", "my", "your", "our", "than", "into", "about",
}
# Restos de contracciones cortadas en el apostrofe: "Shouldn't" -> "Shouldn".
_TIT_RESTOS = {
    "shouldn", "couldn", "wouldn", "didn", "isn", "aren", "wasn", "weren", "hasn", "haven",
    "hadn", "doesn", "mustn", "needn", "won", "don", "can", "ain",
}
_EMOJI_FIN = re.compile("(?:\\s*[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+)+\\s*$")


def _tokens_titulo(t: str) -> list:
    t = t.lower()
    t = re.sub(r"[\u2019']", "", t)
    t = re.sub(r"#\w+", " ", t)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return [w for w in t.split() if not w.isdigit()]


def _raiz(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def _clave_titulo(t: str) -> str:
    return " ".join(_raiz(w) for w in _tokens_titulo(t))


def _tema_titulo(t: str) -> set:
    return {_raiz(w) for w in _tokens_titulo(t) if w not in _TIT_STOP and w not in _TIT_GANCHO}


def titulo_roto(titulo: str) -> str:
    """Devuelve el motivo si el titulo no es publicable (cortado, muy corto...), o ''."""
    cuerpo = _EMOJI_FIN.sub("", titulo or "").strip()
    palabras = [w for w in cuerpo.split() if re.search(r"[A-Za-z0-9]", w)]
    if len(palabras) < 3:
        return f"muy corto ({len(palabras)} palabras)"
    ultima = re.sub(r"[^a-z]", "", palabras[-1].lower())
    if ultima in _TIT_COLGANTES:
        return f"termina en '{ultima}' (frase cortada)"
    if ultima in _TIT_RESTOS and not palabras[-1].endswith(("?", "!", ".")):
        return f"termina en '{ultima}' (contraccion cortada)"
    if cuerpo.endswith(("'", ":", ",", "-", "(", "/")):
        return "termina en signo suelto"
    if cuerpo.count("(") != cuerpo.count(")"):
        return "parentesis sin cerrar"
    return ""


def titulo_repetido(titulo: str, dias: int = 30, umbral: float = 0.6) -> str:
    """Devuelve el motivo si el titulo repite uno ya publicado, o ''.
    - Mismo titulo (ignorando numeros): siempre.
    - Mismo tema concreto (>= 2 palabras de tema en comun): solo dentro de `dias` dias.
    Los titulos genericos de una sola palabra de tema ('Football Facts...') solo se bloquean
    si son identicos, para no penalizar formatos que funcionan."""
    clave, tema = _clave_titulo(titulo), _tema_titulo(titulo)
    limite = _utcnow() - datetime.timedelta(days=dias)
    for d in _leer_registro():
        previo = str(d.get("titulo", ""))
        if not previo:
            continue
        if _clave_titulo(previo) == clave:
            return f"mismo titulo que '{previo}'"
        try:
            t = datetime.datetime.fromisoformat(str(d.get("fecha")))
        except Exception:
            continue
        if t < limite:
            continue
        tema_prev = _tema_titulo(previo)
        if len(tema) >= 2 and len(tema_prev) >= 2:
            sim = len(tema & tema_prev) / len(tema | tema_prev)
            if sim >= umbral:
                return f"tema parecido a '{previo}' (similitud {sim:.2f})"
    return ""
_DEFY_RE = re.compile(r"\b(?:defy|defies|defied|defying)\b", re.I)


def _defy_recientes(n: int = 4) -> int:
    """Cuantos de los ultimos n titulos publicados llevan 'defy/defies' (en la auditoria: 26 de 48)."""
    return sum(1 for d in _leer_registro()[-n:] if _DEFY_RE.search(str(d.get("titulo", ""))))


def titulo_exceso_defy(titulo: str) -> str:
    """Motivo si el titulo usa 'defy' y ya hay MAX_DEFY_ULTIMOS o mas entre los 4 ultimos, o ''."""
    if _DEFY_RE.search(titulo or "") and _defy_recientes() >= MAX_DEFY_ULTIMOS:
        return "'defy' ya aparece en los titulos recientes (plantilla repetida)"
    return ""


PATRONES_TITULO = [
    "Top 5 Most [Adjective] [Category] In The World  (e.g. 'Top 5 Most Dangerous Birds')",
    "5 Weirdest [Category] On Earth  (e.g. '5 Weirdest Animals On Earth')",
    "[Category] That Look Calm But Are Secretly Deadly  (use a real category: sharks, birds, snakes...)",
    "5 [Category] Scientists Are Trying To Bring Back  (only when true for the topic)",
    "5 [Category] That Look Fake (But Are Real)",
    "Top 3 Rarest [Category] Nobody Has Seen",
    "5 [Category] Bigger Than You Think",
    "The Most [Adjective] [Animal] On Earth, Explained",
    "5 [Category] That Should Not Exist",
]


def _patron_titulo(formato: dict = None) -> str:
    return random.choice((formato or {}).get("patrones") or PATRONES_TITULO)


def _regla_titulo() -> str:
    """Linea que se inserta en TITLE RULES del prompt."""
    alternativas = "'Shouldn't Exist', 'Sounds Fake', 'Too Weird To Be True', 'Nobody Believes', 'Breaks The Rules'"
    if _defy_recientes() >= MAX_DEFY_ULTIMOS:
        return ("- Do NOT use the words 'defy', 'defies' or 'defying' in the title (recent titles overused them). "
                "Use another promise, for example " + alternativas + ".")
    return ("- Use 'defies logic' only when it truly fits; most titles should use another promise, for example "
            + alternativas + ".")


def asegurar_emoji_final(titulo: str, emoji: str) -> str:
    """Si el titulo no termina en emoji, anade el de la categoria."""
    if _EMOJI_FIN.search(titulo or ""):
        return titulo
    return f"{titulo} {emoji}".strip()


# ===== FIN CALIDAD DE TITULOS Y ANTI-REPETICION =====


# ===== APRENDIZAJE POR RENDIMIENTO (v1.4) =====
MEJORES_HOOKS = []  # se rellena en ajustar_pesos_por_rendimiento()


PROMPT_GANCHOS = """You write the first 2 seconds of a YouTube Short (the viewer decides to stay or swipe away in that time).
Video title: {titulo}
Topic: {tema}
Current hook: {hook}
The video ends with this line, and the hook must be able to follow it when the video loops: {cierre}
Script (the hook must be TRUE according to it):
{guion}

Write 6 different hooks (4-9 words each), then pick the single strongest.
Rubric: (1) a COMPLETE sentence with a verb or a question; (2) names the SPECIFIC subject or a number from the script;
(3) opens a curiosity gap or makes a surprising claim the viewer must see resolved; (4) plain words, no jargon;
(5) never starts with "This", "Did you know", "Bet you", "Number"; (6) no lies or exaggeration the script does not support.
Return ONLY valid JSON, no markdown: {{"candidatos": ["...", "..."], "mejor": "..."}}"""


def mejorar_gancho(contenido: dict, tema: str) -> str:
    """v1.14: pide 6 ganchos a Gemini y se queda con el mejor segun la rubrica. Si algo falla o el elegido no pasa
    hook_valido, deja el gancho actual."""
    actual = str(contenido.get("hook", "")).strip()
    if not MEJORAR_GANCHO:
        return actual
    try:
        txt = _gemini_texto(PROMPT_GANCHOS.format(
            titulo=limpiar_titulo(contenido.get("titulo", "")), tema=tema, hook=actual,
            cierre=str(contenido.get("cierre", "")), guion=str(contenido.get("guion", ""))[:1500]),
            temperature=0.9, max_tokens=1024)
        d = _json_de(txt) or {}
        mejor = re.sub(r"\s+", " ", str(d.get("mejor", ""))).strip().strip('"')
        recientes = {h.lower() for h in (str(x.get("hook", "")) for x in _leer_registro()[-30:])}
        if mejor and hook_valido(mejor) and len(mejor.split()) <= 9 and mejor.lower() not in recientes:
            return mejor
    except Exception as e:
        print(f"Aviso mejorar_gancho: {_limpio(e)}", flush=True)
    return actual


def _bloque_mejores_hooks() -> str:
    """Los hooks de los videos con mas vistas, como PATRON a imitar (no a copiar)."""
    if not MEJORES_HOOKS:
        return ""
    lista = "\n".join(f"- {h}" for h in MEJORES_HOOKS)
    return ("HOOKS THAT PERFORMED BEST ON THIS CHANNEL (learn the PATTERN: how specific, how short,"
            " what emotion; do NOT reuse their words, subject or structure):\n" + lista + "\n")


def vistas_de_videos(ids: list) -> dict:
    """Vistas actuales de una lista de videos (YouTube Data API). Cuesta 1 unidad
    de cuota por cada 50 videos. Sin YOUTUBE_API_KEY devuelve {}."""
    clave = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not clave or not ids:
        return {}
    out = {}
    for i in range(0, len(ids), 50):
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                             params={"part": "statistics", "id": ",".join(ids[i:i + 50]),
                                     "key": clave}, timeout=30)
            if r.status_code != 200:
                print(f"Aviso vistas: HTTP {r.status_code}", flush=True)
                continue
            for it in r.json().get("items", []):
                out[it["id"]] = int(it.get("statistics", {}).get("viewCount", 0))
        except Exception as e:
            print(f"Aviso vistas: {e}", flush=True)
    return out


def _ajustar_formatos(maduros: list, vistas: dict, min_videos: int = 6):
    """v1.12: ajusta el peso de Top 3 / Top 5 con la MEDIANA de vistas de cada formato (la mediana
    aguanta mejor un video viral suelto). Necesita >= min_videos maduros por formato."""
    por_fmt = {}
    for d in maduros:
        if d["video_id"] in vistas and d.get("formato"):
            por_fmt.setdefault(d["formato"], []).append(vistas[d["video_id"]])
    medianas = {f: statistics.median(v) for f, v in por_fmt.items() if len(v) >= min_videos}
    if len(medianas) < 2:
        return
    media_global = sum(medianas.values()) / len(medianas)
    if media_global <= 0:
        return
    for f in FORMATOS:
        if f["nombre"] in medianas and f["peso"] > 0:
            factor = max(0.5, min(2.0, medianas[f["nombre"]] / media_global))
            f["peso"] = max(0.5, f["peso"] * factor)
    print("Pesos de formato por rendimiento: " + " | ".join(
        f"{f['nombre']}={f['peso']:.1f}" for f in FORMATOS if f["peso"] > 0), flush=True)


def ajustar_pesos_por_rendimiento(min_videos: int = 3, horas_min: int = 48):
    """Sube el peso de las categorias con mas vistas medias y baja el de las flojas.
    Solo cuenta videos con >= horas_min de vida y categorias con >= min_videos.
    No se acumula: los pesos base se reinician en cada ejecucion."""
    ahora = _utcnow()
    maduros = []
    for d in _leer_registro():
        try:
            t = datetime.datetime.fromisoformat(str(d["fecha"]))
        except Exception:
            continue
        if d.get("video_id") and d.get("categoria") and (ahora - t).total_seconds() > horas_min * 3600:
            maduros.append(d)
    maduros = maduros[-150:]
    vistas = vistas_de_videos([d["video_id"] for d in maduros])
    if not vistas:
        return
    # Hooks de los 3 videos con mas vistas (solo videos que no son de futbol).
    ranking = sorted((d for d in maduros if d["video_id"] in vistas and d.get("hook")
                      and not str(d.get("categoria", "")).startswith("fut_")),
                     key=lambda d: vistas[d["video_id"]], reverse=True)
    MEJORES_HOOKS[:] = [str(d["hook"]).strip() for d in ranking[:3]
                        if vistas[d["video_id"]] > 0]
    try:  # informe A/B de los logs (mediana de vistas por estilo visual, gancho, voz y, desde v1.12, formato)
        for campo, etiqueta in (("estilo_visual", "visual"), ("estilo_hook", "gancho"), ("voz_id", "voz"),
                                ("formato", "formato")):
            grupos = {}
            for d in maduros:
                if d["video_id"] in vistas and d.get(campo):
                    grupos.setdefault(d[campo], []).append(vistas[d["video_id"]])
            if grupos:
                print(f"A/B {etiqueta} (vistas): " + " | ".join(
                    f"{k}: n={len(v)} mediana={statistics.median(v):.0f}" for k, v in sorted(grupos.items())), flush=True)
    except Exception as e:
        print(f"Aviso informe A/B: {e}", flush=True)
    try:
        _ajustar_formatos(maduros, vistas)
    except Exception as e:
        print(f"Aviso pesos de formato: {e}", flush=True)
    por_cat = {}
    for d in maduros:
        if d["video_id"] in vistas:
            por_cat.setdefault(d["categoria"], []).append(vistas[d["video_id"]])
    medias = {c: sum(v) / len(v) for c, v in por_cat.items()
              if len(v) >= min_videos and c in CATEGORIAS and not CATEGORIAS[c].get("futbol")}
    if len(medias) < 2:
        print("Pesos por rendimiento: aun no hay datos suficientes", flush=True)
        return
    media_global = sum(medias.values()) / len(medias)
    if media_global <= 0:
        return
    for c, m in medias.items():
        factor = max(0.5, min(2.0, m / media_global))
        CATEGORIAS[c]["peso"] = max(0.3, CATEGORIAS[c]["peso"] * factor)
    print("Pesos ajustados por rendimiento: " +
          " | ".join(f"{c}={CATEGORIAS[c]['peso']:.1f}" for c in medias), flush=True)


FEEDS_TRENDS_GEO = ["MX", "ES", "AR", "CO"]
BUSQUEDAS_NOTICIAS = [
    "animales", "descubren especie", "ciencia descubrimiento", "récord mundial",
    "fenómeno natural", "océano criatura", "espacio astronomía", "cuerpo humano científicos",
]
BUSQUEDAS_RECORDS = [
    "new Guinness World Record when:3d", "world record broken when:2d",
    "world's largest OR smallest OR fastest record when:3d", "record-breaking animal when:3d",
    "scientists discover record when:2d",
]
_UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) MindBlownShorts/1.0"}


def _titulos_rss(url: str) -> list:
    """Titulos de un feed RSS (sirve para Google Trends y Google News; tolera
    cualquier espacio de nombres y devuelve [] si algo falla)."""
    try:
        r = requests.get(url, headers=_UA, timeout=15)
        if r.status_code != 200:
            print(f"Aviso RSS {url[:70]}: HTTP {r.status_code}", flush=True)
            return []
        raiz = ET.fromstring(r.content)
        out = []
        for it in raiz.iter():
            etiqueta = it.tag.split("}")[-1]
            if etiqueta in ("title", "news_item_title") and it.text:
                t = re.sub(r"\s+-\s+[^-]{2,40}$", "", it.text.strip())  # quita " - Medio"
                if t and t.lower() not in ("google news", "trending searches", "daily search trends"):
                    out.append(t)
        return out
    except Exception as e:
        print(f"Aviso RSS {url[:70]}: {e}", flush=True)
        return []


def obtener_tendencias_rss() -> str:
    """Lo MAS reciente (horas, no dias): 'Tendencias' de Google en varios paises
    hispanohablantes + titulares de Google Noticias de las ultimas 24 h sobre
    animales, ciencia, naturaleza y records. Feeds RSS publicos, sin clave.
    Gemini convierte los titulares en TEMAS atemporales (no noticias)."""
    titulos = []
    for geo in FEEDS_TRENDS_GEO:
        titulos += _titulos_rss(f"https://trends.google.com/trending/rss?geo={geo}")
    for q in random.sample(BUSQUEDAS_NOTICIAS, 4):
        gl = random.choice([("MX", "es-419"), ("ES", "es"), ("AR", "es-419")])
        url = (f"https://news.google.com/rss/search?q={quote(q + ' when:1d')}"
               f"&hl={gl[1]}&gl={gl[0]}&ceid={gl[0]}:{gl[1]}")
        titulos += _titulos_rss(url)
    # Records y primicias recientes (ingles): "datos nuevos" para el publico objetivo
    for q in random.sample(BUSQUEDAS_RECORDS, 2):
        url = (f"https://news.google.com/rss/search?q={quote(q)}"
               "&hl=en-US&gl=US&ceid=US:en")
        titulos += _titulos_rss(url)
    titulos = list(dict.fromkeys(titulos))[:200]
    if len(titulos) < 5:
        print("Tendencias RSS: pocos titulares, se omite", flush=True)
        return ""
    prompt = (
        "These are headlines and trending searches from the last hours (Spanish and English):\n"
        + "; ".join(titulos) +
        "\n\nSelect up to 5 that point to a TIMELESS fascinating subject about animals, nature, science, "
        "space, the ocean, the human body, prehistory or world records (e.g. a headline about a new "
        "deep-sea species -> topic: deep-sea creatures). Skip politics, celebrities, sports matches, "
        "TV, crimes, accidents, tragedies, anything about living people. Return ONLY a JSON list, no "
        'markdown: [{"titulo_es": "the exact headline or search term", "topic_en": "English topic line"}]. '
        "Return [] if none fit."
    )
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048}}
    for modelo in MODELOS_GEMINI:
        try:
            u = ("https://generativelanguage.googleapis.com/v1beta/models/"
                 f"{modelo}:generateContent?key={GEMINI_API_KEY}")
            g = requests.post(u, json=body, timeout=60)
            if g.status_code != 200:
                continue
            texto = g.json()["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\[.*\]", texto, re.S)
            items = json.loads(m.group(0)) if m else []
            usadas = _fuentes_usadas()
            items = [i for i in items if isinstance(i, dict) and i.get("titulo_es")
                     and i["titulo_es"].strip().lower() not in usadas][:5]
            if not items:
                print("Tendencias RSS: nada encaja con el canal ahora mismo", flush=True)
                return ""
            META["tendencias_es"] = [i["titulo_es"] for i in items]
            print("Tendencias (RSS hoy): " + " | ".join(META["tendencias_es"]), flush=True)
            lista = "\n".join(f"- {i['titulo_es']} (topic: {i.get('topic_en', '')})" for i in items)
            return ("WHAT PEOPLE ARE READING AND SEARCHING RIGHT NOW (last hours/days; includes new world records):\n" + lista +
                    "\nBASE this video on ONE of them; it REPLACES the topic above. Do not report the news: make"
                    " an ORIGINAL English countdown about the fascinating subject behind it, in your own words,"
                    " using only facts you are highly confident about (never invent numbers). Open with the"
                    " timely angle ('everyone is talking about...') only if it is true. VIRAL FORMULA: apply the"
                    " psychological pattern that makes people stop (counterintuitive claim, shocking number,"
                    " direct question, strong emotion); the first 2 seconds must open a question the viewer"
                    " needs answered. In the JSON, set \"tendencia_usada\" to the EXACT text you chose.\n")
        except Exception as e:
            print(f"Aviso tendencias RSS ({modelo}): {_limpio(e)}", flush=True)
    return ""


def obtener_tendencias_wikipedia() -> str:
    """Temas que MAS visita la gente en Wikipedia en espanol (ayer). API publica,
    sin clave y estable: cuando algo se vuelve viral (un animal, un fenomeno, un
    descubrimiento) sube ahi. Gemini filtra solo lo que encaja con el canal."""
    try:
        ayer = _utcnow() - datetime.timedelta(days=1)
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
               f"es.wikipedia/all-access/{ayer:%Y/%m/%d}")
        r = requests.get(url, headers={"User-Agent": "MindBlownShorts/1.0 (educational channel)"}, timeout=30)
        if r.status_code != 200:
            print(f"Aviso tendencias Wikipedia: HTTP {r.status_code}", flush=True)
            return ""
        arts = r.json()["items"][0]["articles"]
        titulos = [a["article"].replace("_", " ") for a in arts
                   if ":" not in a["article"] and a["article"] != "Portada"][:120]
        if not titulos:
            return ""
        prompt = (
            "These are the most visited Spanish Wikipedia articles yesterday:\n" + "; ".join(titulos) +
            "\n\nSelect up to 5 that are about animals, nature, science, space, the ocean, the human body, "
            "dinosaurs/prehistory or world records and would make a fascinating fact video. Skip politics, "
            "celebrities, sports matches, TV, crimes, people who are alive. Return ONLY a JSON list, no "
            'markdown: [{"titulo_es": "article title", "topic_en": "English topic line"}]. Return [] if none fit.'
        )
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048}}
        for modelo in MODELOS_GEMINI:
            try:
                u = ("https://generativelanguage.googleapis.com/v1beta/models/"
                     f"{modelo}:generateContent?key={GEMINI_API_KEY}")
                g = requests.post(u, json=body, timeout=60)
                if g.status_code != 200:
                    continue
                texto = g.json()["candidates"][0]["content"]["parts"][0]["text"]
                m = re.search(r"\[.*\]", texto, re.S)
                items = json.loads(m.group(0)) if m else []
                usadas = _fuentes_usadas()
                items = [i for i in items if isinstance(i, dict) and i.get("titulo_es")
                         and i["titulo_es"].strip().lower() not in usadas][:5]
                if not items:
                    print("Tendencias Wikipedia: nada encaja con el canal hoy", flush=True)
                    return ""
                META["tendencias_es"] = [i["titulo_es"] for i in items]
                print("Tendencias (Wikipedia ES): " + " | ".join(META["tendencias_es"]), flush=True)
                lista = "\n".join(f"- {i['titulo_es']} (topic: {i.get('topic_en', '')})" for i in items)
                return ("TOPICS SPANISH-SPEAKERS ARE SEARCHING FOR RIGHT NOW (most visited Spanish Wikipedia"
                        " articles yesterday):\n" + lista +
                        "\nBASE this video on ONE of them; it REPLACES the topic above. Write an ORIGINAL English"
                        " script in your own words; use only facts you are highly confident about (never invent"
                        " numbers). VIRAL FORMULA: apply the psychological pattern that makes people stop"
                        " (counterintuitive claim, shocking number, direct question, strong emotion); the first"
                        " 2 seconds must open a question the viewer needs answered. In the JSON, set"
                        " \"tendencia_usada\" to the EXACT Spanish title you chose.\n")
            except Exception as e:
                print(f"Aviso tendencias Wikipedia ({modelo}): {_limpio(e)}", flush=True)
    except Exception as e:
        print(f"Aviso tendencias Wikipedia: {e}", flush=True)
    return ""


def obtener_tendencias_gemini() -> str:
    """Plan automatico SIN clave extra: Gemini con busqueda de Google (grounding)
    encuentra de que se habla HOY en espanol (animales, ciencia, naturaleza, records)
    y devuelve datos con cifras que luego pasan por la verificacion. Solo usa la
    GEMINI_API_KEY que ya tienes. Si el plan gratuito no incluye busqueda: cadena vacia."""
    hoy = datetime.date.today().isoformat()
    prompt = (
        f"Today is {hoy}. Using Google Search, find 5 topics that are trending TODAY or this week "
        "in Spanish-speaking countries (YouTube, TikTok, news, social media) and that are about "
        "animals, nature, science, space, the ocean, the human body or world records. Skip politics, "
        "celebrities, tragedies, crimes and health advice. For each topic give: a Spanish title as "
        "people see it, an English topic line, and 2-3 verifiable facts with numbers taken from "
        "reliable sources. Return ONLY a JSON list, no markdown: "
        '[{"titulo_es": "...", "topic_en": "...", "hechos": ["...", "..."]}]'
    )
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 4096}}
    for modelo in MODELOS_GEMINI:
        try:
            url = ("https://generativelanguage.googleapis.com/v1beta/models/"
                   f"{modelo}:generateContent?key={GEMINI_API_KEY}")
            r = requests.post(url, json=body, timeout=90)
            if r.status_code != 200:
                print(f"Aviso tendencias Gemini ({modelo}): HTTP {r.status_code}", flush=True)
                continue
            texto = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            m = re.search(r"\[.*\]", texto, re.S)
            items = json.loads(m.group(0)) if m else []
            usadas = _fuentes_usadas()
            items = [i for i in items if isinstance(i, dict) and i.get("titulo_es")
                     and i["titulo_es"].strip().lower() not in usadas][:5]
            if not items:
                continue
            META["tendencias_es"] = [i["titulo_es"] for i in items]
            print("Tendencias (Gemini+Google): " + " | ".join(META["tendencias_es"]), flush=True)
            bloques = []
            for i in items:
                hechos = "; ".join(str(h) for h in i.get("hechos", [])[:3])
                bloques.append(f"- {i['titulo_es']} | topic: {i.get('topic_en', '')} | facts found: {hechos}")
            return ("TODAY'S TRENDING TOPICS IN SPANISH (found with Google Search; facts need your own"
                    " double-check):\n" + "\n".join(bloques) +
                    "\nPick ONE that is a verifiable subject for this channel (animals, nature, science,"
                    " records, the human body, space, the ocean); it REPLACES the topic above. Write an"
                    " ORIGINAL English script in your own words and structure; never copy any video or"
                    " article. Use only facts you are confident about. VIRAL FORMULA: apply the psychological"
                    " pattern that makes people stop (curiosity gap, shocking number, direct question,"
                    " strong emotion); the first 2 seconds must open a question the viewer needs answered."
                    " In the JSON, set \"tendencia_usada\" to the EXACT Spanish title you based it on,"
                    " or \"\" if you used none.\n")
        except Exception as e:
            print(f"Aviso tendencias Gemini ({modelo}): {_limpio(e)}", flush=True)
    return ""


def obtener_tendencias_youtube() -> str:
    """Shorts en espanol que MAS rapido ganan vistas en las ultimas ~36 horas
    (vistas por hora, no vistas totales, para captar lo que es viral HOY).
    Requiere YOUTUBE_API_KEY (gratis). Coste: 3 busquedas (~300) + 1 consulta de
    estadisticas (1 unidad) de 10.000 diarias. Se usan solo para elegir el TEMA:
    el guion se escribe original en ingles. Sin clave o si falla: cadena vacia."""
    clave = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not clave:
        return ""
    try:
        ahora = _utcnow()
        desde = (ahora - datetime.timedelta(hours=36)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ids, vistos = [], set()
        for consulta in random.sample(CONSULTAS_TENDENCIA, 3):
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={"part": "snippet", "type": "video", "videoDuration": "short",
                        "order": "viewCount", "publishedAfter": desde, "maxResults": 15,
                        "q": consulta, "relevanceLanguage": "es",
                        "regionCode": random.choice(["ES", "MX", "AR", "CO", "US"]),
                        "key": clave}, timeout=30)
            r.raise_for_status()
            for it in r.json().get("items", []):
                vid = it["id"]["videoId"]
                if vid not in vistos:
                    vistos.add(vid)
                    ids.append(vid)
        if not ids:
            return ""
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "statistics,snippet", "id": ",".join(ids[:50]), "key": clave},
            timeout=30)
        r.raise_for_status()
        usadas = _fuentes_usadas()
        candidatos = []
        for it in r.json().get("items", []):
            titulo = it["snippet"]["title"].strip()
            if titulo.lower() in usadas:
                continue
            vistas = int(it.get("statistics", {}).get("viewCount", 0))
            pub = datetime.datetime.strptime(it["snippet"]["publishedAt"][:19], "%Y-%m-%dT%H:%M:%S")
            horas = max((ahora - pub).total_seconds() / 3600, 1.0)
            candidatos.append((vistas / horas, vistas, titulo))
        candidatos.sort(reverse=True)
        top = candidatos[:6]
        if not top:
            return ""
        META["tendencias_es"] = [t[2] for t in top]
        print("Tendencias ES (vistas/hora): " + " | ".join(f"{t[2]} ({t[0]:.0f}/h)" for t in top), flush=True)
        lista = "\n".join(f"- {t[2]}  (~{t[0]:.0f} views/hour)" for t in top)
        return ("TODAY'S VIRAL SPANISH SHORTS (titles only, fastest-growing in the last 36h):\n" + lista +
                "\nIf ONE of them is about a verifiable subject that fits this channel (animals, nature,"
                " science, records, the human body, space, the ocean), BASE this video on that SUBJECT"
                " and it REPLACES the topic above. Rules: never translate or imitate the title or the"
                " original video; write your own English script from what you reliably know, with your"
                " own wording, examples and structure. SKIP anything about politics, celebrities or real"
                " private people, tragedies, crimes, health advice, or anything you cannot verify. If none"
                " fits, ignore this list. VIRAL FORMULA: before writing, study WHY these titles make people stop"
                " (curiosity gap, a shocking number, an extreme superlative, a direct question, a"
                " forbidden-sounding promise, high emotion) and apply the SAME psychological pattern to"
                " your English hook, title and thumbnail text, in your own words. The first 2 seconds"
                " must create a question the viewer needs answered; never give away the answer early."
                " In the JSON, set \"tendencia_usada\" to the EXACT Spanish title"
                " you based it on, or \"\" if you used none.\n")
    except Exception as e:
        print(f"Aviso tendencias: {e}", flush=True)
        return ""


META = {}  # datos del video actual para el registro (tema, formato, angulo, voz...)


# Estilos de gancho: se elige UNO al azar por video, para que cada video empiece
# distinto (antes casi todos abrian con "this sounds fake / number 1 will break...").
HOOK_ESTILOS = [
    "SPECIFIC NUMBER: open with one concrete, startling number or measurement from the video.",
    "ABOUT YOU: open with a question about the viewer's own body, habits or life that the video answers.",
    "MID-ACTION: open as if the scene is already happening (\"Right now, somewhere in the ocean, ...\").",
    "CONTRADICTION: state something that contradicts what everybody believes, in 6-8 words.",
    "CONFESSION: open with a first-person reaction (\"I still can't get over this one animal.\").",
    "TINY MYSTERY: open with an unanswered question that only entry #1 answers.",
    "DIRECT CLAIM: name the subject plainly and make a bold claim about it (\"Octopuses have three hearts. That's the boring part.\").",
    "STAT PROMISE: 'Only 1 in 7 people can ...' / 'Only 3% get this right.' about something THIS video shows (never invent a real statistic; use it as a challenge, e.g. 'Most people can't name all three.').",
    "CHALLENGE: dare the viewer (\"Name an animal that can do this. You can't.\").",
    "DID YOU KNOW: open with the exact words 'Did you know' followed by ONE specific, surprising fact about THIS video's subject (max 9 words in total), then go straight into the countdown. Never a vague question: the fact must be concrete (an animal, a number, a place).",
]
CTA_FINALES = [
    "COMMENT YOUR NUMBER! SUBSCRIBE: TOMORROW'S #1 IS WILDER",
    "WHICH ONE SHOCKED YOU? SUBSCRIBE FOR TOMORROW'S",
    "DROP A NUMBER BELOW. SUBSCRIBE FOR MORE",
    "WHICH ONE WINS? COMMENT + SUBSCRIBE",
    "TOMORROW'S IS WILDER. SUBSCRIBE SO YOU DON'T MISS IT",
]
CTA_MITAD = [
    "SUBSCRIBE: NEW WILD #1 EVERY DAY",
    "STAY FOR #1 - IT'S THE WILDEST",
    "SUBSCRIBE FOR DAILY MIND-BLOWERS",
    "WAIT FOR NUMBER 1...",
]


def _elegir_sin_repetir(opciones: list, campo: str, n: int = 3) -> str:
    """Elige al azar una opcion cuya etiqueta (texto antes de ':') no se uso en los
    ultimos n videos. Menos parecido entre videos = menos riesgo de 'contenido plantilla'."""
    recientes = {str(d.get(campo, "")) for d in _leer_registro()[-n:]}
    libres = [o for o in opciones if o.split(":")[0] not in recientes] or opciones
    return random.choice(libres)


def elegir_estilo_hook(opciones=None) -> str:
    opciones = opciones or HOOK_ESTILOS
    dyk = [o for o in opciones if o.startswith("DID YOU KNOW")]
    h = _elegir_sin_repetir([o for o in opciones if o not in dyk] or opciones, "estilo_hook")
    # v1.10: 'Did you know' sale en ~1 de cada 3 videos (si no salio en los ultimos 3) para poder medirlo.
    recientes = {str(d.get("estilo_hook", "")) for d in _leer_registro()[-3:]}
    if dyk and "DID YOU KNOW" not in recientes and random.random() < 0.34:
        h = dyk[0]
    META["estilo_hook"] = h.split(":")[0]
    return h


def elegir_angulo() -> str:
    a = _elegir_sin_repetir(ANGULOS, "angulo")
    META["angulo"] = a.split(":")[0]
    return a


def elegir_formato() -> dict:
    pesos = [f["peso"] for f in FORMATOS]
    return random.choices(FORMATOS, weights=pesos, k=1)[0]


PROMPT_SISTEMA = """You are a viral YouTube Shorts narrator for MindBlown channel.
You create fast-paced {formato_nombre} countdowns about mind-blowing facts, extreme records, and incredible comparisons.
Your proven winning formula is the "sounds fake but is true" angle —
this style has consistently gotten the most views on this channel. Vary the exact wording from video to video.
Your style is like a fast-paced trivia narrator — calm but enthusiastic, with genuine amazement.

Create a {formato_nombre} countdown about: {tema}

NARRATOR IDENTITY (this is what makes viewers follow the channel, not just the facts):
- You are "the MindBlown narrator": curious, a bit sarcastic, always amazed.
- Give your OWN opinion or reaction in every entry (not just the fact) — a joke, a
  comparison, a "honestly, I can't get over this". This original voice is the product.
- RECURRING SEGMENT: for entry #1, always end it with the Insanity Meter, e.g.
  "Insanity Meter: 9 out of 10." (vary the number 7-10). Viewers will wait for it.
- ANGLE FOR THIS VIDEO (follow it, it changes the structure): {angulo}
{inspiracion}

HOOK RULES (most critical — determines 70-90% of views):
- Under 8 words, about 2 seconds when spoken
- HOOK STYLE FOR THIS VIDEO (follow it): {estilo_hook}
- The hook must contain something SPECIFIC to THIS video's subject (an animal, a number, a place),
  never a generic line that could open any video.
- NEVER use these overused openers: "This sounds fake", "100% real", "Number 1 will break your brain",
  "Bet you didn't know", "This should not be possible", "Scientists cannot explain".
- Must stop someone mid-scroll instantly
- OPEN LOOP: the hook promises a payoff that only arrives at #1 (or at the last round); it never reveals #1.
- The first spoken entry starts within 2 seconds of the hook, with no greeting or intro.
- It must be a COMPLETE phrase with a subject and a verb or a clear promise ("Frogs can freeze solid and live"); never a fragment that starts or ends mid-sentence.

COUNTDOWN RULES:
- Start with hook IMMEDIATELY — no intro, no filler
- Number from {formato_inicio} down to 1
- Each entry: 1-2 punchy sentences with ONE specific, verifiable, mind-blowing detail.
  Write like you're telling a friend something wild, not reading a textbook —
  use casual, punchy phrasing, vary sentence length and rhythm entry to entry
  so it doesn't feel like a monotone list. A few entries can open with a quick
  rhetorical question ("Think that's wild? ...") or a one-word reaction
  ("Insane, right? ...") to break the pattern — but don't overuse this, vary it.
- Build amazement progressively — each entry more incredible than the last
- Near the middle, add ONE short line of tension like "but wait, it gets crazier..."
- Entry #1 is a CLIFFHANGER: reveal about 80% of it, build suspense before the final detail.
- {regla_duracion}
- #1: the most jaw-dropping, unbelievable entry — must deliver on the hype
- Keep it PG — no violence, no gore, family-friendly amazement
- END the script with ONE short closing line (max 14 words) that does 3 things:
  (1) asks viewers to COMMENT, varying the ask each time: a number ("Comment the number that shocked you most."), a this-or-that between two entries, or "which one would you try?",
  (2) gives a reason to subscribe by teasing tomorrow's topic ("Subscribe — tomorrow: the animal that never dies."),
  (3) its LAST 2-4 words must flow naturally back into the hook, so when the
  video replays it feels like one endless loop (e.g. the line ends on an open
  phrase like "...and honestly, this sounds" / "...because this should not be").
  Do not write "like and subscribe" — always give a concrete reason instead.
- Never claim "caught on camera" or "recorded live" — frame everything as
  facts, records, and things that exist or are true, not footage of an event.
- ACCURACY (critical): include ONLY facts you are highly confident are true.
  Never invent a number, name, place or date. If you are not sure about a
  detail, choose a different fact instead of guessing.
- RECORDS (sports and Guinness World Records): state the record plainly with its
  number (distance, time, weight, count) and say "according to Guinness World
  Records" or "the official record" only when you are confident. Records get
  broken, so use wording like "the record stood at" or "at last count" instead
  of "the current record is". Do not name private individuals; famous record
  holders and athletes are fine.
- SPORTS: use stats, records and rules, never describe specific match footage.
- Each entry must contain a concrete number, name or comparison — no vague claims
  like "some people" or "scientists say" without saying what.

PERSONALITY (this is what makes people like and follow):
- Talk TO the viewer: use "you" and "your" often ("You won't believe...", "Guess what happens next").
- Show real emotion: surprise, disbelief, a little humor. Never sound like an encyclopedia.
- Add a tiny cliffhanger before the biggest entries ("Number 2 sounds like a joke...").
- A short reaction like "Wait, what?!" or "No way." can follow a big fact, written
  as part of the same narration. Use 2-4 in a Top 5 or Top 10, 1-2 in a Top 3.

HUMOR & ENGAGEMENT (make it genuinely fun, not an encyclopedia):
- At least one joke or playful roast every 2 entries (an absurd comparison, a mock-outraged reaction,
  talking about the animal or record like a rival: "Show-off.", "Nature really said: hold my beer.").
- Use sharp, short reactions between facts ("Nope.", "Absolutely not.", "Why is this real?").
- Whenever the topic allows, include at least ONE world record or a "first ever / biggest ever /
  fastest ever" item. State the record with its exact figure and what it beat.
- Build a tiny rivalry or debate the viewer wants to settle in the comments ("Fight me if you
  think #2 is crazier.").

TITLE RULES:
- Under 40 characters (mobile truncates longer)
- Vary the structure from video to video: it can start with a number, a question or a bold statement; use "{formato_nombre}" only some of the time
- Vary the wording naturally — "Sound(s) Fake", "Defies Logic", "Will Shock You",
  "Nobody Believes" are all good options, but do not repeat the exact same
  phrase in every single title
- End the title with ONE emoji that fits THIS video's own subject (a shark -> 🦈, a stadium -> 🏟️, a record -> 🏆); use {emoji} only if nothing fits, and never use ⚽ unless the topic is football (no hashtags in the title)
{regla_titulo}
- TITLE PATTERN FOR THIS VIDEO (patterns copied from the best-performing animal Shorts on YouTube; fill the brackets with the real subject, keep it SPECIFIC): {patron_titulo}
- A specific superlative + a concrete category beats a vague promise. Never write 'Defy Logic', 'Defy Reality', 'Defy Physics' or 'Defy Biology'.
- Make it a PROMISE or CONTRADICTION that opens a question (e.g. "Top 3 Animals That Shouldn't Exist")

STRUCTURE: write exactly {formato_inicio} entries (numbered {formato_inicio} down to 1), one object each.
For EACH entry give "escena": a stock-footage search phrase (2-4 words, ENGLISH) that literally
shows the main subject of THAT entry's fact (e.g. entry about octopus hearts -> "octopus underwater";
about a sprinter -> "sprinter track slow motion"). The viewer must SEE what the voice is saying.
Use concrete nouns that exist in stock libraries and NAME the specific species, place, landmark or object the fact is about
(e.g. "white house exterior", "etruscan shrew", "eiffel tower night"); never abstract words, brands or people's names.
The footage must match the fact: if the fact is about the White House, do not search for a generic Christmas tree.
Also give "imagen" for EACH entry: ONE vivid, concrete, photorealistic description (12-20 words, ENGLISH)
of the exact scene that illustrates THAT entry's fact, written for an AI image generator (subject,
setting, camera angle, lighting). ONE clear subject, centered, on an uncluttered background; if it is an
animal or a person, show the face and eyes looking toward the camera. Calm, warm, awe-inspiring mood: never
scary, gory or chaotic. No text, no logos, no named people.

Also provide a short "miniatura" line: 3-5 words in ALL CAPS summarizing the single
most shocking fact from the whole list (used as bold text on the video thumbnail,
separate from the hook and title).

STRICT: {formato_palabras} words ENGLISH ONLY in total across all "texto" fields plus "cierre" (reactions included). Every word earns its place.

Return ONLY valid JSON, no markdown, no backticks:
{{
"hook": "...(under 8 words, stops scroll instantly)...",
"entradas": [{{"n": {formato_inicio}, "texto": "...(1-2 punchy sentences, includes the number)...", "escena": "...(2-4 word stock footage phrase showing THIS fact)...", "imagen": "...(12-20 words: vivid photorealistic scene illustrating THIS fact, for an AI image generator)..."}}, "...continue one object per number down to n=1..."],
"cierre": "...(closing line, max 14 words: comment a number + tease tomorrow + flows back into the hook)...",
"titulo": "...(under 40 chars, ends with ONE emoji that fits the subject)...",
"miniatura": "...(3-5 words ALL CAPS, the single most shocking fact)...",
"comentario": "...(a pinned-comment question under 18 words that makes viewers answer with a number or a choice, e.g. 'Be honest: which number surprised you? 1, 2 or 3?')...",
"tendencia_usada": "...(exact Spanish trend title you based this on, or empty string)...",
"tags": ["mindblown", "{formato_tag}", "facts", "...10-14 more tags, ALL relevant to this video: its subjects (animals, places, records), plus 3-4 short search phrases people really type (e.g. \\"world record\\", \\"animal facts\\"); no unrelated words..."]
}}"""


def normalizar_contenido(c: dict) -> dict:
    """Construye guion, escenas y proporciones (para sincronizar cada imagen con el
    momento en que se narra su dato). Si el modelo devuelve el formato antiguo
    (guion + escenas) se mantiene tal cual, con reparto uniforme."""
    entradas = [e for e in c.get("entradas", []) if isinstance(e, dict) and e.get("texto")]
    if entradas:
        cierre = str(c.get("cierre", "")).strip()
        partes = [str(e["texto"]).strip() for e in entradas]
        c["guion"] = " ".join(partes + ([cierre] if cierre else []))
        c["escenas"] = [str(e.get("escena") or "nature cinematic") for e in entradas]
        c["imagenes_desc"] = [str(e.get("imagen") or e.get("escena") or "nature cinematic") for e in entradas]
        pesos = [len(t.split()) for t in partes]
        if cierre:
            pesos[-1] += len(cierre.split())
        hook_n = len(str(c.get("hook", "")).split())
        pesos[0] += hook_n  # el gancho se dice antes del primer dato
        c["proporciones"] = pesos
    else:
        c.setdefault("proporciones", None)
    return c


PROMPT_VERIFICAR = """{busqueda}You are a strict fact-checker for a trivia channel.
Below is a JSON list of entries (each has a fact in "texto" and a stock-footage phrase in "escena").
For EACH entry decide if every number, name, place and claim is accurate and uncontroversial.
If an entry has ANY doubtful, exaggerated or unverifiable detail, REPLACE it with a different
fact on the same topic that you are highly confident is true (keep the same "n", keep the same
tone, 1-2 punchy sentences, and update "escena" and "imagen" to match the new fact). Keep correct entries
exactly as they are. For any world-record claim keep it ONLY if you are sure it is a well-known, long-standing,
officially recognized record with that exact figure; otherwise replace it. Never add words like "reportedly" to hide doubt; replace the fact instead.
Return ONLY valid JSON, no markdown: {{"entradas": [...same structure...], "cambiadas": <number of entries you replaced>}}

ENTRIES:
{entradas}"""


def _gemini_texto(prompt: str, temperature: float = 0.2, max_tokens: int = 4096,
                  buscar: bool = False, timeout: int = 90) -> str:
    """Una llamada a Gemini probando cada modelo de MODELOS_GEMINI. Con buscar=True activa la busqueda de Google
    (si el plan no la incluye, la API responde con error y se devuelve ''). Une todas las partes de la respuesta."""
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}}
    if buscar:
        body["tools"] = [{"google_search": {}}]
    for modelo in MODELOS_GEMINI:
        try:
            r = requests.post(GEMINI_URL.format(modelo=modelo, clave=GEMINI_API_KEY), json=body, timeout=timeout)
            if r.status_code != 200:
                print(f"Aviso Gemini ({modelo}{' + busqueda' if buscar else ''}): HTTP {r.status_code}", flush=True)
                continue
            candidatos = r.json().get("candidates") or []
            if not candidatos:
                continue
            partes = candidatos[0].get("content", {}).get("parts", [])
            texto = "".join(p.get("text", "") for p in partes).strip()
            if texto:
                return re.sub(r"```json|```", "", texto).strip()
        except Exception as e:
            print(f"Aviso Gemini ({modelo}): {_limpio(e)}", flush=True)
    return ""


def _json_de(texto: str, abre: str = "{"):
    """Primer bloque JSON ({...} o [...]) de un texto, o None."""
    cierra = "}" if abre == "{" else "]"
    m = re.search(re.escape(abre) + r".*" + re.escape(cierra), texto or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def verificar_datos(contenido: dict) -> dict:
    """Segunda pasada: pide a Gemini revisar cada dato y sustituir los dudosos.
    v1.12: primero con la busqueda de Google (comprueba cifras en la web); si no esta disponible, como antes
    (el mismo tipo de modelo revisandose a si mismo: reduce errores pero no es una garantia).
    Si algo falla, devuelve el contenido original sin tocar."""
    entradas = contenido.get("entradas")
    if not entradas:
        return contenido
    for buscar in ([True, False] if VERIFICAR_CON_BUSQUEDA else [False]):
        prompt = PROMPT_VERIFICAR.format(
            busqueda=("Use Google Search to check every number, name, place and date before deciding.\n" if buscar else ""),
            entradas=json.dumps(entradas, ensure_ascii=False))
        texto = _gemini_texto(prompt, 0.2, 4096, buscar=buscar)
        if not texto:
            continue
        res = _json_de(texto, "{")
        if not isinstance(res, dict):
            print("Aviso verificacion: respuesta sin JSON valido", flush=True)
            continue
        nuevas = [e for e in res.get("entradas", []) if isinstance(e, dict) and e.get("texto")]
        if len(nuevas) != len(entradas):
            continue  # respuesta incompleta: no arriesgar
        print(f"Verificacion de datos{' (con busqueda de Google)' if buscar else ''}: "
              f"{res.get('cambiadas', '?')} entradas cambiadas", flush=True)
        contenido["entradas"] = nuevas
        return normalizar_contenido(contenido)
    return contenido


# ===== FUTBOL (datos): 1 video cada ~2 dias dentro del mismo canal =====
FUT_NOTA = 'Football facts and records. Figures can change after this video was made. Not affiliated with FIFA, UEFA, any league or any club.'

FUT_CATEGORIAS = {
    "football_records": {
        "peso": 5,
        "tags_extra": ["footballrecords", "soccerrecords", "footballfacts", "soccerfacts",
                        "recordbreaker", "footballhistory", "alltimerecords", "goals"],
        "nota": FUT_NOTA,
        "temas": [
            "football records that sound fake but are true",
            "the most unbreakable records in football history",
            "the fastest goals, longest unbeaten runs and craziest scorelines ever",
            "football records that will probably never be broken",
            "the most expensive transfers in football history, adjusted for how crazy they were",
            "goalkeeper records that defy logic",
            "the youngest and oldest players ever to play at the highest level",
            "records by clubs that sound like typos",
        ],
        "consultas_broll": [
            "soccer stadium crowd night", "soccer ball grass close up", "football fans cheering",
            "goalkeeper diving save", "soccer training drill", "trophy close up gold",
            "referee whistle soccer", "soccer goal net close up", "stadium aerial night lights",
            "soccer penalty kick slow motion", "football pitch aerial drone", "fans celebrating confetti",
        ],
        "color_sub": "#2ECC71",
        "emoji_titulo": "⚽",
    },
    "football_stats_shock": {
        "peso": 4,
        "tags_extra": ["footballstats", "soccerstats", "footballfacts", "numbers",
                        "didyouknow", "soccertrivia", "footballtrivia", "statsthatshock"],
        "nota": FUT_NOTA,
        "temas": [
            "football stats that sound fake but are true",
            "numbers in football history that make no sense",
            "the most absurd statistics in World Cup history",
            "football stats that prove how crazy this sport is",
            "comparisons that put football numbers in perspective",
            "stats about the ball, the pitch and the rules you never noticed",
            "the biggest attendances and TV audiences ever recorded",
        ],
        "consultas_broll": [
            "soccer stadium crowd night", "football fans cheering", "soccer ball close up spinning",
            "stadium aerial night lights", "scoreboard stadium", "soccer match crowd flags",
            "soccer goal net close up", "football pitch aerial drone", "soccer players silhouette sunset",
            "soccer training drill", "trophy close up gold", "fans singing stadium",
        ],
        "color_sub": "#00BFFF",
        "emoji_titulo": "📊",
    },
    "stadiums_and_fans": {
        "peso": 3,
        "tags_extra": ["stadiums", "footballstadium", "footballfans", "footballfacts",
                        "soccerfacts", "ultras", "footballculture", "biggeststadiums"],
        "nota": FUT_NOTA,
        "temas": [
            "the biggest and craziest football stadiums on Earth",
            "stadium facts that sound fake but are true",
            "football traditions and fan rituals around the world",
            "the loudest and most intimidating atmospheres in football",
            "stadiums in the strangest places on the planet",
            "the oldest football clubs and grounds still in use",
        ],
        "consultas_broll": [
            "stadium aerial night lights", "football fans cheering", "soccer stadium crowd night",
            "fans singing stadium", "fans celebrating confetti", "stadium empty seats close up",
            "football pitch aerial drone", "soccer match crowd flags", "stadium entrance crowd walking",
            "drone view stadium sunset", "fans waving flags", "trophy close up gold",
        ],
        "color_sub": "#FFB300",
        "emoji_titulo": "🏟️",
    },
    "football_history": {
        "peso": 3,
        "tags_extra": ["footballhistory", "soccerhistory", "footballfacts", "worldcup",
                        "didyouknow", "historyfacts", "footballorigins", "soccertrivia"],
        "nota": FUT_NOTA,
        "temas": [
            "football history facts that sound made up",
            "how football rules were invented in the strangest ways",
            "the first times ever in football history",
            "World Cup stories that sound like fiction",
            "football moments in history that changed the sport forever",
            "football origins: how the ball, the goal and the cards came to be",
        ],
        "consultas_broll": [
            "old black and white football", "soccer ball vintage", "soccer stadium crowd night",
            "trophy close up gold", "football fans cheering", "soccer ball grass close up",
            "old stadium", "referee whistle soccer", "soccer goal net close up",
            "world map globe spinning", "newspaper old headlines", "football pitch aerial drone",
        ],
        "color_sub": "#E67E22",
        "emoji_titulo": "📜",
    },
    "weird_football": {
        "peso": 4,
        "tags_extra": ["weirdfootball", "funnyfootball", "footballfacts", "funfacts",
                        "soccerfunny", "crazyfootball", "footballtrivia", "randomfacts"],
        "nota": FUT_NOTA,
        "temas": [
            "the weirdest rules and matches in football history",
            "football facts so ridiculous they sound like jokes",
            "the strangest ways a football match has ever been decided",
            "animals, weather and chaos that stopped football matches",
            "funniest true stories from football history",
            "the most absurd records nobody asked for in football",
            "unbelievable own goals, red cards and comebacks that really happened",
        ],
        "consultas_broll": [
            "funny soccer", "soccer ball close up", "football fans cheering",
            "referee whistle soccer", "goalkeeper diving save", "soccer players laughing",
            "soccer stadium crowd night", "confetti celebration slow motion", "soccer goal net close up",
            "soccer ball bouncing field", "dog funny", "football pitch rain",
        ],
        "color_sub": "#FF5CA8",
        "emoji_titulo": "😂",
    },
    "world_cup_facts": {
        "peso": 4,
        "tags_extra": ["worldcup", "fifaworldcup", "footballfacts", "worldcuprecords",
                        "worldcupfacts", "soccerfacts", "footballhistory", "alltimerecords"],
        "nota": FUT_NOTA,
        "temas": [
            "World Cup records that sound fake but are true",
            "the craziest World Cup matches of all time",
            "World Cup facts nobody tells you",
            "the youngest, oldest and most prolific World Cup players ever",
            "World Cup upsets that shocked the world",
            "World Cup trophy and tournament facts that sound made up",
        ],
        "consultas_broll": [
            "trophy close up gold", "soccer stadium crowd night", "fans celebrating confetti",
            "football fans cheering", "world map globe spinning", "stadium aerial night lights",
            "soccer ball grass close up", "fans waving flags", "soccer penalty kick slow motion",
            "fireworks night sky", "football pitch aerial drone", "soccer match crowd flags",
        ],
        "color_sub": "#F1C40F",
        "emoji_titulo": "🏆",
    },
    "legends_by_numbers": {
        "peso": 2,
        "tags_extra": ["footballlegends", "goat", "footballfacts", "soccerlegends",
                        "careerstats", "footballtrivia", "soccerfacts", "footballrecords"],
        "nota": FUT_NOTA,
        "temas": [
            "football legends and the career numbers that still sound unreal",
            "legendary goalkeepers and the stats behind their reputation",
            "the players who scored the most goals in one season or one match",
            "football legends who broke records in unexpected ways",
        ],
        "consultas_broll": [
            "soccer ball grass close up", "soccer stadium crowd night", "trophy close up gold",
            "football fans cheering", "soccer players silhouette sunset", "soccer goal net close up",
            "soccer training drill", "stadium aerial night lights", "soccer penalty kick slow motion",
            "fans celebrating confetti", "goalkeeper diving save", "football pitch aerial drone",
        ],
        "color_sub": "#9B59B6",
        "emoji_titulo": "🐐",
    },
}


for _k, _v in FUT_CATEGORIAS.items():
    _v["peso"] = 0
    _v["futbol"] = True
    CATEGORIAS["fut_" + _k] = _v

ANGULOS_FUT = [
    "MYTH FLIP: each entry starts with a belief most fans hold, then flips it with the real fact.",
    "SCALE SHOCK: compare each number to something from everyday life so the viewer feels the size.",
    "IMAGINE YOU WERE THERE: frame each entry as being in the stadium or on the pitch at that moment.",
    "RANKED BY LEGEND: the narrator rates each entry out of 10 on the Legend Meter, with a quick reason.",
    "FOOTBALL IS UNFAIR: each entry shows football being unfairly extreme, with a wry joke.",
    "PLOT TWIST: each entry begins like a normal stat, then takes a surprising turn in the last sentence.",
]



HOOK_ESTILOS_FUT = [
    "SPECIFIC NUMBER: open with one concrete, startling number or measurement from the video.",
    "ABOUT YOU: open with a question about the viewer as a fan that the video answers.",
    "MID-ACTION: open as if the moment is already happening (\"Minute 89. Nobody in the stadium moves...\").",
    "CONTRADICTION: state something that contradicts what every fan believes, in 6-8 words.",
    "CONFESSION: open with a first-person reaction (\"I still can't get over this one stat.\").",
    "TINY MYSTERY: open with an unanswered question that only entry #1 answers.",
    "DIRECT CLAIM: name the subject plainly and make a bold claim about it.",
    "CHALLENGE: dare the viewer (\"Name the team that did this. You can't.\").",
    "DID YOU KNOW: open with the exact words 'Did you know' followed by ONE specific, surprising football fact about THIS video's subject (max 9 words in total), then go straight into the countdown. Never a vague question: the fact must be concrete (a record, a number, a stadium).",
]

PROMPT_FUTBOL = """You are a viral YouTube Shorts narrator for a football (soccer) facts channel.
You create fast-paced {formato_nombre} countdowns about football records, jaw-dropping statistics, history and incredible comparisons.
Your proven winning formula is the "sounds fake but is true" angle —
this style works best for football fans who love numbers and arguments. Vary the exact wording from video to video.
Your style is like a fast-paced trivia narrator — calm but enthusiastic, with genuine amazement.

Create a {formato_nombre} countdown about: {tema}

NARRATOR IDENTITY (this is what makes viewers follow the channel, not just the facts):
- You are "the Football Facts narrator": a passionate, funny fan who loves numbers, a bit sarcastic, always amazed.
- Give your OWN opinion or reaction in every entry (not just the fact) — a joke, a
  comparison, a "honestly, I can't get over this". This original voice is the product.
- RECURRING SEGMENT: for entry #1, always end it with the Legend Meter, e.g.
  "Legend Meter: 9 out of 10." (vary the number 7-10). Viewers will wait for it.
- ANGLE FOR THIS VIDEO (follow it, it changes the structure): {angulo}
{inspiracion}

HOOK RULES (most critical — determines 70-90% of views):
- Under 8 words, about 2 seconds when spoken
- HOOK STYLE FOR THIS VIDEO (follow it): {estilo_hook}
- The hook must contain something SPECIFIC to THIS video's subject (a record, a number, a stadium, a tournament),
  never a generic line that could open any video.
- NEVER use these overused openers: "This sounds fake", "100% real", "Number 1 will break your brain",
  "Bet you didn't know", "This should not be possible", "Scientists cannot explain".
- Must stop someone mid-scroll instantly

COUNTDOWN RULES:
- Start with hook IMMEDIATELY — no intro, no filler
- Number from {formato_inicio} down to 1
- Each entry: 1-2 punchy sentences with ONE specific, verifiable, mind-blowing detail.
  Write like you're telling a friend something wild, not reading a textbook —
  use casual, punchy phrasing, vary sentence length and rhythm entry to entry
  so it doesn't feel like a monotone list. A few entries can open with a quick
  rhetorical question ("Think that's wild? ...") or a one-word reaction
  ("Insane, right? ...") to break the pattern — but don't overuse this, vary it.
- Build amazement progressively — each entry more incredible than the last
- Near the middle, add ONE short line of tension like "but wait, it gets crazier..."
- Entry #1 is a CLIFFHANGER: reveal about 80% of it, build suspense before the final detail.
- Total spoken length: keep the whole video under ~30 seconds; shorter beats longer.
- #1: the most jaw-dropping, unbelievable entry — must deliver on the hype
- Keep it PG — no violence, no gore, family-friendly amazement
- END the script with ONE short closing line (max 14 words) that does 3 things:
  (1) asks viewers to COMMENT, varying the ask each time: a number ("Comment the number that shocked you most."), a this-or-that between two entries, or "which one would you try?",
  (2) gives a reason to subscribe by teasing tomorrow's topic ("Subscribe — tomorrow: the record nobody can break."),
  (3) its LAST 2-4 words must flow naturally back into the hook, so when the
  video replays it feels like one endless loop (e.g. the line ends on an open
  phrase like "...and honestly, this sounds" / "...because this should not be").
  Do not write "like and subscribe" — always give a concrete reason instead.
- FOOTBALL SAFETY: use all-time records and historical facts (they do not go stale). No transfer rumors, injuries,
  deaths, scandals, betting or gambling, politics, or private life of any person. Never insult players, clubs or fans:
  rivalry jokes only about stats. Records change, so say "at last count" or "the record stood at". Never describe
  specific match footage as if it is on screen.
- Never claim "caught on camera" or "recorded live" — frame everything as
  facts, records, and things that exist or are true, not footage of an event.
- ACCURACY (critical): include ONLY facts you are highly confident are true.
  Never invent a number, name, place or date. If you are not sure about a
  detail, choose a different fact instead of guessing.
- RECORDS (sports and Guinness World Records): state the record plainly with its
  number (distance, time, weight, count) and say "according to Guinness World
  Records" or "the official record" only when you are confident. Records get
  broken, so use wording like "the record stood at" or "at last count" instead
  of "the current record is". Do not name private individuals; famous record
  holders and athletes are fine.
- SPORTS: use stats, records and rules, never describe specific match footage.
- Each entry must contain a concrete number, name or comparison — no vague claims
  like "some people" or "scientists say" without saying what.

PERSONALITY (this is what makes people like and follow):
- Talk TO the viewer: use "you" and "your" often ("You won't believe...", "Guess what happens next").
- Show real emotion: surprise, disbelief, a little humor. Never sound like an encyclopedia.
- Add a tiny cliffhanger before the biggest entries ("Number 2 sounds like a joke...").
- A short reaction like "Wait, what?!" or "No way." can follow a big fact, written
  as part of the same narration. Use 2-4 in a Top 5 or Top 10, 1-2 in a Top 3.

HUMOR & ENGAGEMENT (make it genuinely fun, not an encyclopedia):
- At least one joke or playful roast every 2 entries (an absurd comparison, a mock-outraged reaction,
  talking about the stat or record like a rival: "Show-off.", "Football really said: hold my beer.").
- Use sharp, short reactions between facts ("Nope.", "Absolutely not.", "Why is this real?").
- Whenever the topic allows, include at least ONE world record or a "first ever / biggest ever /
  fastest ever" item. State the record with its exact figure and what it beat.
- Build a tiny rivalry or debate the viewer wants to settle in the comments ("Fight me if you
  think #2 is crazier.").

TITLE RULES:
- Under 40 characters (mobile truncates longer)
- Vary the structure from video to video: it can start with a number, a question or a bold statement; use "{formato_nombre}" only some of the time
- Vary the wording naturally — "Sound(s) Fake", "Defies Logic", "Will Shock You",
  "Nobody Believes" are all good options, but do not repeat the exact same
  phrase in every single title
- End the title with ONE emoji that fits THIS video's own subject (a shark -> 🦈, a stadium -> 🏟️, a record -> 🏆); use {emoji} only if nothing fits, and never use ⚽ unless the topic is football (no hashtags in the title)
{regla_titulo}
- Make it a PROMISE or CONTRADICTION that opens a question (e.g. "Top 3 Football Records That Shouldn't Exist")

STRUCTURE: write exactly {formato_inicio} entries (numbered {formato_inicio} down to 1), one object each.
For EACH entry give "escena": a stock-footage search phrase (2-4 words, ENGLISH) that literally
shows the main subject of THAT entry's fact (e.g. entry about octopus hearts -> "octopus underwater";
about a sprinter -> "sprinter track slow motion"). The viewer must SEE what the voice is saying.
Stock libraries have NO footage of real matches or named players: use GENERIC football visuals that fit the topic (soccer stadium crowd night, soccer ball grass close up, football fans cheering, goalkeeper diving save, soccer training drill, referee whistle soccer, trophy close up gold, stadium aerial night lights). Never put player, club or brand names in 'escena'.
Also give "imagen" for EACH entry: ONE vivid, concrete, photorealistic description (12-20 words, ENGLISH)
of a GENERIC football scene that fits THAT entry (stadium, ball, fans, pitch, trophy, lighting, camera angle)
for an AI image generator. ONE clear subject, centered, uncluttered background, warm and uplifting mood.
No text, no logos, no player, club or brand names, no real match footage.

Also provide a short "miniatura" line: 3-5 words in ALL CAPS summarizing the single
most shocking fact from the whole list (used as bold text on the video thumbnail,
separate from the hook and title).

STRICT: {formato_palabras} words ENGLISH ONLY in total across all "texto" fields plus "cierre" (reactions included). Every word earns its place.

Return ONLY valid JSON, no markdown, no backticks:
{{
"hook": "...(under 8 words, stops scroll instantly)...",
"entradas": [{{"n": {formato_inicio}, "texto": "...(1-2 punchy sentences, includes the number)...", "escena": "...(2-4 word stock footage phrase showing THIS fact)...", "imagen": "...(12-20 words: vivid photorealistic scene illustrating THIS fact, for an AI image generator)..."}}, "...continue one object per number down to n=1..."],
"cierre": "...(closing line, max 14 words: comment a number + tease tomorrow + flows back into the hook)...",
"titulo": "...(under 40 chars, ends with ONE emoji that fits the subject)...",
"miniatura": "...(3-5 words ALL CAPS, the single most shocking fact)...",
"tendencia_usada": "...(exact Spanish trend title you based this on, or empty string)...",
"tags": ["footballfacts", "{formato_tag}", "football", "...10-14 more tags, ALL relevant to this video: its subjects (clubs, tournaments, stadiums, records), plus 3-4 short search phrases people really type (e.g. \\"football record\\", \\"soccer facts\\"); no unrelated words..."]
}}"""



# v1.8: 24 h (antes 44). Los 3 Shorts de futbol de la muestra estaban entre los 8 mas vistos.
# Es una prueba: para volver al ritmo anterior, HORAS_ENTRE_FUTBOL=44 en el workflow.
HORAS_ENTRE_FUTBOL = int(os.environ.get("HORAS_ENTRE_FUTBOL", "24"))
FUTBOL_ACTIVO = os.environ.get("FUTBOL_ACTIVO", "0").strip() == "1"  # FUTBOL_ACTIVO=0 lo pausa


def toca_futbol() -> bool:
    """True si pasaron >= HORAS_ENTRE_FUTBOL desde el ultimo video de futbol."""
    ultimo = None
    for d in _leer_registro():
        if str(d.get("categoria", "")).startswith("fut_"):
            try:
                t = datetime.datetime.fromisoformat(str(d.get("fecha")))
            except Exception:
                continue
            if ultimo is None or t > ultimo:
                ultimo = t
    if ultimo is None:
        return True
    horas = (_utcnow() - ultimo).total_seconds() / 3600
    return horas >= HORAS_ENTRE_FUTBOL


def generar_contenido() -> tuple:
    # v1.4: ajusta los pesos de las categorias segun las vistas reales.
    try:
        ajustar_pesos_por_rendimiento()
    except Exception as e:
        print(f"Aviso pesos por rendimiento: {e}", flush=True)

    tema_manual_pre = os.environ.get("TEMA_MANUAL", "").strip()
    if not tema_manual_pre and FUTBOL_ACTIVO and toca_futbol():
        claves = [k for k in CATEGORIAS if CATEGORIAS[k].get("futbol")]
        categoria_key = random.choice(claves)
        print("Toca video de FUTBOL (datos)", flush=True)
    else:
        claves = [k for k in CATEGORIAS if not CATEGORIAS[k].get("futbol")]
        # v1.15: la misma categoria no sale 2 veces seguidas (YouTube penaliza el contenido repetitivo).
        previas = [str(d.get("categoria", "")) for d in _leer_registro()[-2:]]
        variadas = [k for k in claves if k not in previas]
        if len(variadas) >= 3:
            claves = variadas
        pesos = [CATEGORIAS[k]["peso"] for k in claves]
        categoria_key = random.choices(claves, weights=pesos, k=1)[0]
    categoria = CATEGORIAS[categoria_key]
    recientes_t = {str(d.get("tema", "")) for d in _leer_registro()[-8:]}
    opciones_t = [t for t in categoria["temas"] if t not in recientes_t] or categoria["temas"]
    tema = random.choice(opciones_t)
    emoji = categoria["emoji_titulo"]
    formato = elegir_formato()

    # Ejecucion manual con tema elegido a mano (workflow_dispatch -> TEMA_MANUAL).
    # TEMA_DATOS (opcional): datos ya verificados que el guion DEBE usar.
    tema_manual = os.environ.get("TEMA_MANUAL", "").strip()
    datos_manual = os.environ.get("TEMA_DATOS", "").strip()
    if tema_manual:
        tema = tema_manual
        formato = next(f for f in FORMATOS if f["nombre"] == "Top 3")
        META["tema_manual"] = True
        print(f"TEMA MANUAL: {tema}", flush=True)
    print(f"Formato: {formato['nombre']}")
    META.update({"formato": formato["nombre"], "categoria": categoria_key, "tema": tema})

    es_fut = bool(categoria.get("futbol"))
    prompt = (PROMPT_FUTBOL if es_fut else PROMPT_SISTEMA).format(
        tema=tema, emoji=emoji,
        angulo=random.choice(ANGULOS_FUT) if es_fut else elegir_angulo(),
        estilo_hook=elegir_estilo_hook(HOOK_ESTILOS_FUT) if es_fut else elegir_estilo_hook(),
        inspiracion=(
            ("VERIFIED FACTS PROVIDED BY THE EDITOR (use ONLY these facts, do not invent any other"
             " number or claim; rephrase them in your own words):\n" + datos_manual + "\n")
            if (tema_manual and datos_manual) else ("" if tema_manual else ((_bloque_recientes() if es_fut else obtener_tendencias() + _bloque_recientes())
                                                  + ("" if es_fut else _bloque_mejores_hooks())))
        ),
        formato_nombre=formato.get("titulo_nombre", formato["nombre"]),
        formato_inicio=formato["inicio"],
        formato_palabras=formato["palabras"],
        formato_tag=formato.get("titulo_nombre", formato["nombre"]).lower().replace(" ", ""),
        regla_titulo=_regla_titulo(),
        patron_titulo=_patron_titulo(formato),
        regla_duracion=formato.get("regla_duracion", REGLA_DURACION_CORTA),
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        # Subido de 1500 a 2500: el prompt actual es mas largo (formato variable,
        # miniatura, etc.) y con 1500 el JSON de salida se podia cortar a la mitad
        # y quedar invalido, causando fallos silenciosos sin razon visible.
        "generationConfig": {"temperature": 0.95, "maxOutputTokens": 4096}
    }
    for ronda in range(2):
      if ronda > 0:
        print("Todos los modelos fallaron, esperando 60s y reintentando ronda 2...", flush=True)
        time.sleep(60)
      for modelo in MODELOS_GEMINI:
        for intento in range(3):
            try:
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{modelo}:generateContent?key={GEMINI_API_KEY}"
                )
                r = requests.post(url, json=body, timeout=60)
                print(f"[{modelo} intento {intento+1}] HTTP {r.status_code}", flush=True)
                if r.status_code in (503, 429):
                    # Espera progresiva (15s, 30s, 45s) en vez de siempre 15s:
                    # si el modelo esta sobrecargado, dar mas margen antes de
                    # reintentar aumenta la chance de que ya se haya liberado.
                    espera = 15 * (intento + 1)
                    print(f"[{modelo} intento {intento+1}] Rate limit / sobrecarga, esperando {espera}s...", flush=True)
                    time.sleep(espera)
                    continue
                if r.status_code != 200:
                    print(f"[{modelo} intento {intento+1}] Respuesta de error: {r.text[:500]}", flush=True)
                r.raise_for_status()
                data = r.json()
                if "candidates" not in data or not data["candidates"]:
                    motivo = data.get("promptFeedback", data)
                    print(f"[{modelo} intento {intento+1}] Sin candidates. Detalle: {str(motivo)[:500]}", flush=True)
                    time.sleep(5)
                    continue
                print(f"[{modelo} intento {intento+1}] finishReason: {data['candidates'][0].get('finishReason')}", flush=True)
                texto = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                texto = re.sub(r"```json|```", "", texto).strip()
                try:
                    contenido = json.loads(texto)
                except json.JSONDecodeError as je:
                    print(f"[{modelo} intento {intento+1}] JSON invalido ({je}). Texto crudo (primeros 500 chars): {texto[:500]}", flush=True)
                    time.sleep(5)
                    continue
                print(f"Categoria: {categoria_key} | Tema: {tema}", flush=True)
                print(f"Hook: {contenido.get('hook', '')}", flush=True)
                contenido = normalizar_contenido(contenido)
                tope = int(formato["palabras"].split("-")[1]) + 12
                n_pal = len(str(contenido.get("guion", "")).split())
                if n_pal > tope and intento == 0:
                    print(f"Guion demasiado largo ({n_pal} > {tope} palabras): reintento mas corto", flush=True)
                    time.sleep(3)
                    continue
                # v1.8: titulo roto o repetido -> se pide otro (el ultimo intento se acepta
                # para no quedarse sin publicar). En ejecuciones manuales no se aplica.
                if not tema_manual:
                    titulo_prop = limpiar_titulo(contenido.get("titulo", ""))
                    problema = titulo_roto(titulo_prop) or titulo_repetido(titulo_prop) or titulo_exceso_defy(titulo_prop)
                    if problema and intento < 2:
                        print(f"Titulo rechazado ({problema}): '{titulo_prop}'. Pido otro.", flush=True)
                        body["contents"][0]["parts"][0]["text"] = (
                            prompt + "\nIMPORTANT: your previous title ('" + titulo_prop + "') was rejected: "
                            + problema + ". Choose a clearly different subject and write a complete,"
                            " specific title (never end on a connector word or cut a word in half).\n")
                        time.sleep(3)
                        continue
                    if problema:
                        print(f"Aviso: se acepta el titulo pese a '{problema}' (ultimo intento).", flush=True)
                contenido = verificar_datos(contenido)
                usada = str(contenido.get("tendencia_usada", "")).strip()
                # Solo vale si es uno de los temas reales que se le dieron (antes el modelo
                # inventaba un "titulo en tendencia" aunque no hubiera ninguno).
                META["fuente_es"] = usada if usada in META.get("tendencias_es", []) else ""
                return contenido, categoria
            except Exception as e:
                print(f"[{modelo} intento {intento+1}] Excepcion: {_limpio(e)}", flush=True)
                time.sleep(5)
    raise RuntimeError("Todos los modelos fallaron")


def generar_imagen_ia(prompt: str, indice: int, carpeta: str = "imagenes_mindblown") -> str:
    os.makedirs(carpeta, exist_ok=True)
    destino = f"{carpeta}/imagen_{indice}.png"
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    payload = {
        "inputs": (
            f"cinematic, dramatic, high quality, 4k, "
            f"photorealistic, stunning visual: {prompt}"
        ),
        "parameters": {
            "width": 768, "height": 1344,
            "negative_prompt": NEGATIVE_PROMPT
        }
    }
    try:
        r = None
        for base in ("https://router.huggingface.co/hf-inference/models",
                     "https://api-inference.huggingface.co/models"):
            r = requests.post(f"{base}/{HF_MODEL}", headers=headers,
                              json=payload, timeout=90)
            if r.status_code == 200:
                break
            print(f"Aviso HF {base}: HTTP {r.status_code}")
        r.raise_for_status()
        imagen = Image.open(io.BytesIO(r.content))
        imagen = imagen.resize(RESOLUCION, Image.LANCZOS)
        imagen.save(destino)
        return destino
    except Exception as e:
        print(f"Aviso imagen {indice}: {e}")
        return None


def generar_imagenes(escenas: list, categoria: dict, descripciones=None) -> list:
    """Hasta 5 imagenes IA. Si la primera falla (token sin permisos, modelo no
    disponible...) se corta: reintentar las demas solo gasta minutos de Actions.
    v1.9: si hay `descripciones` (campo "imagen" de Gemini, una por dato) se usan como prompt;
    asi la imagen ilustra el dato que se esta narrando y no solo una frase de busqueda."""
    rutas = []
    for i, escena in enumerate(escenas[:5]):
        desc = ""
        if descripciones and i < len(descripciones):
            desc = str(descripciones[i]).strip()
        if desc:
            prompt_img = (f"{desc}, photorealistic documentary photography, soft natural light, warm balanced "
                          "colors, clean uncluttered background, one clear centered subject, sharp focus, "
                          "friendly awe-inspiring mood, vertical 9:16 composition, no text, no watermark")
        else:
            prompt_img = f"{escena}, cinematic dramatic, highly detailed, trending quality"
        ruta = generar_imagen_ia(prompt_img, i)
        if ruta:
            rutas.append(ruta)
        elif not rutas:
            print("Hugging Face no responde: se omiten las imagenes IA de este video.", flush=True)
            break
    return rutas


def generar_miniatura(imagen_base: str, texto: str, color_sub: str,
                       destino: str = "miniatura_mindblown.jpg") -> str:
    try:
        img = Image.open(imagen_base).convert("RGB")
        # v1.12: antes se pegaba la imagen vertical de 720x1280 en un lienzo de 1280x720 y solo se veia su franja
        # superior. Ahora se recorta a 16:9 de borde a borde, centrada en el sujeto (algo por encima del medio).
        lienzo = ImageOps.fit(img, (1280, 720), method=Image.LANCZOS, centering=(0.5, 0.42))

        overlay = Image.new("RGBA", lienzo.size, (0, 0, 0, 110))
        lienzo = Image.alpha_composite(lienzo.convert("RGBA"), overlay).convert("RGB")

        draw = ImageDraw.Draw(lienzo)
        try:
            fuente = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80
            )
        except Exception:
            fuente = ImageFont.load_default()

        texto = texto.upper()
        palabras = texto.split()
        lineas, linea_actual = [], ""
        for palabra in palabras:
            prueba = f"{linea_actual} {palabra}".strip()
            bbox = draw.textbbox((0, 0), prueba, font=fuente)
            if bbox[2] - bbox[0] > 1100 and linea_actual:
                lineas.append(linea_actual)
                linea_actual = palabra
            else:
                linea_actual = prueba
        if linea_actual:
            lineas.append(linea_actual)

        alto_total = len(lineas) * 95
        y = (720 - alto_total) // 2
        for linea in lineas:
            bbox = draw.textbbox((0, 0), linea, font=fuente)
            ancho = bbox[2] - bbox[0]
            x = (1280 - ancho) // 2
            for dx, dy in [(-3,-3),(-3,3),(3,-3),(3,3),(0,0)]:
                color = color_sub if (dx, dy) == (0, 0) else "black"
                draw.text((x+dx, y+dy), linea, font=fuente, fill=color)
            y += 95

        lienzo.save(destino, quality=92)
        return destino
    except Exception as e:
        print(f"Aviso miniatura: {e}")
        return None


def descargar_musica() -> str:
    """v1.12: primero las pistas de la carpeta musica/ del repo (mp3/m4a/wav, p. ej. de la YouTube Audio Library:
    siempre disponibles y con licencia clara); si no hay, los enlaces de MUSICA, validando que lo descargado sea
    de verdad audio (Pixabay suele devolver una pagina HTML a las descargas automaticas)."""
    try:
        locales = [os.path.join("musica", f) for f in sorted(os.listdir("musica"))
                   if f.lower().endswith((".mp3", ".m4a", ".wav"))]
    except Exception:
        locales = []
    if locales:
        elegida = random.choice(locales)
        print(f"Musica local: {elegida}", flush=True)
        return elegida
    urls = list(MUSICA)
    random.shuffle(urls)
    destino = "musica_mindblown.mp3"
    for url in urls[:3]:
        try:
            r = requests.get(url, timeout=30, stream=True, headers=_UA)
            r.raise_for_status()
            tipo = r.headers.get("Content-Type", "").lower()
            if "html" in tipo or "json" in tipo:
                print(f"Aviso musica: {url} no es audio ({tipo})", flush=True)
                continue
            with open(destino, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            if os.path.getsize(destino) < 50_000:
                print(f"Aviso musica: {url} demasiado pequeno", flush=True)
                continue
            return destino
        except Exception as e:
            print(f"Aviso musica: {type(e).__name__}", flush=True)
    print("Aviso: sin musica de fondo en este video (anade mp3 a la carpeta musica/ del repo).", flush=True)
    return None


_PALABRAS_TTS = []  # v1.12: [(texto, inicio_s, fin_s)] de la ultima voz generada (eventos WordBoundary de edge-tts)


async def _tts(texto: str, salida: str, voz: str, rate: str, pitch: str):
    """Genera el audio y recoge el tiempo de cada palabra (asi no hace falta Whisper)."""
    try:
        comunicador = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:  # versiones antiguas de edge-tts: ya emiten WordBoundary por defecto
        comunicador = edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch)
    palabras = []
    with open(salida, "wb") as f:
        async for trozo in comunicador.stream():
            if trozo["type"] == "audio":
                f.write(trozo["data"])
            elif trozo["type"] == "WordBoundary":
                ini = trozo["offset"] / 1e7           # unidades de 100 ns -> segundos
                palabras.append((str(trozo["text"]), ini, ini + trozo["duration"] / 1e7))
    _PALABRAS_TTS[:] = palabras


def generar_audio(texto: str, salida: str = "audio_mindblown.mp3", genero: str = "hombre"):
    pool = VOCES_MUJER if genero == "mujer" else VOCES_HOMBRE
    voz = os.environ.get("VOZ_FIJA", "").strip() or random.choice(pool)  # v1.9: VOZ_FIJA = misma voz siempre
    # Un poco mas rapido y con tono ligeramente mas alto = suena mas energico
    # y entretenido que la velocidad/tono neutro por defecto. Se varia un poco
    # en cada video para que no suene siempre identico.
    rate = f"+{random.randint(8, 18)}%"
    pitch = f"+{random.randint(0, 4)}Hz"
    print(f"Voz: {voz} | rate: {rate} | pitch: {pitch}")

    # edge-tts depende de un servicio interno de Microsoft (no documentado
    # oficialmente) que a veces rechaza la conexion con errores tipo
    # "403 Invalid response status" de forma pasajera. Reintentamos con
    # espera creciente, y si sigue fallando, probamos con otra voz distinta
    # por si el fallo esta ligado a esa voz en concreto.
    ultimo_error = None
    for intento in range(4):
        try:
            if intento > 0:
                voz = random.choice(pool)  # reintento con otra voz del MISMO genero
                print(f"[audio intento {intento+1}] Reintentando con voz: {voz}", flush=True)
            _PALABRAS_TTS.clear()
            asyncio.run(_tts(texto, salida, voz, rate, pitch))
            META["voz_id"] = voz  # v1.10: para comparar rendimiento por voz
            return salida
        except Exception as e:
            ultimo_error = e
            espera = 10 * (intento + 1)
            print(f"[audio intento {intento+1}] Fallo edge-tts: {type(e).__name__}: {e}", flush=True)
            print(f"[audio intento {intento+1}] Esperando {espera}s antes de reintentar...", flush=True)
            time.sleep(espera)

    raise RuntimeError(f"edge-tts fallo tras 4 intentos. Ultimo error: {ultimo_error}")


def segmentos_desde_tts(palabras: list) -> list:
    """Convierte las palabras con tiempo de edge-tts al mismo formato que daba Whisper
    (lista de segmentos con 'words'), para que grupos_de_subtitulos() no cambie."""
    ws = [{"word": p[0], "start": float(p[1]), "end": float(p[2])} for p in palabras if str(p[0]).strip()]
    if not ws:
        return []
    return [{"text": " ".join(w["word"] for w in ws), "start": ws[0]["start"], "end": ws[-1]["end"], "words": ws}]


def transcribir(audio_path: str):
    """Respaldo: Whisper (import perezoso; ya no es dependencia obligatoria). Solo se usa si edge-tts no
    entrego tiempos de palabra o si USAR_WHISPER=1. Requiere `pip install openai-whisper`."""
    import whisper
    modelo = whisper.load_model("base")
    resultado = modelo.transcribe(audio_path, language="en", word_timestamps=True)["segments"]
    del modelo
    import gc
    gc.collect()
    return resultado


def obtener_segmentos(audio_path: str) -> list:
    """Subtitulos sincronizados: tiempos de edge-tts (rapido, sin descargar modelos) o Whisper de respaldo."""
    if not USAR_WHISPER and len(_PALABRAS_TTS) >= 3:
        segs = segmentos_desde_tts(_PALABRAS_TTS)
        print(f"Subtitulos con los tiempos de edge-tts ({len(_PALABRAS_TTS)} palabras)", flush=True)
        return segs
    print("Subtitulos con Whisper (respaldo)", flush=True)
    return transcribir(audio_path)


def grupos_de_subtitulos(segmentos, tam: int = 3) -> list:
    """Devuelve [(texto, inicio, fin)] en grupos de `tam` palabras. Usa los tiempos
    por palabra de Whisper; si un segmento no los trae, reparte el tiempo de forma
    uniforme (comportamiento anterior)."""
    out = []
    for seg in segmentos:
        ws = [w for w in seg.get("words", []) if str(w.get("word", "")).strip()]
        if ws:
            for i in range(0, len(ws), tam):
                g = ws[i:i + tam]
                out.append([" ".join(w["word"].strip() for w in g),
                            float(g[0]["start"]), float(g[-1]["end"])])
        else:
            palabras = seg["text"].strip().split()
            if not palabras:
                continue
            dp = (seg["end"] - seg["start"]) / len(palabras)
            for i in range(0, len(palabras), tam):
                g = palabras[i:i + tam]
                out.append([" ".join(g), seg["start"] + i * dp,
                            seg["start"] + (i + len(g)) * dp])
    # Duracion minima legible y sin solapes con el grupo siguiente.
    for k, g in enumerate(out):
        g[2] = max(g[2], g[1] + 0.25)
        if k + 1 < len(out) and g[2] > out[k + 1][1] and out[k + 1][1] > g[1] + 0.1:
            g[2] = out[k + 1][1]
    return [tuple(g) for g in out]


_CLIP_IDS = {}        # v1.12: ruta del clip descargado -> id de Pexels
_RUTAS_USADAS = set()  # v1.12: rutas de los clips que de verdad entraron en el montaje
_IDS_PREVIOS = set()   # v1.12: historial leido al empezar (para no perderlo al reescribirlo)


_STOP_CONSULTA = {"slow", "motion", "close", "closeup", "view", "aerial", "footage", "video", "stock", "cinematic",
                  "dramatic", "nature", "wildlife", "underwater", "macro", "from", "with", "the", "and"}


def _coincide_con_consulta(url: str, consulta: str) -> bool:
    """v1.14: el enlace de Pexels lleva la descripcion del clip (".../video/a-bee-on-a-flower-123/"). Se exige que
    nombre al menos una palabra clave de la busqueda; si la busqueda solo tiene palabras genericas se acepta."""
    def raiz(w):
        w = re.sub(r"[^a-z]", "", w.lower())
        return w[:-1] if len(w) > 4 and w.endswith("s") else w
    clave = {raiz(w) for w in re.split(r"\s+", consulta or "") if len(w) >= 4 and w.lower() not in _STOP_CONSULTA}
    if not clave or not url:
        return True
    slug = {raiz(w) for w in re.split(r"[-/]", url.lower())}
    return bool(clave & slug)


def _buscar_clips(consulta, headers, carpeta, indice, ids_evitar, ids_usados_out, por_consulta=15, max_descargas=None):
    rutas = []
    idx = indice
    try:
        r = requests.get(
            "https://api.pexels.com/videos/search",
            params={"query": consulta, "per_page": por_consulta},
            headers=headers, timeout=30
        )
        r.raise_for_status()
        tope = MAX_DESCARGAS_POR_CONSULTA if max_descargas is None else max_descargas
        for v in r.json().get("videos", []):
            if len(rutas) >= tope:
                break  # v1.12: antes se bajaban hasta 15 clips por busqueda (200+ por video) y se usaban ~15
            video_id = str(v.get("id", ""))
            if video_id and video_id in ids_evitar:
                continue  # ya se uso en un video reciente, saltarlo
            if not _coincide_con_consulta(v.get("url", ""), consulta):
                continue  # v1.14: el clip no habla de lo que se busca
            archivos = sorted(v["video_files"], key=lambda f: f.get("width", 0))
            if not archivos:
                continue
            enlace = archivos[len(archivos)//2]["link"]
            destino = f"{carpeta}/clip_{idx}.mp4"
            try:
                with requests.get(enlace, stream=True, timeout=60) as resp:
                    with open(destino, "wb") as f:
                        for chunk in resp.iter_content(chunk_size=8192):
                            f.write(chunk)
                rutas.append(destino)
                if video_id:
                    ids_usados_out.add(video_id)
                    _CLIP_IDS[destino] = video_id
                idx += 1
            except Exception:
                pass
    except Exception as e:
        print(f"Aviso busqueda '{consulta}': {e}")
    return rutas, idx


def descargar_clips(escenas, categoria, carpeta="clips_mindblown"):
    os.makedirs(carpeta, exist_ok=True)
    headers = {"Authorization": PEXELS_API_KEY}
    indice = 0
    ids_evitar = leer_historial_clips()
    _IDS_PREVIOS.clear()
    _IDS_PREVIOS.update(ids_evitar)
    ids_usados = set()
    print(f"Clips en historial a evitar: {len(ids_evitar)}")

    clips_por_escena = []
    for escena in escenas:
        rutas, indice = _buscar_clips(escena, headers, carpeta, indice, ids_evitar, ids_usados)
        clips_por_escena.append(rutas)
    pool_generico = []
    consultas_gen = list(categoria["consultas_broll"])
    random.shuffle(consultas_gen)
    for consulta in consultas_gen[:max(1, CONSULTAS_GENERICAS)]:
        rutas, indice = _buscar_clips(consulta, headers, carpeta, indice, ids_evitar, ids_usados)
        pool_generico.extend(rutas)
    total = sum(len(c) for c in clips_por_escena) + len(pool_generico)
    if total < 24:
        # Si evitar repeticiones nos deja con pocos clips, permitimos repetir
        # como ultimo recurso (mejor un clip repetido que un video corto).
        for consulta in CONSULTAS_RESPALDO:
            extra, indice = _buscar_clips(consulta, headers, carpeta, indice, set(), ids_usados)
            pool_generico.extend(extra)
    print(f"Total clips: {sum(len(c) for c in clips_por_escena) + len(pool_generico)}")
    # v1.12: el historial se actualiza en main() DESPUES de montar el video, solo con los clips usados.
    return clips_por_escena, pool_generico


def _preparar_imagen(ruta, dur):
    """v1.9: imagen de IA mantenida durante `dur` segundos con un zoom lento (in o out).
    Si algo falla con el zoom, devuelve la imagen fija."""
    c = ImageClip(ruta).set_duration(dur)
    try:
        zoom_final = random.uniform(1.05, 1.10)
        hacia_adentro = random.random() < 0.7

        def _esc(t):
            progreso = t / dur if dur > 0 else 0
            if hacia_adentro:
                return 1.0 + (zoom_final - 1.0) * progreso
            return zoom_final - (zoom_final - 1.0) * progreso
        c = c.resize(_esc)
        c = c.crop(x_center=RESOLUCION[0] / 2, y_center=RESOLUCION[1] / 2,
                   width=RESOLUCION[0], height=RESOLUCION[1])
    except Exception as e:
        print(f"Aviso zoom imagen: {e}", flush=True)
        c = ImageClip(ruta).set_duration(dur)
    return c


def _cargar_mascota(ruta: str, ancho: int):
    """Imagen RGBA de la mascota. Si no tiene transparencia, solo se hace transparente el fondo CONECTADO a los
    bordes (relleno por inundacion desde las esquinas): no se borran los blancos de dentro (ojos, dientes)."""
    import numpy as np
    im = Image.open(ruta).convert("RGBA")
    if im.getextrema()[3][0] == 255:
        rgb = im.convert("RGB")
        marca = (255, 0, 255)
        for esquina in ((0, 0), (rgb.width - 1, 0), (0, rgb.height - 1), (rgb.width - 1, rgb.height - 1)):
            r, g, b = rgb.getpixel(esquina)
            if min(r, g, b) > 215:  # esquina clara: es fondo
                ImageDraw.floodfill(rgb, esquina, marca, thresh=40)
        a = np.array(im)
        fondo = (np.array(rgb) == np.array(marca)).all(axis=2)
        a[..., 3] = np.where(fondo, 0, 255)
        im = Image.fromarray(a)
    # Tope de altura: una mascota alta (cuerpo entero) no debe llegar hasta el gancho (40 % de la pantalla).
    esc = min(ancho / im.width, MASCOTA_ALTO_MAX / im.height)
    return im.resize((max(1, int(im.width * esc)), max(1, int(im.height * esc))), Image.LANCZOS)


def _clip_mascota(duracion_video, segmentos, ruta_c=None, ruta_a=None, t0=0.0):
    """v1.9: personaje fijo del canal. Opcional: si no existe MASCOTA_PATH devuelve None.
    Sale arriba a la izquierda y 'rebota' mientras se habla. v1.12: si existe MASCOTA_ABIERTA_PATH (misma imagen
    con la boca abierta) alterna las dos poses al ritmo de la voz; si no, solo rebota como antes."""
    ruta_c = ruta_c or MASCOTA_PATH
    ruta_a = ruta_a or MASCOTA_ABIERTA_PATH
    if not os.path.exists(ruta_c):
        return None
    try:
        import math
        import numpy as np
        from moviepy.video.VideoClip import VideoClip
        ancho = 250  # medido: con 300 px y y=22% se solapaba con el CTA final de 3-4 lineas
        cerrada = _cargar_mascota(ruta_c, ancho)
        intervalos = [(ini, fin) for _t, ini, fin in grupos_de_subtitulos(segmentos, 3)]
        x0, y0 = 40, int(RESOLUCION[1] * 0.24)  # entre los CTA (arriba) y el gancho (40%)

        dur = max(0.1, duracion_video - t0)

        def _hablando(t):
            t = t + t0  # t0: el clip empieza tarde (v1.13); los intervalos estan en tiempo absoluto
            return any(ini <= t <= fin for ini, fin in intervalos)

        def _pos(t):
            t = t + t0
            for ini, fin in intervalos:
                if ini <= t <= fin:
                    return (x0, y0 - int(16 * abs(math.sin((t - ini) * 9))))
            return (x0, y0)

        base = ImageClip(np.array(cerrada)).set_duration(dur).set_start(t0).set_position(_pos)
        if not os.path.exists(ruta_a):
            return [base]
        abierta = _cargar_mascota(ruta_a, ancho)
        if abierta.size != cerrada.size:
            abierta = abierta.resize(cerrada.size, Image.LANCZOS)
        clip_ab = ImageClip(np.array(abierta)).set_duration(dur).set_start(t0).set_position(_pos)
        alfa = np.array(abierta)[..., 3].astype("float") / 255.0

        def _mascara(t):  # visible solo en los instantes "boca abierta" mientras se habla
            return alfa if (_hablando(t) and math.sin(t * 22) > 0) else alfa * 0.0
        clip_ab = clip_ab.set_mask(VideoClip(_mascara, ismask=True, duration=dur))
        return [base, clip_ab]
    except Exception as e:
        print(f"Aviso mascota: {type(e).__name__}: {e}", flush=True)
        return None


def _parametros_presentador(duracion, segmentos, fps):
    """Parametros por fotograma para el presentador 3D: boca (visema por palabra), parpadeo, mirada, cejas, gestos."""
    import math
    import zlib
    palabras = []
    for seg in segmentos:
        for w in seg.get("words", []):
            if str(w.get("word", "")).strip():
                palabras.append((str(w["word"]).strip(), float(w["start"]), float(w["end"])))
    fin_voz = palabras[-1][2] if palabras else 0.0
    rng = random.Random(len(palabras) * 7919 + int(duracion * 10))
    parpadeos, t = [], rng.uniform(0.9, 1.8)
    while t < duracion:
        parpadeos.append(t)
        t += rng.uniform(2.4, 5.0)
    miradas, t = [(0.0, 0.0, 0.0)], 1.2
    while t < duracion:
        miradas.append((t, rng.uniform(-3.0, 3.0), rng.uniform(-2.0, 2.0)))
        t += rng.uniform(1.4, 3.0)
    # gestos: uno cada ~2.6-4 s (el primero ya en el gancho), duran ~1.1 s
    gestos, t, tipos, i = [], 0.5, ["open", "point", "count", "shrug", "open", "point"], 0
    while t < duracion - 1.0:
        gestos.append((t, t + 1.15, tipos[i % len(tipos)]))
        i += 1
        t += rng.uniform(2.6, 4.0)
    formas = ["A", "S", "E", "A", "O", "S"]

    def boca(t):
        for txt, ini, fin in palabras:
            if ini - 0.03 <= t <= fin + 0.02:
                ciclos = max(1, round(len(txt) / 3.2))
                ph = (t - ini) / max(0.05, fin - ini)
                k = min(int(ph * ciclos * 2), ciclos * 2 - 1)
                return "S" if k % 2 == 1 else formas[(zlib.crc32(txt.lower().encode()) + k) % len(formas)]
        return "smile" if t > fin_voz + 0.2 else "closed"

    def cejas(t):
        if t < 1.3:
            return 1.0
        for txt, ini, _fin in palabras:
            if ini - 0.05 <= t <= ini + 0.35 and (zlib.crc32(txt.lower().encode()) % 5 == 0 or txt[:1].isdigit()):
                return 1.0
        return 0.0

    def parpadeo(t):
        for b in parpadeos:
            d = t - b
            if 0 <= d < 0.18:
                return 0.5 if (d < 0.05 or d >= 0.13) else 1.0
        return 0.0

    def mirada(t):
        ant = miradas[0]
        for m in miradas:
            if m[0] > t:
                break
            ant = m
        return [ant[1] * min(1.0, (t - ant[0]) / 0.12), ant[2] * min(1.0, (t - ant[0]) / 0.12)]

    def gesto(t):
        for a, b, tipo in gestos:
            if a <= t <= b:
                u = (t - a) / (b - a)
                k = min(1.0, u / 0.25, (1 - u) / 0.25)
                k = max(0.0, k)
                return {"tipo": tipo, "k": k * k * (3 - 2 * k)}
        return None

    out = []
    for n in range(int(duracion * fps) + 2):
        t = n / fps
        p = {"t": round(t, 4), "boca": boca(t), "parpadeo": parpadeo(t), "mirada": mirada(t), "cejas": cejas(t),
             "hablando": any(ini - 0.03 <= t <= fin for _x, ini, fin in palabras)}
        g = gesto(t)
        if g:
            p["gesto"] = g
        out.append(p)
    return out


def _clip_presentador_3d(duracion_video, segmentos):
    """v1.13: presentador 3D estilizado (three.js dentro de Chromium headless con Playwright, WebGL por software).
    Gratis, sin IA y sin servicios externos. Se mueven cuerpo, cabeza, brazos (gestos), parpadeo, mirada, cejas y boca.
    Los fotogramas se pre-renderizan a PNG (con transparencia) y luego se colocan igual que el presentador por capas:
    grande al inicio y encogiendose a la esquina. Devuelve None si algo falta o falla (se usa la version por capas)."""
    glb = all(os.path.exists(os.path.join(PRESENTADOR_GLB_DIR, n))
              for n in ("index.html", "escena_glb.js", "modelo.glb", os.path.join("lib", "three.module.js")))
    carpeta = PRESENTADOR_GLB_DIR if glb else PRESENTADOR3D_DIR
    if duracion_video < PRESENTADOR_INTRO_SEG + 2 or (not glb and not all(
            os.path.exists(os.path.join(carpeta, n)) for n in ("three.min.js", "escena.js"))):
        return None
    try:
        import tempfile
        import numpy as np
        from moviepy.video.VideoClip import VideoClip
        from playwright.sync_api import sync_playwright
        fps = PRESENTADOR_FPS
        params = _parametros_presentador(duracion_video, segmentos, fps)
        tmp = tempfile.mkdtemp(prefix="pres3d_")
        RW, RH = 640, 720
        with sync_playwright() as pw:
            nav = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                           "--ignore-gpu-blocklist"])
            pg = nav.new_page(viewport={"width": RW, "height": RH})
            servidor = None
            if glb:  # v1.14: modelo .glb realista: se sirve la carpeta por HTTP local (modulos ES + texturas KTX2)
                import functools
                import http.server
                import threading

                class _Silencioso(http.server.SimpleHTTPRequestHandler):
                    def log_message(self, *a):
                        pass
                servidor = http.server.ThreadingHTTPServer(
                    ("127.0.0.1", 0), functools.partial(_Silencioso, directory=os.path.abspath(carpeta)))
                threading.Thread(target=servidor.serve_forever, daemon=True).start()
                pg.goto(f"http://127.0.0.1:{servidor.server_address[1]}/index.html")
                pg.wait_for_function("typeof window.init === 'function'", timeout=30000)
                pg.evaluate(f"window.init({RW},{RH})")
            else:
                pg.set_content("<html><body style='margin:0;background:transparent'><canvas id=c></canvas></body></html>")
                pg.add_script_tag(path=os.path.abspath(os.path.join(carpeta, "three.min.js")))
                pg.add_script_tag(path=os.path.abspath(os.path.join(carpeta, "escena.js")))
                pg.evaluate(f"window.init({RW},{RH})")
            lienzo_el = pg.locator("canvas")
            for n, p in enumerate(params):
                pg.evaluate("p => window.frame(p)", p)
                lienzo_el.screenshot(path=os.path.join(tmp, f"{n:05d}.png"), omit_background=True)
            nav.close()
            if servidor:
                servidor.shutdown()
        print(f"Presentador 3D: {len(params)} fotogramas renderizados", flush=True)

        W, H = RESOLUCION
        T, TR = PRESENTADOR_INTRO_SEG, 0.5
        alto_grande = int(H * 0.33)
        ancho_grande = int(RW * alto_grande / RH)
        cx_g, y_g = W // 2, int(H * 0.04)
        alto_c = int(H * 0.17)
        x_c, y_c = 20, int(H * 0.235)
        ALTO_LIENZO = int(H * 0.52)
        rampa = np.clip((RH - np.arange(RH)) / (RH * 0.16), 0.0, 1.0)[:, None]
        cache = {}
        # halo oscuro suave detras del presentador (lo separa de cualquier imagen) y rotulo con el nombre
        yy, xx = np.mgrid[-1:1:200j, -1:1:200j]
        halo_base = np.clip(1.0 - np.sqrt(xx ** 2 + yy ** 2), 0.0, 1.0) ** 1.6
        halo_base = (halo_base * 120).astype("uint8")
        try:
            fuente_n = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        except Exception:
            fuente_n = ImageFont.load_default()
        _med = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        tw = int(_med.textlength(PRESENTADOR_NOMBRE, font=fuente_n))
        pill = Image.new("RGBA", (tw + 70, 64), (0, 0, 0, 0))
        _d = ImageDraw.Draw(pill)
        _d.rounded_rectangle((0, 0, pill.width - 1, 63), radius=32, fill=(15, 20, 36, 215), outline=(255, 176, 32, 255), width=3)
        _d.ellipse((20, 24, 36, 40), fill=(255, 176, 32, 255))
        _d.text((50, 12), PRESENTADOR_NOMBRE, font=fuente_n, fill=(255, 255, 255, 255))

        def _estado(t):
            if t < T:
                pop = min(1.0, t / 0.3)
                h = int(alto_grande * (0.6 + 0.4 * (1 - (1 - pop) ** 3)))
                w = int(RW * h / RH)
                return h, cx_g - w // 2, y_g + (alto_grande - h)
            k = min(1.0, (t - T) / TR)
            k = k * k * (3 - 2 * k)
            h = int(alto_grande + (alto_c - alto_grande) * k)
            x = int((cx_g - ancho_grande // 2) + (x_c - (cx_g - ancho_grande // 2)) * k)
            return h, x, int(y_g + (y_c - y_g) * k)

        def _render(t):
            if cache.get("t") == t:
                return cache["f"]
            n = min(len(params) - 1, int(round(t * fps)))
            im = Image.open(os.path.join(tmp, f"{n:05d}.png")).convert("RGBA")
            fa = np.array(im)
            fa[..., 3] = (fa[..., 3] * rampa).astype("uint8")  # se desvanece por abajo
            h, x, y = _estado(t)
            fig = Image.fromarray(fa).resize((max(1, int(RW * h / RH)), h), Image.LANCZOS)
            lienzo = Image.new("RGBA", (W, ALTO_LIENZO), (0, 0, 0, 0))
            hw, hh = int(fig.width * 1.5), int(fig.height * 1.15)
            halo = Image.fromarray(halo_base, "L").resize((hw, hh), Image.BILINEAR)
            lienzo.paste((0, 0, 0, 255), (x - (hw - fig.width) // 2, y - int(fig.height * 0.05)), halo)
            lienzo.paste(fig, (x, y), fig)
            if t < T + 0.4:  # rotulo: entra deslizando y se va al encogerse el presentador
                a = min(1.0, max(0.0, (t - 0.5) / 0.35)) * min(1.0, max(0.0, (T + 0.4 - t) / 0.3))
                if a > 0:
                    pl = pill.copy()
                    pl.putalpha(pill.getchannel("A").point(lambda v: int(v * a)))
                    desliz = int((1 - min(1.0, max(0.0, (t - 0.5) / 0.35))) * 40)
                    lienzo.alpha_composite(pl, (max(0, (W - pl.width) // 2), min(ALTO_LIENZO - pl.height, int(alto_grande + y_g - 44 + desliz))))
            cache["t"], cache["f"] = t, np.array(lienzo)
            return cache["f"]

        rgb = VideoClip(lambda t: _render(t)[..., :3], duration=duracion_video)
        msk = VideoClip(lambda t: _render(t)[..., 3].astype("float") / 255.0, ismask=True, duration=duracion_video)
        return [rgb.set_mask(msk).set_position((0, 0))]
    except Exception as e:
        print(f"Aviso presentador 3D: {type(e).__name__}: {e}", flush=True)
        return None


def _clip_presentador_rig(duracion_video, segmentos):
    """v1.13: presentador animado por CAPAS (carpeta PRESENTADOR_DIR con 18 PNG del mismo tamano). Gratis, sin IA y
    sin red. Movimiento: respiracion, balanceo suave de cabeza, parpadeos, miradas, cejas que se alzan con las
    palabras y 5 formas de boca sincronizadas con los tiempos de palabra de la voz. Sale GRANDE los primeros
    PRESENTADOR_INTRO_SEG segundos y luego se encoge a la esquina con una transicion suave. None si faltan capas."""
    import math
    import zlib
    nombres = ["body", "cuello", "pelo_atras", "cabeza", "pelo_frente", "ojos", "pupilas", "cejas", "cejas_alzadas",
               "gafas", "parpado_medio", "parpado_cerrado", "boca_cerrada", "boca_sonrisa", "boca_pequena",
               "boca_abierta", "boca_O", "boca_ancha"]
    if duracion_video < PRESENTADOR_INTRO_SEG + 2 or not all(
            os.path.exists(os.path.join(PRESENTADOR_DIR, n + ".png")) for n in nombres):
        return None
    try:
        import numpy as np
        from moviepy.video.VideoClip import VideoClip
        capa = {n: Image.open(os.path.join(PRESENTADOR_DIR, n + ".png")).convert("RGBA") for n in nombres}
        LW, LH = capa["body"].size
        pivote = (LW // 2, int(LH * 0.64))  # base del cuello: la cabeza gira alrededor
        W, H = RESOLUCION
        T, TR = PRESENTADOR_INTRO_SEG, 0.5
        palabras = []
        for seg in segmentos:
            for w in seg.get("words", []):
                if str(w.get("word", "")).strip():
                    palabras.append((str(w["word"]).strip(), float(w["start"]), float(w["end"])))
        fin_voz = palabras[-1][2] if palabras else 0.0
        rng = random.Random(len(palabras) * 7919 + int(duracion_video * 10))
        parpadeos, t = [], rng.uniform(0.9, 1.8)
        while t < duracion_video:
            parpadeos.append(t)
            t += rng.uniform(2.4, 5.0)
        miradas, t = [(0.0, 0.0, 0.0)], 1.2
        while t < duracion_video:
            miradas.append((t, rng.uniform(-3.5, 3.5), rng.uniform(-2.0, 2.0)))
            t += rng.uniform(1.4, 3.0)
        formas = ["boca_abierta", "boca_pequena", "boca_ancha", "boca_abierta", "boca_O", "boca_pequena"]

        def _boca(t):
            for i, (txt, ini, fin) in enumerate(palabras):
                if ini - 0.03 <= t <= fin + 0.02:
                    ciclos = max(1, round(len(txt) / 3.2))
                    ph = (t - ini) / max(0.05, fin - ini)
                    k = min(int(ph * ciclos * 2), ciclos * 2 - 1)
                    if k % 2 == 1:
                        return "boca_pequena"  # cierre parcial entre silabas
                    return formas[(zlib.crc32(txt.lower().encode()) + k) % len(formas)]
            return "boca_sonrisa" if t > fin_voz + 0.2 else "boca_cerrada"

        def _cejas_alzadas(t):
            if t < 1.3:
                return True
            for txt, ini, fin in palabras:
                if ini - 0.05 <= t <= ini + 0.35 and (zlib.crc32(txt.lower().encode()) % 5 == 0 or txt[:1].isdigit()):
                    return True
            return False

        def _parpado(t):
            for b in parpadeos:
                d = t - b
                if 0 <= d < 0.18:
                    return "parpado_medio" if (d < 0.05 or d >= 0.13) else "parpado_cerrado"
            return None

        def _mirada(t):
            ant = miradas[0]
            for m in miradas:
                if m[0] > t:
                    break
                ant = m
            suave = min(1.0, (t - ant[0]) / 0.12)
            return ant[1] * suave * (1.0 if t > 0.6 else 0.0), ant[2] * suave * (1.0 if t > 0.6 else 0.0)

        alto_grande = int(H * 0.31)
        ancho_grande = int(LW * alto_grande / LH)
        cx_g, y_g = W // 2, int(H * 0.045)
        alto_c = min(MASCOTA_ALTO_MAX + 30, int(H * 0.17))
        ancho_c = int(LW * alto_c / LH)
        x_c, y_c = 28, int(H * 0.235)
        ALTO_LIENZO = int(H * 0.52)

        def _estado(t):
            if t < T:
                pop = min(1.0, t / 0.3)
                e = 1 - (1 - pop) ** 3
                h = int(alto_grande * (0.6 + 0.4 * e))
                w = int(LW * h / LH)
                return h, cx_g - w // 2, y_g + (alto_grande - h)
            k = min(1.0, (t - T) / TR)
            k = k * k * (3 - 2 * k)
            h = int(alto_grande + (alto_c - alto_grande) * k)
            x = int((cx_g - ancho_grande // 2) + (x_c - (cx_g - ancho_grande // 2)) * k)
            y = int(y_g + (y_c - y_g) * k)
            return h, x, y

        cache = {}
        rampa = np.clip((LH - np.arange(LH)) / (LH * 0.20), 0.0, 1.0)[:, None]  # 1 arriba, 0 en el borde inferior

        def _render(t):
            if cache.get("t") == t:
                return cache["f"]
            h, x, y = _estado(t)
            # cabeza
            cab = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            dx, dy = _mirada(t)
            pup = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            pup.alpha_composite(capa["pupilas"], (int(round(dx * LW / 400 * 1.2)), int(round(dy * LH / 500 * 1.2))))
            ojos = capa["ojos"].copy()
            # las pupilas solo se ven dentro de los ojos (recorte con el alfa de las "ojos")
            m = np.array(ojos)[..., 3] > 0
            pa = np.array(pup)
            pa[..., 3] = np.where(m, pa[..., 3], 0)
            pup = Image.fromarray(pa)
            for n in ("pelo_atras", "cabeza"):
                cab.alpha_composite(capa[n])
            cab.alpha_composite(ojos)
            cab.alpha_composite(pup)
            lid = _parpado(t)
            if lid:
                cab.alpha_composite(capa[lid])
            cab.alpha_composite(capa["cejas_alzadas" if _cejas_alzadas(t) else "cejas"])
            cab.alpha_composite(capa["gafas"])
            cab.alpha_composite(capa[_boca(t)])
            cab.alpha_composite(capa["pelo_frente"])
            hablando = any(ini - 0.03 <= t <= fin for _x, ini, fin in palabras)
            ang = 1.6 * math.sin(t * 0.9) + 0.9 * math.sin(t * 1.9 + 1.0) + (1.2 * math.sin(t * 5.5) if hablando else 0.0)
            cab = cab.rotate(ang, resample=Image.BICUBIC, center=pivote)
            bob = 3.0 * math.sin(t * 1.25) + (2.5 * abs(math.sin(t * 6.0)) if hablando else 0.0)
            # cuerpo (respira)
            cuerpo = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            cuerpo.alpha_composite(capa["body"])
            resp = 1.0 + 0.010 * math.sin(t * 2.0)
            cuerpo = cuerpo.resize((LW, int(LH * resp)), Image.BICUBIC).crop((0, int(LH * resp) - LH, LW, int(LH * resp)))
            fig = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            fig.alpha_composite(cuerpo)
            tmp = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
            tmp.alpha_composite(capa["cuello"])
            fig.alpha_composite(tmp)
            fig.alpha_composite(cab, (0, int(round(bob - 1.5 * (resp - 1.0) * LH))))
            fa = np.array(fig)  # el torso se desvanece abajo (sin borde recto flotando sobre la imagen)
            fa[..., 3] = (fa[..., 3] * rampa).astype("uint8")
            fig = Image.fromarray(fa)
            w = int(LW * h / LH)
            fig = fig.resize((w, h), Image.LANCZOS)
            lienzo = Image.new("RGBA", (W, ALTO_LIENZO), (0, 0, 0, 0))
            lienzo.alpha_composite(fig, (max(0, x), max(0, y))) if (x >= 0 and y >= 0) else lienzo.paste(fig, (x, y), fig)
            cache["t"], cache["f"] = t, np.array(lienzo)
            return cache["f"]

        rgb = VideoClip(lambda t: _render(t)[..., :3], duration=duracion_video)
        msk = VideoClip(lambda t: _render(t)[..., 3].astype("float") / 255.0, ismask=True, duration=duracion_video)
        return [rgb.set_mask(msk).set_position((0, 0))]
    except Exception as e:
        print(f"Aviso presentador (capas): {type(e).__name__}: {e}", flush=True)
        return None


def _clip_presentador(duracion_video, segmentos):
    """v1.13: un presentador (dibujo) abre el video: aparece GRANDE arriba al centro los primeros PRESENTADOR_INTRO_SEG
    segundos diciendo el gancho (boca abierta/cerrada al ritmo de la voz), luego se encoge hacia la esquina y sigue
    como mascota pequena el resto del video. Opcional: sin presentador.png devuelve None (se usa la mascota normal)."""
    if not os.path.exists(PRESENTADOR_PATH) or duracion_video < PRESENTADOR_INTRO_SEG + 2:
        return None
    try:
        import math
        import numpy as np
        from moviepy.video.VideoClip import VideoClip
        T, TR = PRESENTADOR_INTRO_SEG, 0.45  # intro y transicion hacia la esquina
        W, H = RESOLUCION
        cerrada = _cargar_mascota_libre(PRESENTADOR_PATH)
        abierta = _cargar_mascota_libre(PRESENTADOR_ABIERTA_PATH) if os.path.exists(PRESENTADOR_ABIERTA_PATH) else cerrada
        intervalos = [(ini, fin) for _t, ini, fin in grupos_de_subtitulos(segmentos, 3)]
        alto_grande = int(H * 0.30)
        cx_g, y_g = W // 2, int(H * 0.05)  # arriba, centrado: por debajo queda libre el gancho (40 %)
        ancho_c = 250
        alto_c = min(MASCOTA_ALTO_MAX, int(cerrada.height * ancho_c / cerrada.width))
        x_c, y_c = 40, int(H * 0.24)

        def _estado(t):  # -> (alto, esquina_sup_izq)
            if t < T:
                pop = min(1.0, t / 0.25)  # entrada con "pop"
                h = int(alto_grande * (0.55 + 0.45 * (1 - (1 - pop) ** 2)))
                w = int(cerrada.width * h / cerrada.height)
                return h, (cx_g - w // 2, y_g + (alto_grande - h))
            k = min(1.0, (t - T) / TR)
            k = k * k * (3 - 2 * k)
            h = int(alto_grande + (alto_c - alto_grande) * k)
            w = int(cerrada.width * h / cerrada.height)
            wg = int(cerrada.width * alto_grande / cerrada.height)
            x = int((cx_g - wg // 2) + (x_c - (cx_g - wg // 2)) * k)
            y = int(y_g + (y_c - y_g) * k)
            return h, (x, y)

        cache = {}

        def _render(t):
            if t in cache:
                return cache[t]
            h, (x, y) = _estado(t)
            hablando = any(ini <= t <= fin for ini, fin in intervalos)
            if hablando:
                y -= int(10 * abs(math.sin(t * 9)))
            base = abierta if (hablando and math.sin(t * 22) > 0) else cerrada
            im = base.resize((max(1, int(base.width * h / base.height)), h), Image.LANCZOS)
            lienzo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            lienzo.paste(im, (x, y), im)
            cache.clear()
            cache[t] = np.array(lienzo)
            return cache[t]

        dur = T + TR  # solo la parte grande/animada; luego toma el relevo la mascota pequena
        rgb = VideoClip(lambda t: _render(t)[..., :3], duration=dur)
        msk = VideoClip(lambda t: _render(t)[..., 3].astype("float") / 255.0, ismask=True, duration=dur)
        anim = rgb.set_mask(msk).set_position((0, 0))
        resto = _clip_mascota(duracion_video, segmentos, PRESENTADOR_PATH, PRESENTADOR_ABIERTA_PATH, t0=dur) or []
        return [anim, *resto]
    except Exception as e:
        print(f"Aviso presentador: {type(e).__name__}: {e}", flush=True)
        return None


def _cargar_mascota_libre(ruta):
    """Imagen RGBA sin reducir (para animar el tamano)."""
    im = Image.open(ruta).convert("RGBA")
    return im


def _preparar_clip(ruta, dur_max):
    try:
        c = VideoFileClip(ruta).without_audio()
    except Exception:
        return None
    if c.duration < 0.5:
        c.close()
        return None
    escala = max(RESOLUCION[0] / c.w, RESOLUCION[1] / c.h)
    c = c.resize(escala)
    c = c.crop(x_center=c.w/2, y_center=c.h/2,
               width=RESOLUCION[0], height=RESOLUCION[1])
    dur_clip = min(c.duration, dur_max, random.uniform(CLIP_MIN, CLIP_MAX))
    if dur_clip <= 0:
        c.close()
        return None
    c = c.subclip(0, dur_clip)
    _RUTAS_USADAS.add(ruta)

    # Efecto Ken Burns: zoom lento y continuo (in o out, al azar) para que el
    # clip se sienta mas dinamico/producido en vez de una imagen estatica.
    # El zoom es sutil (hasta 12%) para no verse forzado ni pixelar el video.
    zoom_final = random.uniform(1.06, 1.12)
    hacia_adentro = random.random() < 0.7  # 70% zoom in, 30% zoom out
    def _escala_tiempo(t):
        progreso = t / dur_clip if dur_clip > 0 else 0
        if hacia_adentro:
            return 1.0 + (zoom_final - 1.0) * progreso
        return zoom_final - (zoom_final - 1.0) * progreso
    c = c.resize(_escala_tiempo)
    c = c.crop(x_center=RESOLUCION[0]/2, y_center=RESOLUCION[1]/2,
               width=RESOLUCION[0], height=RESOLUCION[1])
    return c


def _rellenar_con_pool(clips_finales, tiempo_acumulado, limite, pool):
    if not pool:
        return tiempo_acumulado
    pool_s = list(pool)
    random.shuffle(pool_s)
    idx = 0
    intentos = 0
    while tiempo_acumulado < limite and intentos < len(pool_s) * 3:
        c = _preparar_clip(pool_s[idx % len(pool_s)], limite - tiempo_acumulado)
        idx += 1
        intentos += 1
        if c is None:
            continue
        clips_finales.append(c)
        tiempo_acumulado += c.duration
    return tiempo_acumulado


USAR_PERSONAJE = os.environ.get("USAR_PERSONAJE", "0").strip() == "1"  # v1.13: sin personaje dibujado por defecto
ETIQUETA_FIJA = os.environ.get("ETIQUETA_FIJA", "1").strip() != "0"  # v1.13: rotulo fijo arriba en todo el video

_FIN_COLGANTE = {"the", "a", "an", "of", "to", "and", "or", "in", "on", "at", "for", "with", "is", "are", "was", "were",
                 "can", "that", "this", "its", "their", "by", "from", "as", "but", "allow", "allows", "has", "have",
                 "be", "it", "so", "than", "into", "over", "your", "my", "his", "her", "our"}


_VERBOS = set("""is are was were be been can could will would shall should must may might do does did have has had
sound sounds look looks eat eats live lives survive survives die dies sleep sleeps run runs fly flies swim swims see sees
hear hears make makes grow grows break breaks hold holds beat beats weigh weighs reach reaches jump jumps freeze freezes
hunt hunts exist exists defy defies use uses glow glows regrow change changes hit hits score scores win wins lose loses
take takes get gets go goes come comes know knows think thinks find finds stop stops keep keeps turn turns become becomes
feel feels taste tastes smell smells talk talks sing sings dance dances fall falls move moves produce produces carry carries
shock shocks blow blows drink drinks breathe breathes heal heals stay stays last lasts cost costs work works need needs
stand stands pull pulls push pushes kill kills hide hides fool fools trick tricks steal steals sell sells build builds
shouldn't can't won't doesn't don't isn't aren't wasn't never ever just still only""".split())


def hook_valido(hook: str) -> bool:
    """v1.13: rechaza ganchos rotos (fragmentos colgados, signos sueltos, demasiado cortos o largos)."""
    h = re.sub(r"\s+", " ", str(hook or "")).strip()
    palabras = h.split()
    if not 3 <= len(palabras) <= 12:
        return False
    if any(re.fullmatch(r"[-\u2013\u2014]+\w*", w) for w in palabras):  # "-0", "-ELAMURNE"
        return False
    ultima = re.sub(r"[^A-Za-z]", "", palabras[-1]).lower()
    if ultima in _FIN_COLGANTE:
        return False
    if not any(len(re.sub(r"[^A-Za-z]", "", w)) >= 4 for w in palabras):
        return False
    # una frase completa lleva verbo (o numero, o es una pregunta): descarta "SOLID FOR MONTHS", "THE ETRUSCAN SHREW"
    bajas = [w.lower().strip(".,!?\"'") for w in palabras]
    if not (any(w in _VERBOS or w.endswith("ed") for w in bajas) or any(ch.isdigit() for ch in h) or h.endswith("?")):
        return False
    return True


def _texto_sin_emoji(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\x00-\x7F]+", "", t or "")).strip(" -:,.")


def hook_de_respaldo(contenido: dict) -> str:
    """Gancho derivado del titulo (sin emoji) o, si no sirve, del texto de miniatura."""
    for cand in (_texto_sin_emoji(limpiar_titulo(contenido.get("titulo", ""))),
                 _texto_sin_emoji(str(contenido.get("miniatura", "")).title())):
        if cand and hook_valido(cand):
            return cand
    return "These facts sound fake but are real"


def texto_etiqueta(contenido: dict) -> str:
    """Rotulo corto (maximo 5 palabras / 30 caracteres) que resume el video; sale en TODOS los fotogramas."""
    t = _texto_sin_emoji(str(contenido.get("miniatura", ""))).upper()
    if not t or len(t) > 30:
        t = _texto_sin_emoji(limpiar_titulo(contenido.get("titulo", ""))).upper()
    palabras = t.split()[:5]
    t = " ".join(palabras)
    return t[:30].rsplit(" ", 1)[0] if len(t) > 30 and " " in t[:30] else t[:30]


def crear_etiqueta(texto: str, color: str, duracion: float):
    """Pastilla oscura con borde de color y el texto del rotulo, centrada arriba."""
    import numpy as np
    try:
        fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    except Exception:
        fuente = ImageFont.load_default()
    med = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    ancho = min(RESOLUCION[0] - 80, int(med.textlength(texto, font=fuente)) + 110)
    img = Image.new("RGBA", (ancho, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, ancho - 1, 83), radius=42, fill=(12, 16, 30, 200), outline=color, width=4)
    d.ellipse((26, 33, 44, 51), fill=color)
    d.text((62, 14), texto, font=fuente, fill=(255, 255, 255, 255))
    return ImageClip(np.array(img)).set_duration(duracion)


def crear_texto(texto, fontsize, color, stroke_color="black", stroke_width=2, ancho=None):
    """Texto como imagen con PIL (en vez de TextClip/ImageMagick, que en GitHub
    falla por la politica de seguridad de ImageMagick). Devuelve un ImageClip
    con fondo transparente, texto centrado y ajustado en varias lineas."""
    import numpy as np
    ruta_fuente = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    try:
        fuente = ImageFont.truetype(ruta_fuente, fontsize)
    except Exception:
        fuente = ImageFont.load_default()
    ancho_max = ancho if ancho else RESOLUCION[0] - 100
    medidor = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if medidor.textlength(prueba, font=fuente) > ancho_max and actual:
            lineas.append(actual)
            actual = palabra
        else:
            actual = prueba
    if actual:
        lineas.append(actual)
    if not lineas:
        lineas = [" "]
    margen = stroke_width + 6
    alto_linea = int(fontsize * 1.25)
    ancho_img = ancho if ancho else int(
        max(medidor.textlength(l, font=fuente) for l in lineas)) + 2 * margen
    alto_img = alto_linea * len(lineas) + 2 * margen
    img = Image.new("RGBA", (ancho_img, alto_img), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = margen
    for linea in lineas:
        w = medidor.textlength(linea, font=fuente)
        d.text(((ancho_img - w) / 2, y), linea, font=fuente, fill=color,
               stroke_width=stroke_width, stroke_fill=stroke_color)
        y += alto_linea
    return ImageClip(np.array(img))


def armar_video(clips_por_escena, pool_generico, imagenes_ia, audio_path,
                 segmentos, hook_texto, musica_path, categoria,
                 salida="video_mindblown.mp4", proporciones=None, episodio=None, etiqueta=None):
    audio_voz = AudioFileClip(audio_path)
    duracion_total = audio_voz.duration
    duracion_video = duracion_total + DURACION_HOOK
    color_sub = categoria["color_sub"]

    n_escenas = max(len(clips_por_escena), 1)
    dur_por_escena = duracion_total / n_escenas
    # Limites de cada escena segun cuantas palabras tiene su dato: cada imagen
    # aparece cuando la voz habla de ESE dato (antes: reparto uniforme).
    if proporciones and len(proporciones) == n_escenas and sum(proporciones) > 0:
        total_p = float(sum(proporciones))
        limites, acum = [], 0.0
        for pw in proporciones:
            acum += pw
            limites.append(duracion_total * acum / total_p)
    else:
        limites = [(k + 1) * dur_por_escena for k in range(n_escenas)]
    clips_finales = []
    tiempo_acumulado = 0.0
    _limites_num = list(limites)  # v1.14: para el numero de cuenta atras

    for i in range(n_escenas):
        limite_tramo = limites[i]
        clips_escena = list(clips_por_escena[i]) if i < len(clips_por_escena) else []
        random.shuffle(clips_escena)

        if i < len(imagenes_ia) and imagenes_ia:
            try:
                # v1.9: la imagen de IA dura todo el dato (con zoom lento) -> menos cortes y la
                # imagen coincide con lo que se narra. IMAGEN_COMPLETA=0 vuelve al comportamiento v1.8.
                dur = (limite_tramo - tiempo_acumulado) if IMAGEN_COMPLETA \
                    else min(2.5, limite_tramo - tiempo_acumulado)
                if dur > 0.1 and IMAGEN_COMPLETA:
                    resto = dur
                    while resto > 0.1:  # v1.14: cortes de <= IMAGEN_MAX_S, cada uno con su propio zoom
                        trozo = resto if resto <= IMAGEN_MAX_S * 1.4 else IMAGEN_MAX_S
                        clips_finales.append(_preparar_imagen(imagenes_ia[i], trozo))
                        resto -= trozo
                    tiempo_acumulado += dur
                elif dur > 0.1:
                    clips_finales.append(ImageClip(imagenes_ia[i]).set_duration(dur))
                    tiempo_acumulado += dur
            except Exception:
                pass

        puntero = 0
        while tiempo_acumulado < limite_tramo and puntero < len(clips_escena):
            c = _preparar_clip(clips_escena[puntero], limite_tramo - tiempo_acumulado)
            puntero += 1
            if c is None:
                continue
            clips_finales.append(c)
            tiempo_acumulado += c.duration

        tiempo_acumulado = _rellenar_con_pool(
            clips_finales, tiempo_acumulado, limite_tramo, pool_generico
        )

        if tiempo_acumulado < limite_tramo - 0.1 and imagenes_ia:
            try:
                c = ImageClip(imagenes_ia[i % len(imagenes_ia)]).set_duration(
                    limite_tramo - tiempo_acumulado
                )
                clips_finales.append(c)
                tiempo_acumulado = limite_tramo
            except Exception:
                pass

    if tiempo_acumulado < duracion_total - 0.1:
        tiempo_acumulado = _rellenar_con_pool(
            clips_finales, tiempo_acumulado, duracion_total, pool_generico
        )

    if not clips_finales:
        raise RuntimeError("No se pudo armar ningun clip")

    video_base = concatenate_videoclips(clips_finales, method="compose")
    video_base = video_base.set_duration(duracion_video)

    audio_voz_delayed = audio_voz.set_start(DURACION_HOOK)
    audios = [audio_voz_delayed]
    if musica_path:
        try:
            musica = AudioFileClip(musica_path)
            if musica.duration < duracion_video:
                import math
                musica = concatenate_audioclips(
                    [musica] * math.ceil(duracion_video / musica.duration)
                )
            audios.append(musica.subclip(0, duracion_video).volumex(VOLUMEN_MUSICA))
        except Exception as e:
            print(f"Aviso musica: {e}")

    video_base = video_base.set_audio(CompositeAudioClip(audios))

    subtitulos = []

    import numpy as np
    overlay = (
        ImageClip(np.zeros((RESOLUCION[1], RESOLUCION[0], 3), dtype=np.uint8))
        .set_opacity(0.25)
        .set_start(0)
        .set_end(DURACION_TEXTO_HOOK)
    )

    hook_clip = crear_texto(
        hook_texto.upper(), 78, "white", color_sub, 4, RESOLUCION[0]-80
    ).set_start(0).set_end(DURACION_TEXTO_HOOK).set_position(("center", 0.40), relative=True)
    subtitulos.append(hook_clip)

    # (Se quito la etiqueta fija 'MINDBLOWN #N' del inicio: era identica en todos los videos.)

    PALABRAS_CLAVE = {
        "impossible", "never", "ever", "first", "only", "record",
        "insane", "incredible", "unbelievable", "shocking", "mind-blowing",
        "fastest", "biggest", "smallest", "rarest", "deadliest",
        "survived", "discovered", "comment", "fake", "logic",
    }

    # Subtitulos en GRUPOS de 2-3 palabras (no palabra suelta): si YouTube
    # captura un fotograma al azar como miniatura de vista previa (pasa en la
    # cuadricula de Shorts del canal), que se vea una frase con sentido y no
    # una sola palabra suelta y confusa tipo "DON'T" o "SALTWATER".
    TAMANO_GRUPO = 3

    # v1.4: cada grupo aparece y desaparece segun el tiempo REAL de sus palabras
    # (Whisper word_timestamps), no con un reparto uniforme del segmento.
    for texto_grupo, ini, fin in grupos_de_subtitulos(segmentos, TAMANO_GRUPO):
        t_inicio = ini + DURACION_HOOK
        t_fin = fin + DURACION_HOOK
        grupo = texto_grupo.split()
        if not grupo:
            continue

        contiene_numero = any(
            any(n in p for n in ["10","9","8","7","6","5","4","3","2","1"])
            for p in grupo
        )
        contiene_clave = any(
            p.lower().strip(".,!?") in PALABRAS_CLAVE for p in grupo
        )
        color = "#FFD700" if contiene_numero else (color_sub if contiene_clave else "white")
        tam = 72 if len(grupo) > 1 else 88

        subtitulos.append(crear_texto(
            texto_grupo.upper(), tam, "black", "black", 4, RESOLUCION[0]-100
        ).set_start(t_inicio).set_end(t_fin).set_position(
            (RESOLUCION[0]//2 - 3 - (RESOLUCION[0]-100)//2, int(RESOLUCION[1] * 0.70) + 3)
        ))
        subtitulos.append(crear_texto(
            texto_grupo.upper(), tam, color, "black", 2, RESOLUCION[0]-100
        ).set_start(t_inicio).set_end(t_fin).set_position(
            ("center", 0.70), relative=True
        ))

    dur_cta = min(3.0, duracion_video)
    t_inicio_cta = duracion_video - dur_cta
    cta_clip = crear_texto(
        random.choice(CTA_FINALES), 64, "white", color_sub, 4,
        RESOLUCION[0]-100
    ).set_start(t_inicio_cta).set_end(duracion_video).set_position(
        ("center", 0.15), relative=True
    )
    subtitulos.append(cta_clip)

    # Aviso corto a mitad del video: refuerza la retencion ("espera al #1") y
    # recuerda seguir el canal justo cuando el espectador esta enganchado.
    if duracion_video > 12:
        t_mid = min(18.0, duracion_video * 0.5)  # CTA hablado/escrito ~20s: muchos se van antes del final
        mid_clip = crear_texto(
            random.choice(CTA_MITAD), 52, "white", color_sub, 3,
            RESOLUCION[0]-160
        ).set_start(t_mid).set_end(t_mid + 2.2).set_position(
            ("center", 0.10), relative=True
        )
        subtitulos.append(mid_clip)

    mascota = [] if not USAR_PERSONAJE else _clip_presentador_3d(duracion_video, segmentos) or _clip_presentador_rig(duracion_video, segmentos) or _clip_presentador(duracion_video, segmentos) or _clip_mascota(duracion_video, segmentos)  # v1.13: presentador; v1.9 (opcional); v1.12: lista de 1-2 clips
    if mascota:
        subtitulos.extend(mascota)
    if NUMERO_EN_PANTALLA and n_escenas >= 3:  # v1.14: "#5", "#4"... mientras suena cada dato (cuenta atras visible)
        try:
            ini_t = 0.0
            for i, fin_t in enumerate(_limites_num):
                numero = n_escenas - i
                dur_n = fin_t - ini_t
                if i == n_escenas - 1:
                    dur_n -= 3.4  # el ultimo dato incluye la frase final (comentar/suscribirse): sin numero encima
                if dur_n > 0.5:
                    subtitulos.append(
                        crear_texto(f"#{numero}", 80, "white", color_sub, 5, 200)
                        .set_start(DURACION_HOOK + ini_t + 0.05).set_duration(dur_n - 0.1)
                        .set_position((30, int(RESOLUCION[1] * 0.095))))
                ini_t = fin_t
        except Exception as e:
            print(f"Aviso numero en pantalla: {type(e).__name__}: {e}", flush=True)
    if ETIQUETA_FIJA and etiqueta:  # v1.13: cualquier fotograma que YouTube elija como vista previa dice de que va
        try:
            subtitulos.append(crear_etiqueta(etiqueta, color_sub, duracion_video)
                              .set_position(("center", 0.055), relative=True))
        except Exception as e:
            print(f"Aviso etiqueta: {type(e).__name__}: {e}", flush=True)

    final = CompositeVideoClip(
        [video_base, overlay, *subtitulos]
    ).set_duration(duracion_video)

    final.write_videofile(
        salida, fps=30, codec="libx264", audio_codec="aac",
        threads=2, preset=X264_PRESET, bitrate="8000k"
    )
    return salida


def _contador_respaldo() -> int:
    """Si GitHub falla: numero basado en la fecha (crece cada dia) en vez de repetir #1."""
    base = datetime.date(2026, 1, 1)
    return max(1, (datetime.date.today() - base).days)


def leer_contador() -> int:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GH_TOKEN", "")
    if not repo or not token:
        print("Aviso contador: faltan GITHUB_REPOSITORY/GH_TOKEN; uso numero por fecha", flush=True)
        return _contador_respaldo()
    try:
        r = requests.get(
            f"https://api.github.com/repos/{repo}/contents/contador.txt",
            headers={"Authorization": f"token {token}"}, timeout=15
        )
        if r.status_code == 200:
            contenido = base64.b64decode(r.json()["content"]).decode().strip()
            return int(contenido)
        print(f"Aviso contador (lectura): HTTP {r.status_code}; uso numero por fecha", flush=True)
    except Exception as e:
        print(f"Aviso contador (lectura): {e}; uso numero por fecha", flush=True)
    return _contador_respaldo()


def _github_put(ruta: str, contenido_texto: str, mensaje: str, anexar: bool = False) -> bool:
    """Crea/actualiza un archivo del repo. Con anexar=True agrega al final.
    v1.12: el contenido previo se lee en bruto (la API normal lo devuelve vacio en archivos > 1 MB) y, si la
    lectura falla, NO se escribe: antes el archivo acababa sobrescrito con una sola linea."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GH_TOKEN", "")
    if not repo or not token:
        return False
    for _intento in range(4):  # v1.15.1: si otra ejecucion escribio el archivo a la vez (409/422), se relee y se reintenta
        res = _github_put_una_vez(repo, ruta, contenido_texto, mensaje, anexar)
        if res != "conflicto":
            return res is True
        time.sleep(2 + 3 * _intento)
    return False


def _github_put_una_vez(repo, ruta, contenido_texto, mensaje, anexar):
    try:
        url = f"https://api.github.com/repos/{repo}/contents/{ruta}"
        r = requests.get(url, headers=_gh_headers(), timeout=20)
        sha, previo = None, ""
        if r.status_code == 200:
            sha = r.json().get("sha")
            if anexar:
                previo, estado = _gh_leer_texto(ruta)
                if estado != "ok":
                    print(f"Aviso GitHub {ruta}: no se pudo leer el contenido previo; no se escribe para no perderlo",
                          flush=True)
                    return False
        elif r.status_code != 404:
            print(f"Aviso GitHub {ruta}: HTTP {r.status_code}", flush=True)
            return False
        texto = previo + contenido_texto
        body = {"message": mensaje,
                "content": base64.b64encode(texto.encode()).decode()}
        if sha:
            body["sha"] = sha
        w = requests.put(url, headers=_gh_headers(), json=body, timeout=30)
        if w.status_code in (409, 422):
            print(f"Aviso GitHub {ruta}: conflicto de escritura (HTTP {w.status_code}), reintento", flush=True)
            return "conflicto"
        if w.status_code not in (200, 201):
            print(f"Aviso GitHub {ruta}: HTTP {w.status_code} {w.text[:120]}", flush=True)
            return False
        return True
    except Exception as e:
        print(f"Aviso GitHub {ruta}: {type(e).__name__}", flush=True)
        return False


def actualizar_contador(numero: int):
    _github_put("contador.txt", str(numero), f"Actualizar contador a {numero}")


def registrar_video(datos: dict):
    """Una linea JSON por video en registro_videos.jsonl (en el repo), para poder
    comparar luego que tema/formato/angulo/voz funciona mejor segun YouTube Studio."""
    linea = json.dumps(datos, ensure_ascii=False) + "\n"
    try:
        with open("registro_videos.jsonl", "a", encoding="utf-8") as f:
            f.write(linea)
    except Exception:
        pass
    _github_put("registro_videos.jsonl", linea, f"Registro video #{datos.get('episodio')}", anexar=True)


HISTORIAL_MAX = 600  # cuantos IDs de clips recientes recordar (v1.12: ahora son solo los clips usados, ~10 por video)


def _leer_historial_lista() -> tuple:
    """Historial de IDs de clips en orden (antiguos primero) y el estado de lectura."""
    texto, estado = _gh_leer_texto("historial_clips.json")
    if estado != "ok":
        return [], estado
    try:
        return [str(x) for x in json.loads(texto)], "ok"
    except Exception:
        return [], "error"


def leer_historial_clips() -> set:
    """Lee los IDs de clips de Pexels usados recientemente, para evitar
    repetirlos en videos nuevos."""
    lista, _estado = _leer_historial_lista()
    return set(lista)


def actualizar_historial_clips(ids_usados_nuevos: set, ids_previos: set):
    """v1.12: solo se llama con los clips que SALIERON en el video. Si el historial no se pudo leer, no se
    toca (antes se reescribia con lo que hubiera y se perdia)."""
    previos, estado = _leer_historial_lista()
    if estado == "sin_config" or estado == "error":
        return
    sha = None
    try:
        repo = os.environ.get("GITHUB_REPOSITORY", "")
        r = requests.get(f"https://api.github.com/repos/{repo}/contents/historial_clips.json",
                         headers=_gh_headers(), timeout=20)
        if r.status_code == 200:
            sha = r.json().get("sha")
        elif r.status_code != 404:
            print(f"Aviso historial: HTTP {r.status_code}", flush=True)
            return
        vistos = set(previos)
        nuevos = [str(i) for i in sorted(ids_usados_nuevos) if str(i) not in vistos]
        combinados = (previos + nuevos)[-HISTORIAL_MAX:]
        body = {"message": "Actualizar historial de clips",
                "content": base64.b64encode(json.dumps(combinados).encode()).decode()}
        if sha:
            body["sha"] = sha
        w = requests.put(f"https://api.github.com/repos/{repo}/contents/historial_clips.json",
                         headers=_gh_headers(), json=body, timeout=20)
        if w.status_code not in (200, 201):
            print(f"Aviso historial (escritura): HTTP {w.status_code}", flush=True)
    except Exception as e:
        print(f"Aviso historial (escritura): {type(e).__name__}", flush=True)


def validar_video(video_path: str, audio_path: str = None):
    """Controles minimos ANTES de publicar. Lanza RuntimeError si algo esta mal."""
    if not os.path.exists(video_path):
        raise RuntimeError("El video no existe")
    tam = os.path.getsize(video_path)
    if tam < 300_000:
        raise RuntimeError(f"Video demasiado pequeno ({tam} bytes)")
    if tam > 250_000_000:
        raise RuntimeError(f"Video demasiado grande ({tam} bytes)")
    with VideoFileClip(video_path) as v:
        dur = v.duration
        tiene_audio = v.audio is not None
        ancho, alto = v.w, v.h
    if not (8 <= dur <= 70):
        raise RuntimeError(f"Duracion fuera de rango para un Short: {dur:.1f}s")
    if not tiene_audio:
        raise RuntimeError("El video no tiene audio")
    if alto <= ancho:
        raise RuntimeError(f"El video no es vertical: {ancho}x{alto}")
    print(f"Validacion OK: {dur:.1f}s, {ancho}x{alto}, {tam/1e6:.1f} MB", flush=True)
    return dur


_REINTENTABLES = (500, 502, 503, 504)


def _subir_con_reanudacion(request):
    """Envia el archivo por trozos (subida reanudable). Si un trozo falla por un error pasajero se reintenta ESE
    trozo con la misma sesion: no se crea un video nuevo (antes un timeout tras crearse el video provocaba un
    segundo video duplicado al reintentar desde cero)."""
    respuesta, fallos = None, 0
    while respuesta is None:
        try:
            _estado, respuesta = request.next_chunk()
        except HttpError as e:
            if getattr(e.resp, "status", 0) in _REINTENTABLES and fallos < 6:
                fallos += 1
                time.sleep(min(60, 2 ** fallos))
                continue
            raise
        except (ConnectionError, TimeoutError, OSError) as e:
            if fallos < 6:
                fallos += 1
                print(f"[subida] fallo de red ({type(e).__name__}), reintento {fallos}/6", flush=True)
                time.sleep(min(60, 2 ** fallos))
                continue
            raise
    return respuesta


def subir_youtube(video_path, titulo, descripcion, tags, miniatura_path=None,
                  sintetico=False):
    creds = Credentials(
        token=None, refresh_token=YOUTUBE_REFRESH_TOKEN,
        client_id=YOUTUBE_CLIENT_ID, client_secret=YOUTUBE_CLIENT_SECRET,
        token_uri="https://oauth2.googleapis.com/token",
    )
    youtube = build("youtube", "v3", credentials=creds)

    def _body(con_sintetico, con_idioma=True):
        status = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
        if REVISION_HORAS > 0:
            # v1.12: ventana de revision. Sube en privado y YouTube lo publica solo a esa hora (UTC).
            cuando = _utcnow() + datetime.timedelta(hours=REVISION_HORAS)
            status["privacyStatus"] = "private"
            status["publishAt"] = cuando.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        if con_sintetico:
            status["containsSyntheticMedia"] = True  # imagenes de IA realistas
        snippet = {"title": titulo[:100], "description": descripcion[:5000],
                   "tags": tags, "categoryId": "24"}
        if con_idioma:
            # v1.4: declara el idioma del video (ayuda a YouTube y al doblaje automatico).
            snippet["defaultLanguage"] = "en"
            snippet["defaultAudioLanguage"] = "en"
        return {"snippet": snippet, "status": status}

    con_sintetico = bool(sintetico)
    con_idioma = True
    respuesta, ultimo_error = None, None
    for intento in range(4):
        try:
            request = youtube.videos().insert(
                part="snippet,status", body=_body(con_sintetico, con_idioma),
                media_body=MediaFileUpload(video_path, chunksize=8 * 1024 * 1024, resumable=True)
            )
            respuesta = _subir_con_reanudacion(request)
            break
        except Exception as e:
            ultimo_error = e
            texto = str(e)
            print(f"[subida intento {intento+1}] {type(e).__name__}: {texto[:300]}", flush=True)
            # Si la API rechaza el campo de contenido sintetico, reintenta sin el.
            if con_sintetico and "containsSyntheticMedia" in texto:
                con_sintetico = False
                continue
            # Si rechaza los campos de idioma, reintenta sin ellos.
            if con_idioma and ("defaultLanguage" in texto or "defaultAudioLanguage" in texto):
                con_idioma = False
                continue
            # Errores que no se arreglan reintentando (cuota, credenciales).
            if any(k in texto for k in ("quotaExceeded", "invalid_grant", "forbidden", "uploadLimitExceeded")):
                break
            time.sleep(15 * (intento + 1))
    if not respuesta:
        raise RuntimeError(f"La subida a YouTube fallo: {ultimo_error}")

    video_id = respuesta.get("id")
    print("Subido:", video_id, "(privado, se publica solo)" if REVISION_HORAS > 0 else "", flush=True)

    if miniatura_path and video_id:
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(miniatura_path)
            ).execute()
            print("Miniatura personalizada aplicada")
        except Exception as e:
            print(f"Aviso miniatura (no se pudo subir): {e}")

    return video_id


def limpiar_titulo(titulo: str) -> str:
    """Titulo sin numero de episodio, hashtags ni markdown (gastan caracteres y no atraen).
    v1.8: si pasa de 60 caracteres se corta en el ultimo espacio, nunca a mitad de palabra
    (titulo_roto() detecta despues si quedo una frase colgando)."""
    t = re.sub(r"#\w+", "", titulo or "")
    t = re.sub(r"[*_`]+", "", t)
    t = re.sub(r"\s+", " ", t).strip(" \t\"")
    if not t:
        t = "Top 3 Facts That Sound Fake 😱"
    if len(t) > 60:
        corte = t[:60]
        if " " in corte:
            corte = corte.rsplit(" ", 1)[0]
        t = corte.rstrip(" ,;:-")
    return t


def _hashtag_ok(t: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9]{3,22}", t))


def construir_descripcion(contenido: dict, categoria: dict, episodio: int):
    """Descripcion para busqueda y conversion: gancho + titulo + guion (texto
    buscable), pregunta para comentar, razon para seguir y 5 hashtags RELEVANTES
    (YouTube muestra hasta 3 sobre el titulo; mas de ~5 diluye y los que no tienen
    relacion pueden contar como metadatos enganosos)."""
    hook = str(contenido.get("hook", "")).strip()
    if hook and hook[-1] not in ".!?":
        hook += "."
    propios = [str(t).strip().lstrip("#").replace(" ", "") for t in contenido.get("tags", [])]
    propios = [t for t in propios if _hashtag_ok(t) and t.lower() not in ("mindblown", "footballfacts", "facts", "shorts")]
    propios = list(dict.fromkeys(propios))[:3]
    espec = list(categoria.get("tags_extra", []))
    random.shuffle(espec)
    hashtags = [f"#{t}" for t in propios]
    for e in espec:
        if len(hashtags) >= 3:
            break
        if f"#{e}" not in hashtags:
            hashtags.append(f"#{e}")
    hashtags += (["#footballfacts", "#shorts"] if categoria.get("futbol") else ["#mindblown", "#shorts"])
    hashtags = list(dict.fromkeys(hashtags))
    nota = categoria.get("nota", "")
    descripcion = (
        f"{hook} {limpiar_titulo(contenido.get('titulo', ''))}".strip() + "\n\n"
        f"{contenido.get('guion', '')}\n\n"
        "💬 Which number shocked you the most? Fight me in the comments.\n"
        + ("🔔 Subscribe to MindBlown for a new football record, stat or wild story too.\n\n" if categoria.get("futbol") else "🔔 Subscribe to MindBlown: a new world record, wild animal or impossible fact every day.\n\n")
        + (f"{nota}\n\n" if nota else "")
        + " ".join(hashtags)
    )
    return descripcion, hashtags


def construir_tags(contenido: dict, categoria: dict) -> list:
    """Tags de metadatos (no visibles): los del video (sujetos y frases de busqueda)
    primero, luego nicho y base. Hasta 480 caracteres, sin duplicados."""
    base = (["football", "soccer", "footballfacts", "soccerfacts"] if categoria.get("futbol") else []) + ["mindblown", "facts", "shorts", "didyouknow", "mindblowingfacts", "trivia",
            "amazing facts", "fun facts"]
    if "record" in str(contenido.get("guion", "")).lower():  # solo si el video trata de records
        base += ["world records", "guinness world records"]
    propios = [str(t).strip().lstrip("#") for t in contenido.get("tags", []) if str(t).strip()]
    combinados = list(dict.fromkeys(propios + categoria.get("tags_extra", []) + base))
    tags, largo = [], 0
    for t in combinados:
        if largo + len(t) + 1 > 480:
            break
        tags.append(t)
        largo += len(t) + 1
    return tags


# ===== RITMO DE PUBLICACION (v1.7): 3 videos al dia en 3 franjas =====
# Horas de inicio de cada franja, en hora de EE. UU. Este (ET). El video sale ~15-20 min
# despues de empezar la ejecucion. Elegidas con los estudios de 2026 sobre Shorts:
#   11 h -> mañana/mediodia (franja 8 h-mediodia)
#   15 h -> tarde (franja 2-6 PM y viernes 4-7 PM, la mas fuerte en varios estudios)
#   19 h -> noche temprana (franja 6-10 PM entre semana)
# Cambia con HORAS_PUBLICACION_ET="11,15,19". Vacio = sin franjas (solo separacion minima).
HORAS_PUBLICACION_ET = [int(h) for h in os.environ.get("HORAS_PUBLICACION_ET", "12,18").split(",")
                        if h.strip().isdigit()]
# Separacion minima entre dos videos (evita dos seguidos si el cron dispara varias veces).
MIN_HORAS_ENTRE_VIDEOS = float(os.environ.get("MIN_HORAS_ENTRE_VIDEOS", "3"))


def _zona_et():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/New_York")
    except Exception:
        return datetime.timezone(datetime.timedelta(hours=-5))  # respaldo: EST sin horario de verano


def puede_publicar_ahora() -> bool:
    """False si hay que salir sin generar nada. Un video por franja: en cada ejecucion se
    cuentan las franjas ya abiertas hoy (hora ET) y los videos ya subidos hoy; solo se publica
    si hay mas franjas abiertas que videos. Asi funciona con cualquier cron (el video sale en
    la primera ejecucion despues de que abre la franja) y de madrugada no se publica.
    Si no se puede leer el registro, deja pasar (falla abierto)."""
    if os.environ.get("TEMA_MANUAL", "").strip() or os.environ.get("FORZAR_PUBLICACION", "").strip() == "1":
        return True
    utc = datetime.timezone.utc
    et = _zona_et()
    ahora = datetime.datetime.now(utc)
    _leer_registro()
    if _REGISTRO_ERROR:
        # v1.12: antes 'fallaba abierto' y, con GitHub caido, se publicaban videos de mas (sin ritmo ni anti-repeticion).
        print("Aviso: no se pudo leer el registro de GitHub. Se sale sin publicar (se reintenta en la proxima "
              "ejecucion). Usa FORZAR_PUBLICACION=1 para publicar igualmente.", flush=True)
        return False
    ahora_et = ahora.astimezone(et)
    subidas = []
    for d in _leer_registro():
        if str(d.get("tipo", "")).startswith("largo"):  # v1.15.1: las biografias largas comparten registro pero no ocupan franjas de Shorts
            continue
        try:
            subidas.append(datetime.datetime.fromisoformat(str(d.get("fecha"))).replace(tzinfo=utc))
        except Exception:
            continue
    if subidas:
        horas = (ahora - max(subidas)).total_seconds() / 3600
        if horas < MIN_HORAS_ENTRE_VIDEOS:
            print(f"Ritmo: el ultimo video fue hace {horas:.1f} h (minimo {MIN_HORAS_ENTRE_VIDEOS:g} h). "
                  "Se sale sin gastar recursos.", flush=True)
            return False
    if HORAS_PUBLICACION_ET:
        subidas_hoy = sum(1 for t in subidas if t.astimezone(et).date() == ahora_et.date())
        franjas_abiertas = sum(1 for h in HORAS_PUBLICACION_ET if ahora_et.hour >= h)
        if subidas_hoy >= franjas_abiertas:
            print(f"Franjas: son las {ahora_et:%H:%M} ET, franjas abiertas hoy {franjas_abiertas}, "
                  f"videos de hoy {subidas_hoy}. Todavia no toca otro.", flush=True)
            return False
    return True


def elegir_estilo_visual(episodio: int) -> str:
    """v1.9: prueba A/B del montaje. Alterna por PAREJAS de episodios ((episodio // 2) % 2), no por
    episodio par/impar, porque la voz ya alterna hombre/mujer por paridad y asi cada estilo
    tiene la misma mezcla de voces. Devuelve 'v18' (cortes rapidos) o 'v19' (imagen completa)."""
    global CLIP_MIN, CLIP_MAX, IMAGEN_COMPLETA
    if os.environ.get("AB_VISUAL", "1").strip() != "0":
        if (episodio // 2) % 2 == 0:
            IMAGEN_COMPLETA, CLIP_MIN, CLIP_MAX = True, 3.0, 5.0
        else:
            IMAGEN_COMPLETA, CLIP_MIN, CLIP_MAX = False, 1.2, 2.5
    estilo = "v19" if IMAGEN_COMPLETA else "v18"
    META["estilo_visual"] = estilo
    print(f"Estilo visual: {estilo} (clips {CLIP_MIN:g}-{CLIP_MAX:g}s, imagen completa={IMAGEN_COMPLETA})", flush=True)
    return estilo


def _resumen_para_dueno(video_id, titulo, contenido):
    """v1.15: deja en el resumen del workflow (pestana Summary de la ejecucion) el enlace y el comentario sugerido.
    La API no puede fijar comentarios, asi que se pega a mano en 10 segundos: el primer comentario del dueno
    con una pregunta simple multiplica las respuestas en un canal chico."""
    try:
        coment = str(contenido.get("comentario", "")).strip() or \
            "Be honest: which number surprised you most? Tell me in the comments."
        texto = (f"### Nuevo video\n- {titulo}\n- https://youtube.com/shorts/{video_id}\n\n"
                 f"**Comentario para fijar (copia y pega):**\n\n> {coment}\n")
        print(texto, flush=True)
        ruta = os.environ.get("GITHUB_STEP_SUMMARY")
        if ruta:
            with open(ruta, "a", encoding="utf-8") as f:
                f.write(texto)
    except Exception as e:
        print(f"Aviso resumen: {_limpio(e)}", flush=True)


def main():
    print("MindBlown - Pipeline Top 10 Viral Moments")
    if not puede_publicar_ahora():
        return
    episodio = leer_contador()
    print(f"Episodio numero: {episodio}")
    elegir_estilo_visual(episodio)

    contenido, categoria = generar_contenido()
    escenas = contenido.get("escenas", [])
    imagenes_ia = generar_imagenes(escenas, categoria, contenido.get("imagenes_desc"))
    clips_por_escena, pool_generico = descargar_clips(escenas, categoria)
    n_clips = sum(len(c) for c in clips_por_escena) + len(pool_generico)
    print(f"RESUMEN VISUALES: imagenes IA={len(imagenes_ia)} | clips Pexels={n_clips}", flush=True)
    if not imagenes_ia:
        print("ATENCION: 0 imagenes de IA (revisa HF_TOKEN / modelo de Hugging Face).", flush=True)
    if n_clips == 0 and not imagenes_ia:
        raise RuntimeError("Sin clips ni imagenes: no se puede armar el video")
    musica_path = descargar_musica()
    genero = "mujer" if episodio % 2 == 0 else "hombre"  # alterna cada video
    print(f"Voz de este episodio: {genero}")
    META["voz"] = genero
    guion_hablado = contenido["guion"].strip()
    contenido["hook"] = mejorar_gancho(contenido, META.get("tema", ""))
    if not hook_valido(contenido.get("hook", "")):
        print(f"Gancho roto/incompleto ({contenido.get('hook', '')!r}): se usa uno derivado del titulo", flush=True)
        contenido["hook"] = hook_de_respaldo(contenido)
    hook_h = contenido.get("hook", "").strip()
    # El gancho se dice en voz alta en el segundo 0 (antes era 1.8s de silencio).
    if hook_h and not guion_hablado.lower().startswith(hook_h.lower()[:20]):
        guion_hablado = f"{hook_h} {guion_hablado}"
    audio_path = generar_audio(guion_hablado, genero=genero)
    segmentos = obtener_segmentos(audio_path)
    hook_texto = contenido.get("hook", "This sounds fake but it's real.")

    video_path = armar_video(
        clips_por_escena, pool_generico, imagenes_ia,
        audio_path, segmentos, hook_texto, musica_path, categoria,
        proporciones=contenido.get("proporciones"), episodio=episodio,
        etiqueta=texto_etiqueta(contenido)
    )

    miniatura_path = None
    texto_miniatura = contenido.get("miniatura", "")
    base_mini = imagenes_ia[0] if imagenes_ia else None
    if texto_miniatura and not base_mini:
        # Sin imagenes IA (p. ej. HF falla): usar un fotograma del propio video.
        try:
            with VideoFileClip(video_path) as vc:
                vc.save_frame("frame_mini.png", t=min(1.0, vc.duration / 2))
            base_mini = "frame_mini.png"
        except Exception as e:
            print(f"Aviso fotograma miniatura: {e}")
    if texto_miniatura and base_mini:
        miniatura_path = generar_miniatura(
            base_mini, texto_miniatura, categoria["color_sub"]
        )

    titulo = asegurar_emoji_final(limpiar_titulo(contenido.get("titulo", "")), categoria["emoji_titulo"])
    descripcion, hashtags_finales = construir_descripcion(contenido, categoria, episodio)
    tags = construir_tags(contenido, categoria)
    duracion = validar_video(video_path, audio_path)  # si falla, NO se publica
    video_id = subir_youtube(video_path, titulo, descripcion, tags, miniatura_path,
                             sintetico=bool(imagenes_ia))
    actualizar_contador(episodio + 1)
    # v1.12: solo se recuerdan los clips que de verdad salieron en el video (y solo si se publico).
    usados = {_CLIP_IDS[r] for r in _RUTAS_USADAS if r in _CLIP_IDS}
    actualizar_historial_clips(usados, _IDS_PREVIOS)
    registrar_video({
        "episodio": episodio, "fecha": _utcnow().isoformat(timespec="seconds"),
        "video_id": video_id, "titulo": titulo, "duracion_s": round(duracion, 1),
        "imagenes_ia": len(imagenes_ia), "clips": n_clips,
        "palabras": len(contenido["guion"].split()), "hook": contenido.get("hook", ""),
        "clips_usados": len(usados), "revision_horas": REVISION_HORAS, "version": "1.15", **META,
    })
    _resumen_para_dueno(video_id, titulo, contenido)


if __name__ == "__main__":
    main()