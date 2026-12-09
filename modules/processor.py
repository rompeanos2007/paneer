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
    prompt = f"""Eres un experto en crear recaps narrados de videos, al estilo de resúmenes de series (como los de Family Guy).
Tu objetivo es contar la historia completa de forma clara, entretenida y con buen ritmo, en aproximadamente 2.5 a 3 minutos de narración.

Transcripción:
{transcription}

Devuelve ÚNICAMENTE un JSON:
{{
  "title": "Título claro del resumen",
  "description": "Descripción corta",
  "narration_script": "Narración completa y fluida que cuente el inicio, desarrollo y final. Sin ganchos. Solo el resumen de la historia.",
  "cuts": [
    {{"start": 0.0, "end": 30.0, "reason": "inicio"}},
    {{"start": 45.0, "end": 90.0, "reason": "desarrollo"}},
    {{"start": 120.0, "end": 180.0, "reason": "clímax y final"}}
  ]
}}

Los cuts deben cubrir las partes clave y sumar entre 150 y 180 segundos en total."""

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
