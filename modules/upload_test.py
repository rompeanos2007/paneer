import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOKEN_PATH = r"C:\Paneer\clientes\cliente_01\token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def upload_video(video_path, title="Test Paneer", description="Video de prueba"):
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
            print(f"Subido {int(status.progress() * 100)}%")
    
    print(f"Video subido. ID: {response['id']}")
    print(f"URL: https://youtu.be/{response['id']}")

if __name__ == "__main__":
    video_file = os.path.join(os.getcwd(), "test.mp4")
    print(f"Buscando video en: {video_file}")
    print(f"Existe: {os.path.exists(video_file)}")
    if os.path.exists(video_file):
        upload_video(video_file)
    else:
        print("No se encontró el video de prueba. Asegurate de estar en C:\\Paneer y que el archivo se llame test.mp4")
