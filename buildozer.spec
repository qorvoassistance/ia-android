[app]
title = Qorvo
package.name = qorvoapp
package.domain = io.github.qorvoapp
source.dir = .
source.include_exts = py,png,jpg,json,md
source.exclude_dirs = .buildozer,bin,__pycache__,.git,java,tests
version = 1.1.0
# pyjnius: llamar a MediaPipe y al sistema Android desde Python
# openssl + certifi: HTTPS (Wikipedia, descarga del modelo) dentro del APK
requirements = python3==3.11.9,hostpython3==3.11.9,kivy==2.3.1,pyjnius,openssl,certifi
orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/assets/logo.png
presplash.filename = %(source.dir)s/assets/wallpaper.png
presplash.color = #0A121C

# INTERNET: descargar el modelo una vez, investigar con tu permiso y Ollama opcional en tu red
android.permissions = INTERNET
# Google Play exige un target reciente; 35 es compatible con python-for-android actual.
# Comprueba en la Play Console el nivel mínimo que piden en tu fecha de publicación.
android.api = 35
android.minapi = 24
# Solo 64 bits: las librerías nativas de MediaPipe LLM Inference son arm64-v8a
android.archs = arm64-v8a
android.accept_sdk_license = True

# ---- Modelo de IA dentro del móvil (MediaPipe LLM Inference) ----
android.gradle_dependencies = com.google.mediapipe:tasks-genai:0.10.27
android.enable_androidx = True
android.add_compile_options = "sourceCompatibility = 1.8", "targetCompatibility = 1.8"
# Atributos del <application>: HTTP a Ollama en red local y más memoria para el modelo
android.extra_manifest_application_arguments = ./android/extra_manifest_application_arguments.xml
# <queries>: necesario en Android 11+ para ver las apps instaladas y poder abrirlas por nombre
android.extra_manifest_xml = ./android/extra_manifest.xml

# Para probar en tu móvil usa: buildozer android debug  (genera .apk)
# Para Google Play usa:        buildozer android release (genera .aab, hay que firmarlo)
android.release_artifact = aab

[buildozer]
log_level = 2
warn_on_root = 1
