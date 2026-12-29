"""Contrôle d'une vidéo avant l'envoi : le début accroche-t-il ?   (lecture seule : ne change et n'envoie rien)
usage : python controle_accroche.py [--max 15] [--texte "légende"] [--planche dossier] video.mp4 [autre.mp4 ...]
Mesuré ici : image 1 visible, mouvement et son dès le début, longs passages figés ou muets, durée, mots interdits.
PAS mesurable ici : la question intrigue-t-elle, la chute est-elle bonne -> regarder la planche (--planche).
Sortie : 0 = tout bon, 1 = au moins un défaut, 2 = vidéo illisible."""
import argparse, json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

IPS, L, H = 15, 90, 160
NOIR = 14          # luminosité moyenne (0-255) sous laquelle l'image 1 est noire
BOUGE = 4.0        # écart (0-255) dans la zone de l'image qui change le plus (carrés de 10 px sur 90 x 160) : un petit personnage qui bouge compte
MUET = -45         # dB
FIGE_MAX = 1.5     # s sans mouvement, n'importe où
SILENCE_MAX = 1.5  # s sans son, n'importe où
INTERDITS = [r"\bhey guys\b", r"\bwho (will )?wins?\b", r"\bwho('s| is) (gonna|going to) win\b", r"\bqui (va )?gagner?\b", r"\bwelcome back\b"]

def flux(v, *a):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(v), *a, "-"], capture_output=True, check=True).stdout

def plus_long(m, pas):
    """Plus longue suite de vrais dans m : (durée, début) en secondes."""
    best = (0, 0); n = 0
    for i, x in enumerate(m):
        n = n + 1 if x else 0
        if n > best[0]: best = (n, i - n + 1)
    return best[0] * pas, best[1] * pas

def mesurer(v):
    im = np.frombuffer(flux(v, "-an", "-vf", f"fps={IPS},scale={L}:{H}", "-pix_fmt", "gray", "-f", "rawvideo"), np.uint8)
    im = im[: len(im) // (L * H) * L * H].reshape(-1, H, L).astype(np.int16)
    if len(im) < IPS: raise ValueError("moins d'une seconde d'image")
    mv = np.abs(np.diff(im, axis=0)).reshape(-1, H // 10, 10, L // 10, 10).mean((2, 4)).max((1, 2))
    pistes = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout.strip()
    db = np.full(max(1, len(im) * 20 // IPS), -120.0)
    if pistes:
        a = np.frombuffer(flux(v, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le"), np.float32); n = len(a) // 800
        if n: db = 20 * np.log10(np.sqrt((a[: n * 800].reshape(n, 800) ** 2).mean(1)) + 1e-6)
    bouge, sonne = np.flatnonzero(mv > BOUGE), np.flatnonzero(db > MUET)
    f, fa = plus_long(mv <= BOUGE, 1 / IPS); s, sa = plus_long(db <= MUET, 0.05)
    return dict(duree=len(im) / IPS, lum=float(im[0].mean()), contraste=float(im[0].std()), bouge_a=float(bouge[0] / IPS) if len(bouge) else None,
                vif=float((mv[: 2 * IPS] > BOUGE).mean()), sonne_a=float(sonne[0] * 0.05) if len(sonne) else None, fige=f, fige_a=fa, muet=s, muet_a=sa)

def juger(m, maxi=None, texte="", fige=FIGE_MAX):
    D = []
    if m["lum"] < NOIR or m["contraste"] < 6: D.append("image 1 noire ou vide")
    if m["bouge_a"] is None or m["bouge_a"] > 0.3: D.append("rien ne bouge au départ" + ("" if m["bouge_a"] is None else f" (premier mouvement à {m['bouge_a']:.1f} s)"))
    elif m["vif"] < 0.5: D.append(f"début mou : ça bouge {m['vif']:.0%} des 2 premières secondes")
    if m["sonne_a"] is None: D.append("aucun son")
    elif m["sonne_a"] > 0.3: D.append(f"son en retard ({m['sonne_a']:.1f} s)")
    if m["fige"] > fige: D.append(f"image figée {m['fige']:.1f} s à {m['fige_a']:.1f} s")
    if m["sonne_a"] is not None and m["muet"] > SILENCE_MAX: D.append(f"silence de {m['muet']:.1f} s à {m['muet_a']:.1f} s")
    if maxi and m["duree"] > maxi + 0.1: D.append(f"trop longue : {m['duree']:.1f} s pour {maxi:g}")
    D += [f"mots à éviter : « {r.group(0)} »" for x in INTERDITS if (r := re.search(x, texte, re.I))]
    return D

def planche(v, dossier, duree):
    """2 premières secondes (8 images) puis 4 images de la fin : pour juger l'accroche et la chute à l'œil."""
    s = Path(dossier) / (Path(v).stem + "_accroche.jpg"); s.parent.mkdir(parents=True, exist_ok=True); fin = max(2.0, duree - 2.2)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-filter_complex",
        f"[0:v]split[a][b];[a]trim=0:2,setpts=PTS-STARTPTS,fps=4,scale=240:-2[x];[b]trim={fin:.2f},setpts=PTS-STARTPTS,fps=2,scale=240:-2[y];[x][y]concat=n=2,tile=6x2:nb_frames=12",
        "-frames:v", "1", "-update", "1", str(s)], check=True)
    return s

def un(v, a):
    try:
        m = mesurer(v); d = juger(m, a.max, a.texte, a.fige); p = planche(v, a.planche, m["duree"]) if a.planche else None
        return dict(video=str(v), ok=not d, defauts=d, mesures={k: None if x is None else round(x, 2) for k, x in m.items()}, planche=str(p) if p else None)
    except (subprocess.CalledProcessError, ValueError) as e:
        return dict(video=str(v), ok=False, illisible=True, defauts=[f"vidéo illisible : {e if isinstance(e, ValueError) else e.stderr.decode(errors='replace')[:150]}"])

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(); p.add_argument("videos", nargs="+"); p.add_argument("--max", type=float); p.add_argument("--texte", default=""); p.add_argument("--fige", type=float, default=FIGE_MAX, help="pause sans mouvement tolérée (s)"); p.add_argument("--planche"); p.add_argument("--json", action="store_true")
    a = p.parse_args()
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(lambda v: un(v, a), a.videos))
    if a.json: print(json.dumps(R, ensure_ascii=False, indent=1))
    else:
        for r in R: print("OK " if r["ok"] else "KO ", Path(r["video"]).name, "" if r["ok"] else "-> " + " ; ".join(r["defauts"]))
    return 2 if any(r.get("illisible") for r in R) else int(any(not r["ok"] for r in R))

if __name__ == "__main__": sys.exit(main())
