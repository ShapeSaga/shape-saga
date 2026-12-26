"""File de l'ancien style retirée de Buffer (26/12) + envoi du PC en morceaux."""
import os
from datetime import timedelta

from robot import hebergement
from robot.hebergement import HebergeurGitHub
from robot.publieurs.base import ErreurPublication
from test_semaine import etat_vide, orch, paris


def test_vider_file(tmp_path):
    etat, t = etat_vide(tmp_path), paris(26, 9)
    prog = lambda c: {"statut": "programme", "creneau": c.isoformat(), "programme": {"tiktok": {"id": "t" + str(c.day)}, "youtube": {"id": "y" + str(c.day)}}}
    etat.donnees["episodes"] = {"EP001": prog(paris(27, 12)), "EP002": {"statut": "valide", "programme": {}, "creneau": None},
                                "EP003": prog(t + timedelta(minutes=5)), "EP004": prog(paris(28, 12)), "EP005": prog(paris(29, 12)),
                                "EP006": dict(prog(paris(25, 12)), statut="publie")}
    o, _ = orch(tmp_path, t, etat)
    o.conf["publication"]["file_a_vider"] = ["EP001", "EP002", "EP003", "EP005", "EP006", "EP999"]
    retires, panne = [], ["y29"]

    class Pub:
        def supprimer(self, i):
            if i in panne: raise ErreurPublication("panne")
            retires.append(i)
    o._publieurs = {p: Pub() for p in ("tiktok", "youtube", "instagram")}
    o.vider_file()
    s = {k: f["statut"] for k, f in etat.episodes.items()}
    assert s == {"EP001": "refuse", "EP002": "refuse", "EP003": "programme", "EP004": "programme", "EP005": "programme", "EP006": "publie"}
    panne.clear(); o.vider_file(); o.vider_file()                      # reprise après une panne, puis plus rien
    assert etat.episodes["EP005"]["statut"] == "refuse" and sorted(retires) == ["t27", "t29", "y27", "y29"]
    assert etat.episodes["EP001"]["creneau"] is None
