import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def test_ni_pygame_ni_son():
    for fichier in [*RACINE.glob("src/*.py"), *RACINE.glob("outils/*.py"), RACINE / "requirements.txt", RACINE / "README.md"]:
        texte = fichier.read_text(encoding="utf-8").lower()
        for mot in ("pygame", "mixer", "musique", ".mp3", "src/sons"):
            assert mot not in texte, (fichier.name, mot)


def test_aucun_fichier_audio():
    for dossier, sous_dossiers, fichiers in os.walk(RACINE):
        sous_dossiers[:] = [d for d in sous_dossiers if d not in (".git", ".venv")]
        audio = [f for f in fichiers if f.lower().endswith((".mp3", ".wav", ".ogg", ".flac", ".m4a"))]
        assert not audio, (dossier, audio)
    assert not (RACINE / "src" / "sons").exists()
