"""Acciones específicas de Android: abrir apps instaladas y abrir enlaces (vía pyjnius)."""
import unicodedata


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFD", str(s).lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn").strip()


def _actividad():
    from jnius import autoclass

    return autoclass("org.kivy.android.PythonActivity").mActivity


def listar_apps() -> list:
    """Devuelve [(etiqueta, paquete)] de las apps con icono de lanzador.

    Necesita el bloque <queries> del manifiesto (ver android/extra_manifest.xml) en Android 11+.
    """
    from jnius import autoclass

    Intent = autoclass("android.content.Intent")
    actividad = _actividad()
    pm = actividad.getPackageManager()
    intent = Intent(Intent.ACTION_MAIN)
    intent.addCategory(Intent.CATEGORY_LAUNCHER)
    lista = pm.queryIntentActivities(intent, 0)
    apps = []
    for i in range(lista.size()):
        info = lista.get(i)
        apps.append((str(info.loadLabel(pm).toString()), str(info.activityInfo.packageName)))
    return apps


def elegir_app(nombre: str, apps: list):
    """Busca por etiqueta (exacta > empieza por > contiene) y luego por nombre de paquete."""
    n = _norm(nombre)
    if not n:
        return None
    for nivel in (
        lambda et, pk: _norm(et) == n,
        lambda et, pk: _norm(et).startswith(n),
        lambda et, pk: n in _norm(et),
        lambda et, pk: n.replace(" ", "") in pk.lower(),
    ):
        for etiqueta, paquete in apps:
            if nivel(etiqueta, paquete):
                return etiqueta, paquete
    return None


def abrir_app_por_nombre(nombre: str) -> tuple:
    """Lanza una app instalada. Devuelve (ok, mensaje)."""
    try:
        apps = listar_apps()
        elegida = elegir_app(nombre, apps)
        if not elegida:
            return False, f"No encontré ninguna app instalada llamada «{nombre}»."
        etiqueta, paquete = elegida
        actividad = _actividad()
        intento = actividad.getPackageManager().getLaunchIntentForPackage(paquete)
        if intento is None:
            return False, f"«{etiqueta}» no se puede abrir directamente."
        actividad.startActivity(intento)
        return True, f"Abriendo «{etiqueta}»."
    except Exception as err:
        return False, f"No se pudo abrir «{nombre}»: {err}"


def abrir_enlace(url: str) -> bool:
    """Abre una URL con el navegador del sistema. False si falla."""
    try:
        from jnius import autoclass

        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        _actividad().startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        return True
    except Exception:
        return False


def carpeta_externa_app() -> str:
    """Carpeta propia de la app en almacenamiento externo (se puede llenar con adb push o el
    explorador de archivos, sin pedir permisos). '' si no está disponible."""
    try:
        d = _actividad().getExternalFilesDir(None)
        return str(d.getAbsolutePath()) if d is not None else ""
    except Exception:
        return ""


# ---------------------------------------------------------------- RAM y selector de archivos
def ram_total_gb() -> float:
    """RAM total del móvil en GB (0 si no se puede saber)."""
    try:
        from jnius import autoclass

        Context = autoclass("android.content.Context")
        Info = autoclass("android.app.ActivityManager$MemoryInfo")
        actividad = _actividad()
        gestor = actividad.getSystemService(Context.ACTIVITY_SERVICE)
        info = Info()
        gestor.getMemoryInfo(info)
        return round(info.totalMem / (1024 ** 3), 1)
    except Exception:
        return 0.0


_REQ_ARCHIVO = 4242


def elegir_archivo(callback):
    """Abre el selector de archivos del sistema (Descargas, Drive, etc.).

    callback(uri_o_None) se llama cuando el usuario elige o cancela. No hace falta ningún permiso:
    el sistema da acceso temporal solo al archivo elegido.
    """
    from android import activity
    from jnius import autoclass

    Intent = autoclass("android.content.Intent")

    def _resultado(codigo, resultado, datos):
        if codigo != _REQ_ARCHIVO:
            return
        activity.unbind(on_activity_result=_resultado)
        RESULT_OK = -1
        uri = datos.getData() if (resultado == RESULT_OK and datos is not None) else None
        callback(uri)

    activity.bind(on_activity_result=_resultado)
    intento = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intento.addCategory(Intent.CATEGORY_OPENABLE)
    intento.setType("*/*")  # los .task no tienen tipo MIME propio
    _actividad().startActivityForResult(intento, _REQ_ARCHIVO)


def info_uri(uri) -> tuple:
    """(nombre, tamaño_en_bytes) de un archivo elegido con el selector."""
    nombre, tam = "", 0
    cursor = None
    try:
        cursor = _actividad().getContentResolver().query(uri, None, None, None, None)
        if cursor is not None and cursor.moveToFirst():
            i_nombre = cursor.getColumnIndex("_display_name")
            i_tam = cursor.getColumnIndex("_size")
            if i_nombre >= 0:
                nombre = str(cursor.getString(i_nombre))
            if i_tam >= 0 and not cursor.isNull(i_tam):
                tam = int(cursor.getLong(i_tam))
    except Exception:
        pass
    finally:
        if cursor is not None:
            cursor.close()
    return nombre, tam


def copiar_uri(uri, destino: str):
    """Copia el archivo elegido a `destino` con las clases de Java (rápido, sin pasar por Python).

    Lanza una excepción si falla. Escribe en destino + '.part' y renombra al terminar.
    """
    import os

    from jnius import autoclass

    parcial = destino + ".part"
    entrada = _actividad().getContentResolver().openInputStream(uri)
    if entrada is None:
        raise OSError("No se pudo abrir el archivo elegido.")
    try:
        salida = autoclass("java.io.FileOutputStream")(parcial)
        try:
            try:
                autoclass("android.os.FileUtils").copy(entrada, salida)  # Android 10+
            except Exception:
                autoclass("java.nio.file.Files").copy(  # Android 8+
                    entrada,
                    autoclass("java.nio.file.Paths").get(parcial, []),
                    [autoclass("java.nio.file.StandardCopyOption").REPLACE_EXISTING],
                )
        finally:
            salida.close()
    finally:
        entrada.close()
    os.replace(parcial, destino)
