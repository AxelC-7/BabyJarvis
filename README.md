# BabyJarvis

Asistente visual de escritorio que analiza capturas y controla el equipo mediante un modelo de visión ejecutado localmente con Ollama. Las imágenes y los prompts se envían únicamente a `http://localhost:11434`; no se requiere API Key ni servicio de IA en la nube.

## Requisitos

- Windows 10 u 11.
- Python 3.11 de 64 bits.
- Ollama instalado y ejecutándose localmente.
- Un modelo de visión descargado en Ollama.

## Modelo recomendado para equipos modestos

El valor predeterminado es `moondream`, elegido por su tamaño reducido. Para probar una alternativa con mayor capacidad visual, puedes usar `qwen2.5vl:3b`, que necesita más memoria.

Descarga el modelo elegido desde PowerShell:

```powershell
ollama pull moondream
# Alternativa:
ollama pull qwen2.5vl:3b
```

Ollama debe permanecer ejecutándose. Su API local escucha normalmente en `http://localhost:11434`.

## Instalación

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si PowerShell impide activar el entorno virtual, usa directamente `.venv\Scripts\python.exe`.

## Configuración local

Edita `.env`:

```dotenv
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=moondream
OLLAMA_KEEP_ALIVE=10m
OLLAMA_TIMEOUT_SECONDS=90
OLLAMA_NUM_CTX=2048
MAX_TASK_DURATION_SECONDS=240
MAX_SCREEN_ACTIONS=8
```

Puedes cambiar `OLLAMA_MODEL` por `qwen2.5vl:3b` si ya lo descargaste. También puedes cambiar el modelo predeterminado en `ollama_client.py`, en la constante `DEFAULT_MODEL`.

- `OLLAMA_KEEP_ALIVE=10m` mantiene el modelo cargado durante diez minutos después de una solicitud.
- `OLLAMA_TIMEOUT_SECONDS` limita el tiempo de espera de cada llamada.
- `OLLAMA_NUM_CTX=2048` define el contexto solicitado a Ollama; puede ajustarse según el modelo y la memoria disponible.
- `MAX_TASK_DURATION_SECONDS` limita la duración total de una tarea.

BabyJarvis consulta `/api/tags` al iniciar para comprobar que Ollama responde y que el modelo configurado está instalado. Si el servicio está apagado o falta el modelo, muestra un error concreto y no inicia tareas.

## Capturas ligeras

Antes de enviarla a Ollama, la captura se convierte a RGB, se reduce proporcionalmente y se comprime como JPEG. Moondream usa como máximo 640 × 360 para reducir el consumo de contexto; `qwen2.5vl:3b` usa hasta 960 × 540. La imagen se envía en `messages[0].images` a `/api/chat`. Se conserva la proporción original y las coordenadas normalizadas siguen correspondiendo a la captura completa. El prompt visual se mantiene compacto y la respuesta tiene un máximo de 192 tokens.

El cliente HTTP se reutiliza y envía `keep_alive` en cada solicitud para evitar descargar/cargar el modelo en cada ronda. Las respuestas se solicitan en JSON.

## Inicio

```powershell
python .\jarvis_gui.py
```

La GUI conserva el ciclo de tareas serial, captura coordinada, historial, pausa y parada de emergencia. Las acciones siguen pasando por el mismo validador de JSON, validación de coordenadas normalizadas, límites de acciones y verificación visual independiente antes de declarar una tarea completada.

## Voz opcional

La entrada de voz no se carga en el bucle principal. Si quieres habilitarla más adelante:

```powershell
python -m pip install -r requirements-voice.txt
```

El módulo `voice_input.py` carga `faster-whisper` de forma diferida y permite `tiny` o `base`, CPU e `int8`. No se inicializa ningún modelo de voz hasta llamar explícitamente a `transcribe_file()`.

## Pruebas

```powershell
python -m pytest tests -q

Get-ChildItem -Recurse -Filter *.py |
  Where-Object {
    $_.FullName -notmatch '\\(recovery|\.venv|venv|__pycache__)\\'
  } |
  ForEach-Object { python -m py_compile $_.FullName }
```

## Privacidad y seguridad

- El análisis visual es local si Ollama está configurado en localhost. No se transmiten capturas a Gemini ni a otro servicio remoto.
- Las capturas de depuración se guardan en `debug_captures/`; pueden contener información privada y no deben publicarse.
- Los registros evitan guardar el contenido de los textos escritos, pero revisa logs y capturas antes de compartirlos.
- La automatización puede hacer clic, escribir y pulsar teclas. No la uses para operaciones financieras, destructivas, irreversibles o sensibles.
- La parada de emergencia solicita la cancelación y descarta las tareas pendientes; no revierte una acción que ya se haya ejecutado.

## Limitaciones

La captura GDI, la geometría y el control nativo del escritorio siguen siendo específicos de Windows. La abstracción multiplataforma para Linux todavía no está implementada. La calidad de reconocimiento depende del modelo local, de la RAM disponible y del rendimiento de la notebook.
