"""Envoi direct à YouTube des vidéos de 20 h. FAUX serveurs (Telegram, réceptionniste, Google, GitHub) : aucune vraie clé."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from robot import reseau
from robot.config import Secrets, charger_config
from robot.etat import PROGRAMME, Etat
from robot.orchestrateur import Orchestrateur
from robot.youtube import YouTubeDirect

reseau.dormir = lambda s: None
RELAIS = "https://relais.test"


class Rep:
    def __init__(self, donnees, statut=200, contenu=b"", entetes=None):
        self._d, self.status_code, self.headers = donnees, statut, entetes or {}
        self.text = json.dumps(donnees); self.ok = statut < 400; self.content = contenu

    def json(self):
        return self._d


class Faux:
    def __init__(self):
        self.headers, self.kv, self.messages, self.ouvertures, self.envois = {}, {}, [], [], 0
        self.chaine, self.refus, self.coupure = "Shape Saga", False, False

    def request(self, methode, url, **kw):
        if "api.telegram.org" in url:
            self.messages.append(json.dumps(kw.get("json") or kw.get("data"), ensure_ascii=False))
            return Rep({"ok": True, "result": {"message_id": 1}})
        if url.startswith(RELAIS):
            chemin = url[len(RELAIS):]
            if methode == "GET":
                return Rep({"ok": True, "code": self.kv.get("code"), "refresh": self.kv.get("refresh")})
            if chemin == "/youtube/jeton":
                self.kv["refresh"] = kw["json"]["refresh"]
            else:
                self.kv.pop({"/youtube/code-lu": "code", "/youtube/oubli": "refresh"}[chemin], None)
            return Rep({"ok": True})
        if url == "https://oauth2.googleapis.com/token":
            return Rep({"refresh_token": "RT-secret", "access_token": "AT-secret"})
        if "youtube/v3/channels" in url:
            return Rep({"items": [{"snippet": {"title": self.chaine}}]})
        if "releases/download" in url:
            return Rep({}, contenu=b"mp4")
        if "upload/youtube/v3/videos" in url:
            if self.refus:
                return Rep({"error": "quota"}, 403)
            self.ouvertures.append(kw["json"])
            return Rep({}, entetes={"Location": "https://envoi.test/1"})
        if url == "https://envoi.test/1":
            self.envois += 1
            if self.coupure:
                return Rep({"error": "x"}, 500)
            return Rep({"id": "VID1", "status": self.ouvertures[-1]["status"]})
        raise AssertionError(f"appel inattendu : {methode} {url}")


@pytest.fixture
def monde(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "cid"); monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "GOCSPX-secret")
    monkeypatch.setattr(Orchestrateur, "adresse_relais", lambda self: RELAIS)
    s, t = Faux(), [datetime(2026, 12, 27, 7, 0, tzinfo=timezone.utc)]
    o = Orchestrateur(config=charger_config(), secrets=Secrets("tok", "42", "buf", "ghp", "ShapeSaga/shape-saga"),
                      etat=Etat(tmp_path / "etat.json"), session=s, maintenant=lambda: t[0], dossier_episodes=tmp_path)
    def fiche(creneau, **k):
        return {"statut": PROGRAMME, "creneau": creneau, "programme": {"tiktok": {"id": "1"}}, "abandon": {"youtube": True},
                "video_url": "https://github.com/x/releases/download/videos/E.mp4", "envoye_le": creneau, "message_id": 1,
                "meta": {"titre": "The Duck", "legende": "L", "hashtags": ["#shorts"]}, **k}
    o.etat.donnees["episodes"] = {
        "EP001": fiche("2026-12-27T19:00:00+00:00"), "EP002": fiche("2026-12-27T11:00:00+00:00", abandon=None),
        "EP003": fiche("2026-12-29T19:00:00+00:00"), "EP004": fiche("2026-12-26T18:00:00+00:00")}
    return o, s, t


def test_demande_puis_autorisation_puis_envoi_programme(monde):
    o, s, _ = monde
    YouTubeDirect(o).cycle(); YouTubeDirect(o).cycle()
    assert len(s.messages) == 1 and "Autoriser YouTube" in s.messages[0] and not s.envois      # demandé une seule fois
    s.kv["code"] = "CODE1"
    YouTubeDirect(o).cycle(); YouTubeDirect(o).cycle()
    st = s.ouvertures[0]["status"]
    assert st["privacyStatus"] == "private" and st["publishAt"] == "2026-12-27T19:00:00Z"
    assert "#shorts" in s.ouvertures[0]["snippet"]["description"]
    assert s.envois == 1 and s.kv == {"refresh": "RT-secret"}                 # ni celle de midi, ni trop loin, ni trop vieille, ni en double
    assert o.etat.episodes["EP001"]["youtube_id"] == "VID1"
    assert "secret" not in json.dumps(o.etat.donnees) + "".join(s.messages)


def test_mauvaise_chaine_refusee(monde):
    o, s, _ = monde
    s.kv["code"], s.chaine = "CODE1", "Crossover Arena"
    YouTubeDirect(o).cycle()
    assert "refresh" not in s.kv and not s.envois and "Mauvaise chaîne" in s.messages[0]


def test_creneau_passe_part_en_public(monde):
    o, s, t = monde
    s.kv["refresh"] = "RT-secret"; t[0] = datetime(2026, 12, 27, 21, 0, tzinfo=timezone.utc)
    YouTubeDirect(o).cycle()
    assert s.ouvertures[0]["status"] == {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}


def test_refus_reessaye_trois_fois_coupure_jamais(monde):
    o, s, _ = monde
    s.kv["refresh"], s.refus = "RT-secret", True
    for _i in range(4):
        YouTubeDirect(o).cycle()
    f = o.etat.episodes["EP001"]
    assert f["youtube_essais"] == 3 and f["youtube_direct"].startswith("échec") and not s.envois
    f.pop("youtube_direct"); s.refus, s.coupure = False, True
    YouTubeDirect(o).cycle(); YouTubeDirect(o).cycle()
    assert s.envois == 1 and f["youtube_direct"].startswith("échec")


def test_sans_cles_google_rien(monde, monkeypatch):
    o, s, _ = monde
    monkeypatch.delenv("YOUTUBE_CLIENT_ID")
    YouTubeDirect(o).cycle()
    assert not s.messages and not s.envois
