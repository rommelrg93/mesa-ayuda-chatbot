# Mesa de ayuda de laboratorios: chatbot inteligente

Prototipo académico (UEES, MINCD 500). La organización, los documentos y los datos son ficticios.

El chatbot responde preguntas frecuentes con su fuente, registra solicitudes en una base de datos y deriva lo que no puede responder. **Gemini clasifica la intención; el código en Python valida y controla la escritura.**

## 1. Probar en tu computadora, sin crear cuentas

```bash
python -m venv .venv
.venv\Scripts\activate          # en Linux o Mac: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q pruebas
streamlit run app.py
```

Sin claves, el chatbot usa reglas y una base SQLite local. Esto sirve para conocerlo; la entrega se hace con Supabase.

## 2. Crear la base en Supabase

1. Crea un proyecto en supabase.com.
2. Abre **SQL Editor**, pega `sql/esquema.sql` y ejecútalo.
3. En la configuración del proyecto, copia la **URL** y una clave **secreta** (`sb_secret_...`), no la pública (`sb_publishable_...`).

## 3. Obtener la clave de Gemini

Crea una clave en aistudio.google.com. En el nivel gratuito, Google puede usar el contenido para mejorar sus productos: escribe solo datos inventados.

## 4. Conectar

Copia `.streamlit/secrets.toml.example` como `.streamlit/secrets.toml` y completa los valores. Reinicia la app. El panel lateral debe mostrar **Supabase** y **Gemini con respaldo de reglas**.

## 5. Publicar

1. Sube el proyecto a GitHub. Comprueba que `secrets.toml` **no** aparezca.
2. En share.streamlit.io crea una app con el repositorio y el archivo `app.py`.
3. En la configuración avanzada, pega el contenido de tu `secrets.toml` en **Secrets**.

## Estructura

| Archivo | Función |
|---|---|
| `app.py` | Interfaz web |
| `nucleo/clasificador.py` | Identifica la intención con Gemini o reglas |
| `nucleo/orquestador.py` | Elige la ruta y reacciona al resultado |
| `nucleo/validacion.py` | Valida los datos |
| `nucleo/base_datos.py` | Inserta y recupera registros |
| `nucleo/conocimiento.py` | Busca en las preguntas frecuentes |
| `conocimiento/` | 4 documentos simulados y 13 preguntas frecuentes |
| `sql/` | Esquema y consultas para las evidencias |
| `docs/` | Arquitectura, prompt, bitácora de pruebas y controles |
