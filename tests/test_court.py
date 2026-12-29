"""Vidéos de 15 s max : milieu accéléré, début et chute à vitesse normale (29/12/2026)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "moteur"))
import pytest
np = pytest.importorskip("numpy"); pytest.importorskip("cairo"); pytest.importorskip("pymunk")
import billes
import bizarre


def test_rythme_des_idees():
    for fin, total in ((8, 10.8), (18.7, 21.5), (23.4, 26.2), (24.9, 27.0)):
        r = bizarre.Rythme(fin, total); im = r.images()
        assert r.duree <= 14.9 and r.total <= fin + bizarre.APRES + 1e-6
        assert abs(len(im) / bizarre.FPS - r.duree) < .1 and im == sorted(set(im))      # image et son de même longueur
        assert abs(r.vid(fin) - r.vid(fin - 1) - 1) < 1e-6 and r.vid(1) == 1             # chute et début à vitesse normale


def test_overflow():
    for fin, db in (("deborde", 15.9), ("tient", None), ("justesse", 16.4)):
        P = np.full((int(21 * billes.HZ), 1, 2), 540.)
        if db: P[int(db * billes.HZ):, 0] = (20, 1200)
        T = billes.Temps({"P": P, "fins": np.array([t + .2 for t in billes.T2])}, "verre", 2, fin)
        assert abs(T.total - 14.8) < .01 and abs(T.total - T.annonce - 2.2) < .01
        assert all(abs(T.jeu(T.vid(g / 10)) - g / 10) < 1e-6 for g in range(180))
