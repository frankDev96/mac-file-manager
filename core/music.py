"""Music tag actions: remove embedded thumbnail (cover art) and embed lyrics.

Plan builders are pure. `remove_thumbnail` and `embed_lyrics` write tags in place;
callers must back up the file first (see main.py) so the change can be reverted.
"""
from __future__ import annotations

from pathlib import Path

import mutagen
from mutagen.id3 import ID3, USLT, APIC
from mutagen.mp4 import MP4

MUSIC_EXTENSIONS = {"mp3", "m4a", "mp4", "flac", "ogg"}


def is_music(path: str) -> bool:
    return Path(path).suffix.lower().lstrip(".") in MUSIC_EXTENSIONS


def _open(path: str):
    """mutagen.File, but unreadable files give None instead of an exception."""
    try:
        return mutagen.File(path)
    except Exception:
        return None


def has_thumbnail(path: str) -> bool:
    audio = _open(path)
    if audio is None:
        return False
    if isinstance(audio.tags, ID3):
        return any(isinstance(f, APIC) for f in audio.tags.values())
    if isinstance(audio, MP4):
        return bool(audio.tags and audio.tags.get("covr"))
    if hasattr(audio, "pictures"):
        return bool(audio.pictures)
    return False


def is_thumbnail_supported(path: str) -> bool:
    """Cover-art removal is implemented for MP3, M4A/MP4 and FLAC only (not OGG)."""
    return Path(path).suffix.lower().lstrip(".") != "ogg"


def plan_remove_thumbnail(paths: list[str]) -> list[dict]:
    """Return [{"path", "name"}] for supported music files that have an embedded thumbnail."""
    return [
        {"path": p, "name": Path(p).name}
        for p in paths
        if is_music(p) and is_thumbnail_supported(p) and Path(p).is_file() and has_thumbnail(p)
    ]


def plan_embed_lyrics(path: str, text: str) -> dict:
    """Return a preview dict describing the lyrics change for one file."""
    return {"path": path, "name": Path(path).name, "lyrics_chars": len(text)}


def remove_thumbnail(path: str) -> None:
    """Remove embedded cover art, then re-read the file to confirm it is gone.

    Raises ValueError if the format is unsupported or the cover art is still present afterwards.
    """
    if not is_thumbnail_supported(path):
        raise ValueError(f"Cover art removal is not supported for OGG ({Path(path).name})")
    audio = _open(path)
    if audio is None:
        raise ValueError(f"Unsupported audio file: {Path(path).name}")
    if isinstance(audio.tags, ID3):
        audio.tags.delall("APIC")
    elif isinstance(audio, MP4) and audio.tags is not None:
        audio.tags.pop("covr", None)
    elif hasattr(audio, "clear_pictures"):
        audio.clear_pictures()
    audio.save()
    if has_thumbnail(path):
        raise ValueError(f"Cover art could not be removed from {Path(path).name}")


def embed_lyrics(path: str, text: str) -> None:
    audio = _open(path)
    if audio is None:
        raise ValueError("Unsupported audio file")
    if isinstance(audio, MP4):
        if audio.tags is None:
            audio.add_tags()
        audio.tags["\xa9lyr"] = [text]
    else:
        if audio.tags is None:
            audio.add_tags()
        if not isinstance(audio.tags, ID3):
            raise ValueError("Lyrics are not supported for this format")
        audio.tags.delall("USLT")
        audio.tags.add(USLT(encoding=3, lang="eng", desc="", text=text))
    audio.save()
