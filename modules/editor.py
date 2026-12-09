import os
import json
import subprocess
import edge_tts
import asyncio
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

PENDING = r"C:\Paneer\clientes\cliente_01\pending"
INPUT = r"C:\Paneer\clientes\cliente_01\input"
OUTPUT = r"C:\Paneer\clientes\cliente_01\approved"
TOKEN_PATH = r"C:\Paneer\clientes\cliente_01\token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

os.makedirs(OUTPUT, exist_ok=True)

async def generate_tts(text, output_audio):
    # Voz más narrativa
    communicate = edge_tts.Communicate(text, "es-MX-JorgeNeural")
    await communicate.save(output_audio)

def upload_to_youtube(video_path, title, description):
    creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "private"
        }
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Subiendo {int(status.progress() * 100)}%")
    
    print(f"Subido. URL: https://youtu.be/{response['id']}")
    return response['id']

def create_short(plan_path):
    with open(plan_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    video_name = data["video"]
    plan = data["plan"]
    video_path = os.path.join(INPUT, video_name)
    
    if not os.path.exists(video_path):
        print(f"No se encontró el video original: {video_path}")
        return
    
    narration_text = plan.get("narration_script", "")
    audio_path = os.path.join(PENDING, "narration.mp3")
    if narration_text:
        asyncio.run(generate_tts(narration_text, audio_path))
    
    if not plan.get("cuts"):
        print("No hay cuts en el plan")
        return
    
    # Usar el primer cut por ahora
    cut = plan["cuts"][0]
    start = cut["start"]
    duration = min(cut["end"] - start, 60)
    
    output_video = os.path.join(OUTPUT, f"short_{os.path.splitext(video_name)[0]}.mp4")
    
    # Mejor calidad
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", video_path,
        "-t", str(duration),
        "-i", audio_path if os.path.exists(audio_path) else video_path,
        "-filter_complex",
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1[v];[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a]",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        output_video
    ]
    
    print("Ejecutando FFmpeg...")
    subprocess.run(cmd, check=True)
    print(f"Short creado: {output_video}")
    
    title = plan.get("title", "Resumen")
    description = plan.get("description", "")
    upload_to_youtube(output_video, title, description)

if __name__ == "__main__":
    for file in os.listdir(PENDING):
        if file.endswith("_plan.json"):
            create_short(os.path.join(PENDING, file))
