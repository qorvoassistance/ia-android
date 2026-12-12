"""Motor de IA local de Qorvo para Android (sin nube, sin PC).

- MotorLocal: carga un modelo Gemma (.task / .litertlm) dentro del propio móvil mediante
  MediaPipe LLM Inference (se llama desde Python con pyjnius).
- descargar_modelo: descarga única, reanudable, del archivo del modelo (HTTPS).
- abrir_url: urlopen con certificados de certifi (en el APK, sin esto HTTPS falla).

Este módulo no importa Kivy, así que se puede probar en un ordenador con un backend simulado.
"""
import hashlib
import os
import re
import ssl
import threading
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; Qorvo/1.0)"
EXTENSIONES_MODELO = (".task", ".litertlm")


class ErrorModelo(Exception):
    """Error mostrable al usuario (mensaje ya en español)."""


def es_android() -> bool:
    return "ANDROID_ARGUMENT" in os.environ


# ---------------------------------------------------------------- HTTPS con certifi
_CTX = None


def contexto_ssl() -> ssl.SSLContext:
    global _CTX
    if _CTX is None:
        try:
            import certifi

            _CTX = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            _CTX = ssl.create_default_context()
    return _CTX


def abrir_url(req, timeout=10):
    """Como urllib.request.urlopen, pero verificando HTTPS con los certificados de certifi."""
    return urllib.request.urlopen(req, timeout=timeout, context=contexto_ssl())


# ---------------------------------------------------------------- Prompt estilo Gemma
def _fusionar_turnos(mensajes: list) -> tuple:
    sistema = ""
    turnos = []
    for m in mensajes:
        rol = m.get("role")
        txt = str(m.get("content", "")).strip()
        if not txt:
            continue
        if rol == "system":
            sistema = txt
            continue
        rol = "user" if rol == "user" else "model"
        if turnos and turnos[-1][0] == rol:
            turnos[-1] = (rol, turnos[-1][1] + "\n" + txt)
        else:
            turnos.append((rol, txt))
    while turnos and turnos[0][0] == "model":  # Gemma espera empezar por el usuario
        turnos.pop(0)
    return sistema, turnos


def formatear_gemma(mensajes: list, presupuesto_chars: int = 2000) -> str:
    """Convierte el historial al formato de turnos de Gemma, recortado para caber en el contexto.

    Gemma no tiene rol «system»: las instrucciones se anteponen al primer turno del usuario.
    Si hay que recortar, se descartan los turnos más antiguos y, si el último sigue siendo
    demasiado largo, se corta su final.
    """
    sistema, turnos = _fusionar_turnos(mensajes)
    if not turnos:
        turnos = [("user", "Hola")]
    reserva = len(sistema) + 40
    disponible = max(presupuesto_chars - reserva, 200)

    elegidos = []
    usado = 0
    for rol, txt in reversed(turnos):
        if not elegidos:  # el último turno siempre entra, aunque haya que cortarlo
            txt = txt[:disponible]
        elif usado + len(txt) > disponible:
            break
        elegidos.append((rol, txt))
        usado += len(txt)
    elegidos.reverse()
    while elegidos and elegidos[0][0] == "model":
        elegidos.pop(0)

    partes = []
    for i, (rol, txt) in enumerate(elegidos):
        if i == 0 and sistema:
            txt = f"{sistema}\n\n{txt}"
        partes.append(f"<start_of_turn>{rol}\n{txt}<end_of_turn>\n")
    partes.append("<start_of_turn>model\n")
    return "".join(partes)


def prompt_plano(mensajes: list, presupuesto_chars: int = 2000) -> str:
    """Texto sin marcas de turno (por si el modelo ya aplica su propia plantilla)."""
    sistema, turnos = _fusionar_turnos(mensajes)
    ultimo = turnos[-1][1] if turnos else "Hola"
    texto = f"{sistema}\n\n{ultimo}" if sistema else ultimo
    return texto[-max(presupuesto_chars, 200):]


def limpiar_salida(texto: str) -> str:
    texto = re.sub(r"<end_of_turn>.*", "", str(texto or ""), flags=re.S)
    texto = texto.replace("<start_of_turn>model", "").replace("<bos>", "")
    return texto.strip()


# ---------------------------------------------------------------- Backend MediaPipe (Android)
_PAQUETE_LLM = "com.google.mediapipe.tasks.genai.llminference."
_CLASES_JAVA_NECESARIAS = (
    _PAQUETE_LLM + "LlmInference",
    _PAQUETE_LLM + "LlmInference$LlmInferenceOptions",
    _PAQUETE_LLM + "LlmInference$LlmInferenceOptions$Builder",
)
FALLO_PRECARGA = ""


