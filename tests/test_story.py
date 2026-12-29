"""Story Instagram « NEW REEL » 1 h après le Reel, fabriquée sur GitHub (29/12/2026)."""
import subprocess
import sys
from datetime import timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "moteur"))
import story  # noqa: E402
from robot.publieurs import Resultat  # noqa: E402
from robot.publieurs.base import ErreurPublication, Publication  # noqa: E402
from robot.publieurs.buffer import PublieurBuffer  # noqa: E402
from test_semaine import etat_vide, orch, paris  # noqa: E402


class Pub:
    def __init__(self): self.crees, self.place, self.panne = [], 5, False
    def places_disponibles(self, p): return self.place
    def programmer(self, p):
        if self.panne: raise ErreurPublication("non")
        self.crees.append(p); return Resultat(id_distant="s1", message="ok")


def monde(tmp_path, heure, **plus):
    etat = etat_vide(tmp_path)
    etat.donnees["episodes"] = {"EP200": {"statut": "programme", "creneau": paris(27, 20).astimezone(timezone.utc).isoformat(),
                                          "titre": "T", "programme": {"instagram": {"id": "i"}}, "video_url": "https://x/v.mp4", **plus}}
    o, _ = orch(tmp_path, heure, etat)
    b = Pub(); o._publieurs = {p: b for p in ("tiktok", "youtube", "instagram")}
    return o, b, etat.episodes["EP200"]


def test_une_seule_story_une_heure_apres(tmp_path):
    o, b, f = monde(tmp_path, paris(27, 10))
    o.stories(); assert not b.crees                                    # pas encore de fichier
    (tmp_path / "EP200_story.mp4").write_bytes(b"x")
    o.stories(); o.stories()
    assert f["story_url"] and len(b.crees) == 1 and f["story"]["id"] == "s1"
    assert b.crees[0].story and b.crees[0].plateforme == "instagram" and b.crees[0].date == paris(27, 21)


def test_trop_tot_trop_tard_file_pleine_pause(tmp_path):
    for quand, n in ((paris(27, 7), 0), (paris(27, 8), 1), (paris(27, 20, 30), 1), (paris(27, 20, 55), 0)):
        o, b, _ = monde(tmp_path, quand, story_url="https://x/s.mp4")
        o.stories(); assert len(b.crees) == n, quand
    o, b, f = monde(tmp_path, paris(27, 10), story_url="https://x/s.mp4")
    b.place = 0; o.stories(); assert not b.crees and "story_refus" not in f
    o.etat.donnees["pause"] = True; b.place = 5; o.stories(); assert not b.crees


def test_trois_refus_puis_abandon(tmp_path):
    o, b, f = monde(tmp_path, paris(27, 10), story_url="https://x/s.mp4")
    b.panne = True
    for _ in range(5): o.stories()
    assert f["story_abandon"] and f["story_refus"] == 3


def test_format_buffer():
    b = PublieurBuffer.__new__(PublieurBuffer); b.reglages = {}
    p = Publication(cle="a", episode_id="a", plateforme="instagram", date=paris(27, 20), texte="t")
    assert b.metadonnees(p)["instagram"]["type"] == "reel"
    p.story = True
    assert b.metadonnees(p) == {"instagram": {"type": "story", "shouldShareToFeed": False}}


def test_choix_des_stories():
    t = paris(27, 9)
    ep = lambda h, **k: {"statut": "programme", "creneau": (t + timedelta(hours=h)).isoformat(), "video_url": "u", **k}
    eps = {"A": ep(30), "B": ep(3), "C": ep(-2), "D": ep(5, story_url="s"), "E": ep(5, test=True), "F": ep(9, statut="refuse"),
           "G": ep(1, creneau=None, creneau_prevu=(t + timedelta(hours=40)).isoformat(), statut="valide")}
    assert story.a_faire(eps, t) == ["B", "A", "G"]


def test_vraie_story(tmp_path):
    v = tmp_path / "EP1.mp4"
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1080x1920:r=30:d=2", "-pix_fmt", "yuv420p", str(v)], check=True)
    except FileNotFoundError:
        pytest.skip("ffmpeg absent")
    assert story.fabriquer(v).stat().st_size > 5000
    story.rattraper({}, ["EP9"], tmp_path)                             # vidéo introuvable : pas d'exception
