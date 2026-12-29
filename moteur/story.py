"""Story Instagram « NEW REEL » (programmée par le robot 1 h après le Reel) : les 5 s juste avant le résultat, cadre blanc, fond flou,
même sticker que les autres pages. Faite sur GitHub, aussi pour les vidéos déjà programmées."""
import subprocess
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

GIF = Path(__file__).with_name("data") / "new_reel.gif"
DUREE, RESULTAT = 5, 2.6                  # le résultat s'affiche dans les 2,2 dernières secondes
MAX_PAR_PASSAGE = 6
FILTRE = ("[0:v]split[a][b];[a]scale=270:480,boxblur=12:2,scale=1080:1920,eq=brightness=-0.2[bg];"
          "[b]scale=780:-2,pad=iw+16:ih+16:8:8:white[r];[bg][r]overlay=(W-w)/2:420:shortest=1[f];"
          "[1:v]crop=416:110:32:68,scale=-2:150,format=rgba[g];[f][g]overlay=(W-w)/2:200:shortest=1,format=yuv420p[v]")


def a_faire(episodes, maintenant):
    """Épisodes déjà hébergés, pas encore sortis et sans story ; le plus proche d'abord."""
    def quand(f):
        return f.get("creneau") or f.get("creneau_prevu")
    liste = [(quand(f), cle) for cle, f in episodes.items()
             if f.get("statut") in ("valide", "programme") and not f.get("test") and f.get("video_url")
             and not f.get("story_url") and not f.get("story_abandon") and quand(f)
             and datetime.fromisoformat(quand(f)) > maintenant + timedelta(minutes=30)]
    return [cle for _, cle in sorted(liste)][:MAX_PAR_PASSAGE]


def fabriquer(video: Path) -> Path:
    sortie = video.with_name(video.stem + "_story.mp4")
    tmp = sortie.with_suffix(".part.mp4")
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                             capture_output=True, text=True, check=True).stdout)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, d - RESULTAT - DUREE):.2f}", "-i", str(video), "-ignore_loop", "0", "-i", str(GIF), "-filter_complex", FILTRE,
                    "-map", "[v]", "-map", "0:a?", "-t", str(DUREE), "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], check=True, timeout=300)
    tmp.replace(sortie)
    return sortie


def rattraper(episodes, cles, dossier: Path):
    """Une story ratée ne bloque jamais les Reels : elle sera réessayée au passage suivant."""
    for cle in cles:
        video = dossier / (cle + ".mp4")
        copie = not video.exists()
        try:
            if copie:
                with urllib.request.urlopen(episodes[cle]["video_url"], timeout=120) as r:
                    video.write_bytes(r.read())
            fabriquer(video)
            print("Story de", cle, "faite", flush=True)
        except Exception as exc:  # noqa: BLE001
            print("Story de", cle, "impossible :", exc, flush=True)
        finally:
            if copie:
                video.unlink(missing_ok=True)