def precargar_clases_java() -> str:
    """Carga las clases de MediaPipe. DEBE llamarse desde el hilo principal de la app.

    Los hilos de Python no ven las clases del APK (ClassNotFoundException); si ya se
    cargaron en el hilo principal, pyjnius las reutiliza desde cualquier hilo.
    Devuelve un texto con los fallos ("" si todo fue bien).
    """
    global FALLO_PRECARGA
    if not es_android():
        return ""
    fallos = []
    try:
        from jnius import autoclass

        for nombre in _CLASES_JAVA_NECESARIAS:
            try:
                autoclass(nombre)
            except Exception as err:
                fallos.append(f"{nombre.rsplit('.', 1)[-1]}: {str(err)[:120]}")
    except Exception as err:
        fallos.append(str(err)[:120])
    FALLO_PRECARGA = "; ".join(fallos)
    return FALLO_PRECARGA


# ---------------------------------------------------------------- Backend MediaPipe (Android)
class _BackendMediaPipe:
    """Envuelve com.google.mediapipe.tasks.genai.llminference.LlmInference con pyjnius."""

    def __init__(self, ruta: str, max_tokens: int):
        from jnius import autoclass  # solo existe dentro del APK

        actividad = autoclass("org.kivy.android.PythonActivity").mActivity
        LlmInference = autoclass(_PAQUETE_LLM + "LlmInference")
        Opciones = autoclass(_PAQUETE_LLM + "LlmInference$LlmInferenceOptions")
        opciones = Opciones.builder().setModelPath(ruta).setMaxTokens(int(max_tokens)).build()
        self._llm = LlmInference.createFromOptions(actividad, opciones)

    def generar(self, prompt: str) -> str:
        return str(self._llm.generateResponse(prompt))

    def cerrar(self):
        try:
            self._llm.close()
        except Exception:
            pass


def _crear_backend_mediapipe(ruta: str, max_tokens: int):
    try:
        return _BackendMediaPipe(ruta, max_tokens)
    except Exception as err:
        if FALLO_PRECARGA:
            raise RuntimeError(f"{err} | precarga: {FALLO_PRECARGA}") from err
        raise


