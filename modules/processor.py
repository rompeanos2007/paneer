import os
import json
from faster_whisper import WhisperModel
import google.generativeai as genai

INPUT_FOLDER = r"C:\Paneer\clientes\cliente_01\input"
OUTPUT_FOLDER = r"C:\Paneer\clientes\cliente_01\pending"
MODEL_SIZE = "base"

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-3.8-flash")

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
    prompt = f"""Eres un experto en resumir historias para YouTube Shorts, al estilo de recaps de series (como Family Guy).
Tu trabajo es contar la historia completa de forma clara y entretenida en 40-50 segundos.

Transcripción del video:
{transcription}

Devuelve ÚNICAMENTE un JSON con este formato exacto:
{{
  "title": "Título corto y claro del resumen",
  "description": "Descripción breve",
  "narration_script": "Narración completa que cuente el inicio, el desarrollo y el final de la historia. Sin ganchos ni 'mira el video completo'. Solo el resumen.",
  "cuts": [
    {{"start": 5.0, "end": 20.0, "reason": "inicio de la historia"}},
    {{"start": 35.0, "end": 55.0, "reason": "momento clave"}},
    {{"start": 70.0, "end": 90.0, "reason": "resolución"}}
  ]
}}

Los cuts deben cubrir las partes más importantes de la historia y sumar entre 40 y 60 segundos."""

    response = model.generate_content(prompt)
    content = response.text
    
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
