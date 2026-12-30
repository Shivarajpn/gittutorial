import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg

# Real audio containers only. Playlist formats could make ffmpeg open other files.
ALLOWED_FORMATS = "mov,mp4,m4a,3gp,3g2,mj2,aac,wav,ogg,matroska,webm"


class InvalidAudioError(Exception):
    pass


def convert_to_wav(source: Path, target: Path, max_seconds: int) -> float:
    """Convert to the 16 kHz mono WAV that Azure expects, and return its length."""
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error", "-y",
        "-protocol_whitelist", "file", "-format_whitelist", ALLOWED_FORMATS,
        "-i", str(source), "-vn", "-t", str(max_seconds),
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(target),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=60)
        with wave.open(str(target)) as audio:
            return audio.getnframes() / audio.getframerate()
    except (subprocess.SubprocessError, wave.Error, OSError, EOFError) as exc:
        raise InvalidAudioError("Audio could not be read") from exc