# ---------------------------------------------------------------- Motor local
class MotorLocal:
    """Gestiona el modelo en el móvil: búsqueda de archivos, carga perezosa y generación."""

    def __init__(self, carpeta_modelos: str, carpetas_extra=(), crear_backend=_crear_backend_mediapipe):
        self.carpeta = carpeta_modelos
        self.extra = [c for c in carpetas_extra if c]
        self._crear_backend = crear_backend
        self._backend = None
        self._ruta = ""
        self._lock_carga = threading.Lock()
        self._lock_gen = threading.Lock()
        self.estado = "sin_modelo"  # sin_modelo | listo_sin_cargar | cargando | listo | error
        self.detalle = ""
        self.max_tokens = 1024
        self.presupuesto = 2000
        os.makedirs(self.carpeta, exist_ok=True)
        self.buscar()

    # -- archivos
    def modelos_disponibles(self) -> list:
        encontrados = []
        for carpeta in [self.carpeta] + self.extra:
            try:
                for nombre in sorted(os.listdir(carpeta)):
                    ruta = os.path.join(carpeta, nombre)
                    if nombre.lower().endswith(EXTENSIONES_MODELO) and os.path.isfile(ruta):
                        encontrados.append(ruta)
            except OSError:
                continue
        return encontrados

    def buscar(self, preferido: str = "") -> bool:
        """Elige el modelo preferido si existe; si no, el primero que haya."""
        disponibles = self.modelos_disponibles()
        if preferido and os.path.isfile(preferido):
            elegido = preferido
        elif disponibles:
            elegido = disponibles[0]
        else:
            elegido = ""
        if elegido != self._ruta:
            self._descargar_backend()
        self._ruta = elegido
        if not elegido:
            self.estado, self.detalle = "sin_modelo", "Falta descargar el modelo de IA"
            return False
        nombre = os.path.basename(elegido).lower()
        if "ekv4096" in nombre:  # versión con contexto largo
            self.max_tokens, self.presupuesto = 3072, 7000
        else:
            self.max_tokens, self.presupuesto = 1024, 2000
        if self._backend is None and self.estado != "cargando":
            self.estado, self.detalle = "listo_sin_cargar", os.path.basename(elegido)
        return True

    @property
    def ruta(self) -> str:
        return self._ruta

    def disponible(self) -> bool:
        return bool(self._ruta)

    def texto_estado(self) -> str:
        return {
            "sin_modelo": "Sin modelo de IA",
            "listo_sin_cargar": "Modelo local listo",
            "cargando": "Cargando modelo…",
            "listo": "Modelo local activo",
            "error": "Error del modelo",
        }.get(self.estado, "Modelo local")

    # -- carga / generación
    def _asegurar_cargado(self):
        if self._backend is not None:
            return
        with self._lock_carga:
            if self._backend is not None:
                return
            if not self._ruta:
                raise ErrorModelo("No hay ningún modelo de IA en el móvil.")
            self.estado, self.detalle = "cargando", os.path.basename(self._ruta)
            try:
                self._backend = self._crear_backend(self._ruta, self.max_tokens)
            except Exception as err:
                self.estado = "error"
                self.detalle = str(err)
                raise ErrorModelo(f"No pude cargar el modelo: {err}") from err
            self.estado = "listo"

    def precargar(self):
        """Carga el modelo en un hilo para que la primera respuesta no espere."""
        if not self._ruta or self._backend is not None:
            return

        def _run():
            try:
                self._asegurar_cargado()
            except ErrorModelo:
                pass

        threading.Thread(target=_run, daemon=True).start()

    def generar(self, mensajes: list) -> str:
        with self._lock_gen:  # el modelo atiende una petición a la vez
            self._asegurar_cargado()
            candidatos = [
                formatear_gemma(mensajes, self.presupuesto),
                prompt_plano(mensajes, self.presupuesto),
            ]
            crudos = []
            for prompt in candidatos:
                try:
                    salida = self._backend.generar(prompt)
                except Exception as err:
                    raise ErrorModelo(f"El modelo falló al responder: {err}") from err
                limpio = limpiar_salida(salida)
                if limpio:
                    return limpio
                crudos.append(repr(str(salida))[:50])
            raise ErrorModelo(
                "El modelo devolvió una respuesta vacía "
                f"(salida cruda: {' | '.join(crudos)}; {os.path.basename(self._ruta)}; "
                f"tokens máx {self.max_tokens})."
            )

    def ocupado(self) -> bool:
        """True mientras el modelo está generando una respuesta."""
        return self._lock_gen.locked()

    def eliminar(self, ruta: str):
        """Borra un modelo del disco; si era el activo, lo descarga de memoria primero."""
        with self._lock_gen:
            if ruta == self._ruta:
                self._descargar_backend()
                self._ruta = ""
            borrar_modelo(ruta)
        self.buscar()

    def _descargar_backend(self):
        if self._backend is not None:
            try:
                self._backend.cerrar()
            except Exception:
                pass
            self._backend = None

    def cerrar(self):
        # Si hay una respuesta en curso no se espera más de 2 s (la app se está cerrando)
        if not self._lock_gen.acquire(timeout=2):
            return
        try:
            self._descargar_backend()
            if self._ruta:
                self.estado, self.detalle = "listo_sin_cargar", os.path.basename(self._ruta)
        finally:
            self._lock_gen.release()


_MOTOR = None


def registrar_motor(motor):
    global _MOTOR
    _MOTOR = motor


def motor_actual():
    return _MOTOR


# ---------------------------------------------------------------- Descarga del modelo
def nombre_desde_url(url: str) -> str:
    ruta = urllib.parse.urlparse(url).path
    nombre = os.path.basename(ruta)
    return re.sub(r"[^A-Za-z0-9._-]", "_", nombre)


