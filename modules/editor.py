import os
import json
import subprocess
import edge_tts
import asyncio

PENDING = r"C:\Paneer\clientes\cliente_01\pending"
INPUT = r"C:\Paneer\clientes\cliente_01\input"
OUTPUT = r"C:\Paneer\clientes\cliente_01\approved"

os.makedirs(OUTPUT, exist_ok=True)

async def generate_tts(text, output_audio):
    communicate = edge_tts.Communicate(text, "es-AR-TomasNeural")
    await communicate.save(output_audio)

def create_short(plan_path):
    with open(plan_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    video_name = data["video"]
    plan = data["plan"]
    video_path = os.path.join(INPUT, video_name)
    
    if not os.path.exists(video_path):
        print(f"No se encontró el video original: {video_path}")
        return
    
    # Generar narración
    narration_text = plan.get("narration_script", "")
    audio_path = os.path.join(PENDING, "narration.mp3")
    if narration_text:
        asyncio.run(generate_tts(narration_text, audio_path))
    
    # Por ahora un solo clip de prueba con el primer cut
    if not plan.get("cuts"):
        print("No hay cuts en el plan")
        return
    
    cut = plan["cuts"][0]
    start = cut["start"]
    duration = cut["end"] - start
    
    output_video = os.path.join(OUTPUT, f"short_{os.path.splitext(video_name)[0]}.mp4")
    
    # Comando FFmpeg básico: recortar + vertical + audio de narración
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", video_path,
        "-t", str(duration),
        "-i", audio_path if os.path.exists(audio_path) else video_path,
        "-filter_complex",
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v];[1:a]aformat=sample_rates=44100[a]",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-c:a", "aac",
        "-shortest",
        output_video
    ]
    
    print("Ejecutando FFmpeg...")
    subprocess.run(cmd, check=True)
    print(f"Short creado: {output_video}")

if __name__ == "__main__":
    for file in os.listdir(PENDING):
        if file.endswith("_plan.json"):
            create_short(os.path.join(PENDING, file))
