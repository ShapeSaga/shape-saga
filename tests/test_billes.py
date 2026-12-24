import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "moteur"))
import numpy as np
import pytest
pytest.importorskip("cairo"); pytest.importorskip("pymunk")
import billes
import generateur


def test_eteint_par_defaut():
    assert not any(generateur.est_billes(n, 0, 1.0) for n in range(300))


def test_part_et_depart():
    assert not generateur.est_billes(159, 160, 1.0)
    assert all(generateur.est_billes(n, 160, 1.0) for n in range(160, 200))
    assert sum(generateur.est_billes(n, 160, .5) for n in range(160, 200)) == 20


def test_variete():
    suite = [billes.choix(n) for n in range(160, 265)]
    assert all(a[0] != b[0] for a, b in zip(suite, suite[1:]))
    assert len({s[:3] for s in suite}) == 5 * 2 * 3


def test_dehors_ne_compte_que_les_billes_tombees():
    P = np.array([[[540, 1200], [100, 1200], [100, 600], [np.nan, np.nan]]], np.float32)
    assert billes.dehors(P, "verre").tolist() == [[False, True, False, False]]


def test_toutes_les_idees_passent_avant_repetition():
    import idees
    for part in (1.0, .5):
        suite = [generateur.idee_du_numero(n, 164, part) for n in range(164, 164 + int(36 / part)) if generateur.est_billes(n, 164, part)]
        assert len(suite) == 36 and set(suite) == set(idees.IDEES) | {"debordement"} and suite.count("debordement") == 6
        assert all(a != b for a, b in zip(suite, suite[1:]))


def test_chaque_idee_se_termine_et_se_rejoue_pareil():
    import bizarre
    import idees
    assert len(idees.IDEES) == 30
    for cle in ("chat_verres", "oeuf", "glouton", "pont", "bombe"):
        a, b = (bizarre.jouer(idees.IDEES[cle][0], 7, 1) for _ in range(2))
        assert a.fin and a.fin == b.fin and a.t == b.t, cle
