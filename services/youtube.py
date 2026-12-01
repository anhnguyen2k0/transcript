import yt_dlp
import os


def download_audio(url: str, folder: str):
    options = {
        "format": "bestaudio/best",
        "outtmpl": os.path.join(folder, "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": False
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=True)

        return {
            "video_id": info["id"],
            "title": info.get("title"),
            "duration": info.get("duration"),
            "audio_path": ydl.prepare_filename(info)
        }