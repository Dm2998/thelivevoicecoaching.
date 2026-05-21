# SpeakFlow AI / English Voice Coach

Realtime English conversation coach with Flask-Sock WebSockets, vanilla JavaScript, OpenAI Realtime speech-to-speech, Supabase storage, and optional MQTT events.

## Run backend

```bash
cd english-voice-coach-full/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python app.py
```

Edit `backend/.env` and add `OPENAI_API_KEY`.

## Run frontend

```bash
cd ../frontend
python -m http.server 3000
```

Open:

```text
http://localhost:3000
```

## Supabase

Run `supabase/schema.sql` in the Supabase SQL editor.

Then set in `backend/.env`:

```text
ENABLE_SUPABASE=true
SUPABASE_URL=...
SUPABASE_SERVICE_ROLE_KEY=...
```

## MQTT optional

Set:

```text
ENABLE_MQTT=true
MQTT_HOST=localhost
MQTT_PORT=1883
```

MQTT is only used for app events, not microphone audio.

## Production example

```bash
cd backend
gunicorn -k gevent -w 1 app:app --bind 0.0.0.0:8000
```

Use HTTPS and `wss://` in production.
