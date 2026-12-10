# Estado de desarrollo de BabyJarvis

## Migración a Ollama local

La rama `feature/local-ollama-runtime` reemplaza el proveedor Gemini por Ollama local.

- Endpoint configurable: `OLLAMA_URL`, predeterminado `http://localhost:11434`.
- Modelo ligero predeterminado: `moondream`; se puede cambiar a `qwen2.5vl:3b` mediante `OLLAMA_MODEL`.
- Cliente HTTP persistente en `ollama_client.py`, usando `/api/chat`, imágenes base64 en `messages[].images`, `stream=false` y `keep_alive=10m`.
- Las capturas se convierten a RGB y JPEG. Moondream usa un máximo de 640 × 360; Qwen2.5-VL 3B usa hasta 960 × 540.
- El prompt visual es compacto para limitar tokens de entrada; la respuesta del agente se limita a 192 tokens.
- El contexto solicitado es configurable con `OLLAMA_NUM_CTX` y usa 2048 por defecto.
- El cliente comprueba `/api/tags` al iniciar y verifica que el modelo exista localmente.
- Los timeouts y errores de conexión/HTTP producen un error claro. No hay fallback a nube ni reintentos automáticos.
- La configuración está en `.env.example`; no hay API Key.
- `requirements.txt` ya no incluye `google-genai`.
- La entrada de voz opcional está separada en `voice_input.py`; `faster-whisper` no se instala ni carga con las dependencias principales.

## Arquitectura que se conserva

1. `jarvis_gui.py`: interfaz Tkinter persistente.
2. `agent_service.py`: trabajador serial, cola, eventos y cancelación.
3. `ollama_agent.py`: conserva el ciclo de decisión, validación de estrategia, ejecución y verificación; el nombre histórico del archivo se mantiene para evitar una refactorización no necesaria.
4. `screen_vision.py`: prompt Markdown, captura, validación JSON y coordenadas normalizadas 0..1000.
5. `cursor_control.py`: acciones nativas de mouse y teclado.
6. La verificación de finalización toma una captura nueva y consulta el mismo modelo local. No se declara éxito sin evidencia.

## Limitaciones conocidas

- La captura GDI, el control de escritorio y las estrategias Win+R/CMD/PowerShell siguen siendo específicos de Windows.
- La integración de voz está preparada como módulo opcional, pero no está conectada a la GUI ni al bucle de tareas.
- La disponibilidad y el rendimiento dependen del modelo descargado y de la memoria RAM. Moondream es la opción predeterminada más ligera; Qwen2.5-VL 3B puede requerir más recursos.
- No se ha probado todavía una ejecución real contra el Ollama de la notebook ni el control físico de aplicaciones.

## Verificación pendiente

Ejecutar localmente:

```powershell
ollama pull moondream
ollama list
python -m pip install -r requirements.txt
python -m pytest tests -q
```

Después iniciar `python .\jarvis_gui.py` y realizar una prueba inocua con una ventana no sensible. Las pruebas unitarias y la compilación no sustituyen esa prueba integrada.
