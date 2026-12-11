# Publicar Qorvo en Google Play — lista de pasos

Estado: el código está sin probar en un móvil real. Haz primero una compilación de prueba
(`buildozer android debug`) y pruébala antes de subir nada.

## 1. Antes de compilar
- [x] (HECHO: modelos en la release v1 de qorvoassistance/ia-android) `catalogo_modelos.json` apuntaba a los archivos oficiales de Google, que son «gated» (piden
      iniciar sesión): ahí Descargar falla con un aviso y solo sirve Importar archivo. Antes de publicar,
      sube los modelos a TU repositorio público (aceptando la licencia) y cambia las `url`.
- [ ] Aceptas tú la licencia Gemma al descargar los modelos oficiales y los alojas respetando sus
      términos (hay que trasladar los Términos de uso de Gemma a quien los reciba). Revisa
      https://ai.google.dev/gemma/terms
- [x] Correo real puesto en `privacy_policy.md`.
- [ ] Sube la política de privacidad a una URL pública (por ejemplo GitHub Pages). Play pide una URL.

## 2. Compilar y firmar
1. Crea la clave de firma (guárdala y haz copia; si la pierdes no podrás actualizar la app):
   `keytool -genkey -v -keystore qorvo.keystore -alias qorvo -keyalg RSA -keysize 2048 -validity 10000`
2. Exporta las variables que usa python-for-android:
   `P4A_RELEASE_KEYSTORE`, `P4A_RELEASE_KEYALIAS`, `P4A_RELEASE_KEYSTORE_PASSWD`,
   `P4A_RELEASE_KEYALIAS_PASSWD`
3. `buildozer android release` → genera el `.aab` en `bin/`.

## 3. Cosas de Play que conviene comprobar en tu fecha
- Nivel de API objetivo mínimo exigido (el spec usa 35).
- Tamaño de página de 16 KB para las librerías nativas en apps nuevas: verifica que tu versión de
  python-for-android y MediaPipe lo cumplen; si Play rechaza el `.aab`, el aviso lo dirá.
- Cuentas personales nuevas: Play puede exigir una prueba cerrada con un número mínimo de testers
  durante varios días antes de la publicación en producción.
- Política de contenido generado por IA: las apps con IA generativa deben ofrecer una forma de
  reportar contenido ofensivo desde la propia app. Qorvo ya tiene el botón «Reportar contenido» (abre un correo a soporte).
- Visibilidad de paquetes: la app declara un `<queries>` para abrir apps por nombre. Explícalo en
  el formulario como función principal ("abrir apps por orden del usuario").
- Formulario de seguridad de datos: Qorvo no recopila datos en servidores propios. Declara la
  descarga del modelo, la investigación web opcional y el almacenamiento local.
- Cuestionario de clasificación de contenido y ficha de la tienda: icono 512x512, imagen
  destacada 1024x500 y capturas de pantalla.

## 4. Subir
Play Console → Crear app → Pruebas internas → subir el `.aab` → completar fichas → Producción.
