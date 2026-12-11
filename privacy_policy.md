# Política de Privacidad — Qorvo

**Última actualización:** 9 de diciembre de 2026

Qorvo está diseñado con un principio de **privacidad local**:

1. **Almacenamiento local:** Tu historial de conversaciones y los datos de tu cuenta local se guardan únicamente en tu dispositivo. Tu clave o PIN no se guarda en texto plano: solo se almacena un hash irreversible (PBKDF2-SHA256 con sal aleatoria). El historial de conversaciones se guarda en un archivo del almacenamiento privado de la aplicación, sin cifrado adicional.
2. **Sin recopilación en la nube:** Qorvo no vende, alquila ni envía tus conversaciones a servidores del desarrollador ni de terceros, y no usa servicios de IA en la nube.
3. **IA dentro de tu móvil (Android):** Qorvo responde con un modelo de IA (Gemma, de Google) que se ejecuta íntegramente en tu dispositivo. Tus mensajes no salen del teléfono para generar las respuestas y funciona sin conexión una vez descargado el modelo.
4. **Descarga única del modelo:** La primera vez, Qorvo descarga el archivo del modelo desde la dirección que tú indicas en «Modelo local». En esa descarga solo se transmite la petición del archivo (tu dirección IP y los datos técnicos habituales de cualquier descarga) al servidor que lo aloja, bajo su propia política de privacidad; no se envía ninguna conversación. También puedes importar el modelo tú mismo con el selector de archivos del sistema (o copiarlo a la carpeta de la aplicación) y no descargar nada; en ese caso Qorvo solo accede al archivo que elijas. El modelo Gemma está sujeto a los Términos de uso de Gemma de Google.
5. **Motor opcional en tu red:** Si configuras una dirección de motor (por ejemplo, Ollama en tu ordenador o en tu red local), tus mensajes se envían únicamente a esa dirección, y sin cifrado si la dirección usa `http://`. Si configuras una dirección externa a tu red, los mensajes viajarán hasta ese servidor y quedarán sujetos a su propia política de privacidad. Si no usas esta opción, no se envía nada.
6. **Permisos en escritorio:** Abrir aplicaciones o procesar vídeo en segundo plano con ffmpeg solo funciona en ordenadores de escritorio y únicamente cuando activas manualmente «ACCIONES PC» dentro de la aplicación. La edición de vídeo no existe en Android.
7. **Abrir apps y enlaces (Android):** Si escribes una orden como «abre spotify», Qorvo consulta la lista de apps instaladas en tu teléfono, solo en ese momento y solo para encontrar la que pediste, y la abre. Esa lista no se guarda ni se envía a ningún sitio.
8. **Búsquedas web (solo si tú lo pides):** Si escribes una orden como «busca…» o «abre youtube», Qorvo abre tu navegador con esa búsqueda o página. Qorvo no envía nada por sí misma: la consulta la procesa el sitio web que se abre (por ejemplo Google), bajo su propia política de privacidad.
9. **Investigación en internet (siempre con tu permiso):** Si Qorvo no sabe algo, te pide permiso antes de investigarlo. Si aceptas (o si escribes «investiga…»), en segundo plano consulta Wikipedia o, si tú configuras una clave, la búsqueda oficial de Google, y lee el texto de algunas páginas. Se envía a esos servicios únicamente la búsqueda (no tu historial de chats). El resumen lo genera el modelo de IA de tu dispositivo (o el motor opcional que configuraste). Si guardas una clave de API de Google, se almacena en el almacenamiento privado de tu dispositivo, sin cifrado adicional, y solo se usa para esas búsquedas.
10. **Chats:** Cada vez que abres la app empieza un chat nuevo; los anteriores quedan guardados en tu dispositivo y puedes borrarlos desde el menú.
11. **Control total:** Puedes exportar tu conversación desde el menú y eliminar todos tus datos (incluido el modelo descargado) borrando los datos de la aplicación o desinstalándola.

**Contacto de soporte:** qorvoassistence@gmail.com

10. **Descarga de modelos:** los archivos de los modelos se alojan en un repositorio público de GitHub (qorvoassistance/ia-android), bajo la política de privacidad de GitHub. Los modelos Gemma están sujetos a los Términos de uso de Gemma de Google: https://ai.google.dev/gemma/terms
11. **Reportar contenido:** junto a cada respuesta de la IA hay un botón «Reportar contenido». Al pulsarlo se abre tu aplicación de correo con la respuesta y la dirección de soporte; solo se envía si tú pulsas enviar.