def _sha256_de(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def descargar_modelo(url, destino, on_progreso=None, cancelar=None, sha256=""):
    """Descarga `url` en `destino` (HTTPS). Reanuda con Range si queda un .part de antes.

    on_progreso(hecho_bytes, total_bytes_o_0). `cancelar` es un threading.Event.
    Lanza ErrorModelo con mensaje legible.
    """
    url = (url or "").strip()
    if not url.lower().startswith("https://"):
        raise ErrorModelo("La dirección del modelo debe empezar por https://")
    if not nombre_desde_url(url).lower().endswith(EXTENSIONES_MODELO):
        raise ErrorModelo("La dirección debe apuntar a un archivo .task o .litertlm")

    os.makedirs(os.path.dirname(destino), exist_ok=True)
    parcial = destino + ".part"

    for intento in range(2):
        ya = os.path.getsize(parcial) if os.path.exists(parcial) else 0
        cabeceras = {"User-Agent": UA}
        if ya:
            cabeceras["Range"] = f"bytes={ya}-"
        try:
            resp = abrir_url(urllib.request.Request(url, headers=cabeceras), timeout=30)
            break
        except urllib.error.HTTPError as err:
            if err.code == 416 and ya and intento == 0:  # el .part no cuadra: empezar de cero
                os.remove(parcial)
                continue
            if err.code in (401, 403):
                raise ErrorModelo(
                    "El servidor pide iniciar sesión o aceptar una licencia. "
                    "Usa una dirección pública y directa del archivo."
                ) from err
            raise ErrorModelo(f"El servidor respondió con error {err.code}.") from err
        except (urllib.error.URLError, OSError, ValueError) as err:
            raise ErrorModelo(f"No pude conectar para descargar el modelo ({err}).") from err

    with resp:
        if "text/html" in resp.headers.get("Content-Type", ""):
            raise ErrorModelo("La dirección devuelve una página web, no el archivo del modelo.")
        estado = getattr(resp, "status", 200)
        if ya and estado != 206:  # el servidor ignoró Range: reiniciar
            ya = 0
        rango = resp.headers.get("Content-Range", "")
        m = re.search(r"/(\d+)\s*$", rango)
        if m:
            total = int(m.group(1))
        else:
            largo = int(resp.headers.get("Content-Length") or 0)
            total = ya + largo if largo else 0

        hecho = ya
        try:
            with open(parcial, "ab" if ya else "wb") as f:
                while True:
                    if cancelar is not None and cancelar.is_set():
                        raise ErrorModelo("Descarga cancelada (se puede reanudar).")
                    bloque = resp.read(256 * 1024)
                    if not bloque:
                        break
                    f.write(bloque)
                    hecho += len(bloque)
                    if on_progreso:
                        on_progreso(hecho, total)
        except ErrorModelo:
            raise
        except (urllib.error.URLError, OSError, TimeoutError) as err:
            raise ErrorModelo(
                f"Conexión interrumpida ({err}). Pulsa Descargar otra vez para reanudar."
            ) from err

    if total and hecho != total:
        raise ErrorModelo("La descarga quedó incompleta. Pulsa Descargar otra vez para reanudar.")
    if hecho < 1_000_000:
        os.remove(parcial)
        raise ErrorModelo("El archivo descargado es demasiado pequeño para ser un modelo.")
    if sha256 and _sha256_de(parcial).lower() != sha256.strip().lower():
        os.remove(parcial)
        raise ErrorModelo("La huella SHA-256 no coincide: el archivo está dañado o no es el esperado.")
    os.replace(parcial, destino)
    return destino


# ---------------------------------------------------------------- Catálogo de modelos
def url_configurada(url: str) -> bool:
    """False si la dirección sigue siendo el marcador de ejemplo del catálogo."""
    u = (url or "").strip()
    return u.lower().startswith("https://") and "TU_USUARIO" not in u and "TU_REPO" not in u


def cargar_catalogo(ruta_json: str) -> list:
    """Lee catalogo_modelos.json. Devuelve [] si falta o está mal formado (la app sigue funcionando)."""
    import json

    try:
        with open(ruta_json, "r", encoding="utf-8") as f:
            modelos = json.load(f).get("modelos", [])
    except (OSError, ValueError):
        return []
    validos = []
    for m in modelos:
        if not isinstance(m, dict) or not m.get("nombre") or not m.get("archivo"):
            continue
        archivo = re.sub(r"[^A-Za-z0-9._-]", "_", str(m["archivo"]))
        if not archivo.lower().endswith(EXTENSIONES_MODELO):
            continue
        validos.append(
            {
                "id": str(m.get("id") or archivo),
                "nombre": str(m["nombre"]),
                "descripcion": str(m.get("descripcion", "")),
                "archivo": archivo,
                "tamano_mb": int(m.get("tamano_mb") or 0),
                "ram_gb": float(m.get("ram_gb") or 0),
                "url": str(m.get("url", "")),
            }
        )
    return validos


def borrar_modelo(ruta: str) -> bool:
    """Borra un modelo (y su descarga parcial si la hay). True si se borró algo."""
    borrado = False
    for r in (ruta, ruta + ".part"):
        try:
            os.remove(r)
            borrado = True
        except OSError:
            pass
    return borrado
