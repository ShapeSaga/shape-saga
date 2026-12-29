import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "moteur"))
import fabrique


def test_nouveaux_episodes_si_file_vide():
    assert fabrique.a_fabriquer({}) == [1, 2, 3, 4]          # paquets de 4


def test_file_pleine_ne_fabrique_rien():
    eps = {f"EP00{i}": {"statut": "envoye"} for i in range(1, 5)}
    assert fabrique.a_fabriquer(eps) == []                 # déjà sur Telegram : jamais refabriquées


def test_valide_deja_heberge_pas_refait():
    eps = {"EP001": {"statut": "valide", "video_url": "https://x/EP001.mp4", "meta": {"titre": "t"}}, "EP002": {"statut": "envoye"}}
    assert fabrique.a_fabriquer(eps, nouveaux_max=0) == []


def test_test_ep000_ignore_et_valide_refait():
    eps = {"EP000": {"statut": "brouillon", "test": True}, "EP001": {"statut": "valide"}}
    assert fabrique.a_fabriquer(eps) == [1, 2, 3, 4, 5]     # EP001 validé sans vidéo hébergée + 4 nouveaux


def test_ancien_valide_sans_meta_est_refait():
    eps = {"EP008": {"statut": "valide", "video_url": "https://x/EP008.mp4"},
           "EP009": {"statut": "valide", "video_url": "https://x/EP009.mp4", "meta": {"titre": "t"}}}
    assert fabrique.a_fabriquer(eps, nouveaux_max=0) == [8]


def test_numero_refuse_jamais_refait():
    eps = {"EP010": {"statut": "publie"}}
    assert fabrique.a_fabriquer(eps, nouveaux_max=2, refuses={"EP011": ["x"], "EP012": ["x"]}) == [13, 14]


def _passage(tmp_path, monkeypatch, defauts):
    """Un passage complet avec un faux générateur : EP011 et EP012 à fabriquer."""
    import json
    etat = tmp_path / "etat"; etat.mkdir()
    (etat / "etat.json").write_text(json.dumps({"episodes": {"EP010": {"statut": "publie"}}}), encoding="utf-8")
    for nom, f in (("ETAT", "etat.json"), ("ECHECS", "echecs.json"), ("REFUS", "refus.json")):
        monkeypatch.setattr(fabrique, nom, etat / f)
    monkeypatch.setattr(fabrique, "EPISODES", tmp_path / "episodes")
    monkeypatch.setattr(fabrique, "mode_test", lambda: False)
    monkeypatch.setattr(fabrique.planning, "places_libres", lambda *a: (None, [1, 2]))
    monkeypatch.setattr(fabrique.story, "a_faire", lambda *a: [])
    monkeypatch.setattr(fabrique.story, "rattraper", lambda *a: None)
    monkeypatch.setattr(fabrique, "defauts_accroche", defauts)

    def faux(cmd, **k):
        for s in (".mp4", ".json", ".jpg", "_couverture.jpg"):
            (tmp_path / "episodes" / f"EP{int(cmd[2]):03d}{s}").write_text("{}", encoding="utf-8")
        return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()
    monkeypatch.setattr(fabrique.subprocess, "run", faux)
    fabrique.main()
    return sorted(p.name for p in (tmp_path / "episodes").iterdir()), fabrique.lire_refus()


def test_video_refusee_ecartee_et_notee(tmp_path, monkeypatch):
    fichiers, refus = _passage(tmp_path, monkeypatch, lambda ep: ["rien ne bouge"] if ep == "EP011" else [])
    assert refus == {"EP011": ["rien ne bouge"]}
    assert fichiers == ["EP012.jpg", "EP012.json", "EP012.mp4", "EP012_couverture.jpg"]


def test_controle_en_panne_garde_la_video(tmp_path, monkeypatch):
    monkeypatch.setattr(fabrique, "EPISODES", tmp_path)      # ni vidéo ni fiche : le contrôle échoue
    assert fabrique.defauts_accroche("EP999") == []
