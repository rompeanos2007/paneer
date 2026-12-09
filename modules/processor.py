import os
import json
from faster_whisper import WhisperModel
import google.generativeai as genai

# Configuración
INPUT_FOLDER = r"C:\Paneer\clientes\cliente_01\input"
OUTPUT_FOLDER = r"C:\Paneer\clientes\cliente_01\pending"
MODEL_SIZE = "base"  # base es rápido en CPU. Cambiá a "small" o "medium" si tenés GPU

# Cliente Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

def transcribe_video(video_path):
    print(f"Transcribiendo: {video_path}")
    model_whisper = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    segments, info = model_whisper.transcribe(video_path, language="es")
    
    full_text = ""
    timestamps = []
    for segment in segments:
        full_text += segment.text + " "
        timestamps.append({
            "start": segment.start,
            "end": segment.end,
            "text": segment.text.strip()
        })
    
    return full_text.strip(), timestamps

def generate_summary_plan(transcription, video_name):
    prompt = f"""Eres un experto en crear YouTube Shorts.
Analiza esta transcripción de un video y genera un plan para un Short narrado.

Transcripción:
{transcription}

Devuelve ÚNICAMENTE un JSON con este formato:
{{
  "title": "Título atractivo para el Short",
  "description": "Descripción corta",
  "narration_script": "Texto de narración en español que explique el contenido de forma interesante (30-45 segundos)",
  "cuts": [
    {{"start": 10.5, "end": 25.0, "reason": "momento clave"}},
    {{"start": 40.0, "end": 55.0, "reason": "otro momento"}}
  ]
}}

Los cuts deben sumar entre 30 y 60 segundos en total."""

    response = model.generate_content(prompt)
    content = response.text
    
    # Limpiar posibles ```json
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    
    return json.loads(content.strip())

def process_new_videos():
    os.makedirs(INPUT_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    
    for filename in os.listdir(INPUT_FOLDER):
        if filename.lower().endswith((".mp4", ".mkv", ".mov")):
            video_path = os.path.join(INPUT_FOLDER, filename)
            print(f"\nProcesando: {filename}")
            
            transcription, timestamps = transcribe_video(video_path)
            plan = generate_summary_plan(transcription, filename)
            
            # Guardar plan
            plan_path = os.path.join(OUTPUT_FOLDER, f"{os.path.splitext(filename)[0]}_plan.json")
            with open(plan_path, "w", encoding="utf-8") as f:
                json.dump({
                    "video": filename,
                    "transcription": transcription,
                    "plan": plan
                }, f, ensure_ascii=False, indent=2)
            
            print(f"Plan guardado en: {plan_path}")
            print(f"Título sugerido: {plan.get('title')}")

if __name__ == "__main__":
    process_new_videos()
