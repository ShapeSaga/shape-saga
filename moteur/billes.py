"""Mode « Will it overflow? » : chaque lâcher multiplie les billes. Vraie simulation, un numéro = une vidéo.
Usage : python billes.py NUMERO DOSSIER_SORTIE
Style validé par Chahine le 24/12/2026 (témoin : verre droit, ×2, débordement total).
Trois fins, trouvées dans de vraies parties : deborde (inondation), tient (rien ne tombe), justesse (quelques billes tombent)."""
import json
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np
import pymunk

W, H, FPS, HZ, SUB = 1080, 1920, 60, 120, 3
GTOP, GBOT, EP, SOL, TRAPPE_Y = 700, 1560, 16, 1900, 520
FORMES = ["verre", "evase", "bol", "vase", "boule"]
FINS = ["deborde", "tient", "deborde", "justesse", "tient", "deborde", "justesse"]
REGLES = [2, 2, 3]
T2 = [0, 1.35, 2.5, 3.6, 4.7, 5.8, 7.0, 8.5, 10.7, 15.4]          # 1 → 512
T3 = [0, 1.5, 2.8, 4.2, 6.0, 8.6, 14.0]                           # 1 → 729
PALETTES = [
    dict(fond=((.05, .04, .13), (.10, .07, .25), (.03, .02, .08)), halo=(.45, .3, 1),
         billes=[(255, 255, 255), (0, 229, 255), (41, 121, 255), (124, 77, 255), (224, 64, 251), (255, 64, 129), (255, 109, 0), (255, 196, 0), (118, 255, 3), (255, 23, 68)]),
    dict(fond=((.01, .07, .11), (.02, .17, .24), (.01, .04, .07)), halo=(.1, .8, .9),
         billes=[(255, 255, 255), (255, 241, 118), (255, 183, 77), (255, 112, 67), (236, 64, 122), (171, 71, 188), (92, 107, 192), (41, 182, 246), (38, 230, 180), (255, 214, 0)]),
    dict(fond=((.12, .03, .07), (.25, .06, .14), (.07, .02, .04)), halo=(1, .3, .4),
         billes=[(255, 255, 255), (255, 205, 210), (255, 138, 128), (255, 82, 82), (255, 145, 0), (255, 214, 0), (174, 234, 0), (0, 230, 118), (0, 184, 212), (213, 0, 249)]),
    dict(fond=((.03, .09, .06), (.05, .20, .13), (.02, .05, .03)), halo=(.3, 1, .6),
         billes=[(255, 255, 255), (178, 255, 89), (0, 230, 118), (0, 191, 165), (0, 176, 255), (83, 109, 254), (170, 0, 255), (255, 64, 129), (255, 145, 0), (255, 238, 88)]),
]
rebond = lambda u: 1 + .45 * math.exp(-7 * u) * math.cos(16 * u) if u >= 0 else 0


# ------------------------------------------------------------------ formes de verre (demi-largeur selon la hauteur)
def demi(forme, y):
    q = np.clip((np.asarray(y, float) - GTOP) / (GBOT - GTOP), 0, 1)      # 0 = bord, 1 = fond
    if forme == "evase":
        return 425 - 185 * q
    if forme == "bol":
        return 425 * np.sqrt(np.maximum(0, 1 - (q * .985) ** 2.6))
    if forme == "vase":
        return 335 + 65 * np.cos(q * 2 * math.pi)
    if forme == "boule":
        return 425 * np.sqrt(np.maximum(0, 1 - ((q * 1.70 - .75) / 1.0) ** 2))
    return 370 + 0 * q


def profil(forme):
    """Contour ouvert du bord gauche au bord droit en passant par le fond."""
    ys = np.linspace(GTOP, GBOT, 2 if forme in ("verre", "evase") else 60)
    d = demi(forme, ys)
    return [(W / 2 - a, y) for a, y in zip(d, ys)] + [(W / 2 + a, y) for a, y in zip(d[::-1], ys[::-1])]


def aire(forme):
    ys = np.linspace(GTOP, GBOT, 400)
    return float(np.mean(2 * demi(forme, ys)) * (GBOT - GTOP))


def lachers(regle):
    return list(zip(T2, [2 ** k for k in range(10)])) if regle == 2 else list(zip(T3, [3 ** k for k in range(7)]))


# ------------------------------------------------------------------ simulation
def simuler(forme, regle, r, graine, fin, vite=True):
    rnd, L = random.Random(graine), lachers(regle)
    sp = pymunk.Space(threaded=False)
    sp.gravity, sp.iterations, sp.collision_slop = (0, 2600), 14, .3
    b = sp.static_body

    def mur(p, q, e, f=.25):
        s = pymunk.Segment(b, p, q, e); s.friction, s.elasticity = f, .35; sp.add(s)
    e, pts = EP / 2, profil(forme)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):                  # paroi décalée vers l'extérieur
        lo = math.hypot(x1 - x0, y1 - y0)
        if lo < 1e-6:
            continue
        nx, ny = -(y1 - y0) / lo * e, (x1 - x0) / lo * e
        mur((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), e)
    mur((-40, -900), (-40, SOL + 40), 40); mur((W + 40, -900), (W + 40, SOL + 40), 40); mur((-80, SOL + 60), (W + 80, SOL + 60), 60)
    naiss, der = [], len(L) - 1
    for k, (t0, n) in enumerate(L):
        dm = 210 if k == der else {1: 0, 2: 30, 3: 30, 4: 60, 8: 80, 9: 80}.get(n, 110)
        par = max(1, int(2 * dm / (2 * r + 3))) if n > 1 else 1
        v = (1150 if vite or k < der else 700) if n > 8 else 500
        for i in range(n):
            rang, col = divmod(i, par)
            m = min(par, n - rang * par)
            naiss.append((t0 + rang * (2 * r + 3) / v, W / 2 + (col - (m - 1) / 2) * (2 * r + 4) + rnd.uniform(-1.5, 1.5), v, k))
    naiss.sort()
    N, nb = len(naiss), int(fin * HZ)
    P = np.full((nb, N, 2), np.nan, np.float32); V = np.full((nb, N, 2), np.nan, np.float32)
    corps, j = [], 0
    for f in range(nb):
        for s in range(SUB):
            t = (f + s / SUB) / HZ
            while j < N and naiss[j][0] <= t:
                _, x, v, k = naiss[j]
                bo = pymunk.Body(1, pymunk.moment_for_circle(1, 0, r)); bo.position = (x, TRAPPE_Y); bo.velocity = (rnd.uniform(-25, 25), v)
                c = pymunk.Circle(bo, r); c.friction, c.elasticity = .22, .42 if vite else .3
                sp.add(bo, c); corps.append(bo); j += 1
            sp.step(1 / HZ / SUB)
        for i, bo in enumerate(corps):
            P[f, i] = bo.position; V[f, i] = bo.velocity
    naiss_t = np.array([q[0] for q in naiss]); K = np.array([q[3] for q in naiss])
    return dict(P=P, V=V, K=K, r=r, fins=np.array([naiss_t[K == k].max() for k in range(der + 1)]))


def dehors(P, forme):
    """[image, bille] : la bille est tombée à côté du verre (centre hors de la paroi, sous le bord)."""
    x, y = P[..., 0], P[..., 1]
    with np.errstate(invalid="ignore"):
        return np.nan_to_num((np.abs(x - W / 2) > demi(forme, y) + EP) & (y > GTOP + 4)).astype(bool)


def essai(a):
    forme, regle, fin_voulue, r, graine = a
    L = lachers(regle); T = L[-1][0]; avant = sum(n for _, n in L[:-1])
    if fin_voulue == "deborde":                                   # test court : plein à ras bord avant le dernier lâcher, sans perte
        S = simuler(forme, regle, r, graine, T)
        if dehors(S["P"], forme).any():
            return None
        y = S["P"][-1, :avant, 1]
        return a if np.sort(y)[int(avant * .03)] - r < GTOP + 22 else None
    S = simuler(forme, regle, r, graine, T + 5.5, vite=False)
    n = int(dehors(S["P"], forme)[-1].sum())
    d = dehors(S["P"], forme).any(1)
    if d.any() and np.argmax(d) / HZ < T:
        return None
    y = S["P"][-1][~dehors(S["P"][-1:], forme)[0], 1]
    ras = np.sort(y)[int(len(y) * .02)] - r < GTOP + 12           # il faut que ce soit serré
    return a if ras and (n == 0 if fin_voulue == "tient" else 1 <= n <= 12) else None


def chercher(forme, regle, fin_voulue, numero):
    """Essaie des tailles de billes de la plus grosse à la plus petite ; garde la première vraie partie qui convient."""
    L = lachers(regle); N = sum(n for _, n in L) - (L[-1][1] if fin_voulue == "deborde" else 0)
    base = math.sqrt(aire(forme) / (math.pi * N))
    essais = [(forme, regle, fin_voulue, round(base * math.sqrt(d / 1000), 2), numero * 100 + g)
              for d in range(930, 760, -6) for g in range(2)]
    with Pool(min(8, os.cpu_count() or 2)) as p:
        for res in p.imap(essai, essais, 1):
            if res:
                p.terminate()
                return res
    raise RuntimeError(f"aucune partie trouvée : {forme} x{regle} {fin_voulue}")


# ------------------------------------------------------------------ temps vidéo (ralenti au premier débordement)
class Temps:
    def __init__(s, S, forme, regle, fin):
        s.L = lachers(regle); s.fin = fin; T = s.L[-1][0]
        d = dehors(S["P"], forme); s.nb_dehors = int(d[-1].sum())
        s.db = float(np.argmax(d.any(1)) / HZ) if d.any() else None
        s.r0, s.rd, s.rv = (s.db - .12, .45, .35) if s.db else (1e9, .45, .35)
        s.plus = s.rd / s.rv - s.rd
        s.a, s.k, s.b = 1.5, 1.0, 1e9; s.b = s.vid(T) - 1.2                 # 15 s max (Chahine, 29/12) : milieu accéléré, début et fin à vitesse normale
        brut = (s.vid(s.db) + .1 if fin == "deborde" else s.vid(T + 3.3)) + 2.2
        s.k = max(1.0, (s.b - s.a) / (14.8 - s.a - (brut - s.b))); s.total = s.court(brut)
        s.tv = [s.vid(t) for t, _ in s.L]; s.finv = [s.vid(float(t)) for t in S["fins"]]
        s.annonce = s.vid(s.db) + .1 if fin == "deborde" else s.vid(T + 3.3)
        s.att = s.finv[-2] + .55                                  # début de l'attente, avant le dernier lâcher

    def court(s, v):
        return v if v < s.a else s.a + (v - s.a) / s.k if v < s.b else s.a + (s.b - s.a) / s.k + v - s.b

    def jeu(s, v):
        c = s.a + (s.b - s.a) / s.k
        v = v if v < s.a else s.a + (v - s.a) * s.k if v < c else s.b + v - c
        if v < s.r0: return v
        if v < s.r0 + s.rd / s.rv: return s.r0 + (v - s.r0) * s.rv
        return v - s.plus

    def vid(s, g):
        return s.court(g if g < s.r0 else s.r0 + (g - s.r0) / s.rv if g < s.r0 + s.rd else g + s.plus)


# ------------------------------------------------------------------ image
_c = {}


def texte(s, t, coul=(255, 255, 255), cont=9):
    k = (s, t, coul)
    if k not in _c:
        m = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 8, 8)); m.select_font_face("Bangers"); m.set_font_size(t)
        e = m.text_extents(s); w, h = int(e.width + 4 * cont + 20), int(e.height + 4 * cont + 24)
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(im); c.select_font_face("Bangers"); c.set_font_size(t)
        c.set_line_join(cairo.LINE_JOIN_ROUND); x, y = (w - e.width) / 2 - e.x_bearing, (h - e.height) / 2 - e.y_bearing
        for dy, col in ((8, (0, 0, 0, .55)), (0, (.04, .03, .09, 1))):
            c.move_to(x, y + dy); c.text_path(s); c.set_source_rgba(*col); c.set_line_width(cont * 2); c.stroke_preserve(); c.fill()
        c.move_to(x, y); c.text_path(s); c.set_source_rgb(*(q / 255 for q in coul)); c.fill()
        _c[k] = im
    return _c[k]


def poser(c, s, x, y, e=1., al=1., rot=0):
    if al <= 0 or e <= 0:
        return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(e, e)
    c.set_source_surface(s, -s.get_width() / 2, -s.get_height() / 2); c.paint_with_alpha(al); c.restore()


def bille(col, R):
    q = 3; n = int(R * 2 + 6) * q; s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(s); m, r = n / 2, R * q
    r0, g0, b0 = [v / 255 for v in col]
    g = cairo.RadialGradient(m - r * .35, m - r * .4, r * .1, m, m, r)
    g.add_color_stop_rgb(0, *(v + (1 - v) * .55 for v in (r0, g0, b0))); g.add_color_stop_rgb(.45, r0, g0, b0); g.add_color_stop_rgb(1, r0 * .42, g0 * .42, b0 * .5)
    c.arc(m, m, r, 0, 7); c.set_source(g); c.fill()
    c.save(); c.translate(m - r * .36, m - r * .45); c.rotate(-.6); c.scale(r * .3, r * .17); c.arc(0, 0, 1, 0, 7); c.restore(); c.set_source_rgba(1, 1, 1, .85); c.fill()
    o = cairo.ImageSurface(cairo.FORMAT_ARGB32, n // q, n // q); d = cairo.Context(o); d.scale(1 / q, 1 / q)
    d.set_source_surface(s); d.get_source().set_filter(cairo.FILTER_BEST); d.paint()
    return o


class Dessin:
    def __init__(s, S, forme, regle, fin, pal):
        s.S, s.forme, s.regle, s.fin, s.pal, s.T = S, forme, regle, fin, PALETTES[pal], Temps(S, forme, regle, fin)
        s.R = float(S["r"]); n = len(s.T.L); s.coul = s.pal["billes"][:n - 1] + [s.pal["billes"][9]]
        s.billes = [bille(c, s.R) for c in s.coul]; s.pts = profil(forme); s.fond = s._fond()
        s.exterieur = []                                          # contour décalé d'une demi-épaisseur, pour le trait du verre
        for i, (x, y) in enumerate(s.pts):
            (xa, ya), (xb, yb) = s.pts[max(0, i - 1)], s.pts[min(len(s.pts) - 1, i + 1)]
            if forme in ("verre", "evase"):
                s.exterieur.append((x + (-EP / 2 if x < W / 2 else EP / 2), y + (EP / 2 if y > GTOP else 0)))
            else:
                lo = math.hypot(xb - xa, yb - ya) or 1
                s.exterieur.append((x - (yb - ya) / lo * EP / 2, y + (xb - xa) / lo * EP / 2))

    def _fond(s):
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(im); a, b, d = s.pal["fond"]
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *a); g.add_color_stop_rgb(.6, *b); g.add_color_stop_rgb(1, *d); c.set_source(g); c.paint()
        g = cairo.RadialGradient(W / 2, 1100, 50, W / 2, 1100, 900); g.add_color_stop_rgba(0, *s.pal["halo"], .28); g.add_color_stop_rgba(1, *s.pal["halo"], 0); c.set_source(g); c.paint()
        l = max(200, float(demi(s.forme, GBOT))) + EP
        g = cairo.LinearGradient(0, GBOT, 0, SOL); g.add_color_stop_rgb(0, *(q * 1.3 + .12 for q in b)); g.add_color_stop_rgb(1, *(q * .8 for q in b))
        if s.forme in ("bol", "boule"):                           # petit pied qui épouse le fond arrondi
            c.move_to(W / 2 - 150, GBOT - 25); c.line_to(W / 2 + 150, GBOT - 25); c.line_to(W / 2 + l, GBOT + EP + 14); c.line_to(W / 2 - l, GBOT + EP + 14); c.close_path(); c.set_source(g); c.fill()
        c.rectangle(W / 2 - l, GBOT + EP, 2 * l, SOL - GBOT); c.set_source(g); c.fill()
        return im

    def image(s, v):
        T, P, V, K, R = s.T, s.S["P"], s.S["V"], s.S["K"], s.R
        der = len(T.L) - 1; f = min(T.jeu(v) * HZ, len(P) - 1.001); i = int(f); a = f - i
        A, B = P[i], P[i + 1]; pos = np.where(np.isnan(A), np.nan, A * (1 - a) + B * a)
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(im)
        k = max(j for j, t in enumerate(T.tv) if v >= t - 1e-6); u = v - T.tv[k]
        z = 1.0
        if T.att < v < T.tv[der]: q = (v - T.att) / (T.tv[der] - T.att); z = 1 + .07 * q * q * (3 - 2 * q)
        elif v >= T.tv[der]: z = 1 + .07 * math.exp(-5 * (v - T.tv[der]))
        sx = sy = 0; am = {0: 13 if s.fin == "deborde" else 7, 1: 8, 2: 5, 3: 3}.get(der - k, 0)
        if am: am *= math.exp(-1.3 * abs(u - .6)); sx, sy = am * math.sin(v * 71), am * math.cos(v * 57)
        c.set_source_rgb(*s.pal["fond"][0]); c.paint()
        c.save(); c.translate(W / 2 + sx, 760 + sy); c.scale(z, z); c.translate(-W / 2, -760)
        c.set_source_surface(s.fond, 0, 0); c.paint()

        def trace(p):
            c.new_path()
            for q in p: c.line_to(*q)
        trace(s.pts); c.close_path(); c.set_source_rgba(.7, .8, 1, .07); c.fill()
        ok = np.flatnonzero(~np.isnan(pos[:, 0])); m = s.billes[0].get_width() / 2
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(R * 1.5)
        for j in ok[np.hypot(*V[i][ok].T) > 700]:
            x, y = pos[j]; vx, vy = V[i, j]; c.move_to(x, y); c.line_to(x - vx * .022, y - vy * .022)
            c.set_source_rgba(*(q / 255 for q in s.coul[K[j]]), .28); c.stroke()
        for j in ok:
            c.set_source_surface(s.billes[K[j]], pos[j, 0] - m, pos[j, 1] - m); c.paint()
        n = len(ok); plein = min(1, n / (len(K) if s.fin != "deborde" else (K < der).sum())); danger = plein ** 1.5
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        trace(s.exterieur); c.set_line_width(EP + 16); c.set_source_rgba(.6, .75, 1, .14); c.stroke_preserve()
        c.set_line_width(EP); c.set_source_rgba(.80, .90, 1, .80); c.stroke()
        for cote, dx, w, al in ((-1, 28, 14, .20), (-1, 52, 5, .16), (1, 26, 7, .14)):          # reflets
            c.new_path()
            for y in np.linspace(GTOP + 50, GTOP + 480, 25): c.line_to(W / 2 + cote * (float(demi(s.forme, y)) - dx), y)
            c.set_line_width(w); c.set_source_rgba(1, 1, 1, al); c.stroke()
        pul = .5 + .5 * math.sin(v * (5 + 9 * danger)); col = (1, .85 - .72 * danger, .2); l = float(demi(s.forme, GTOP))
        c.set_dash([26, 18]); c.move_to(W / 2 - l, GTOP); c.line_to(W / 2 + l, GTOP)
        c.set_line_width(16); c.set_source_rgba(*col, .12 + .25 * danger * pul); c.stroke_preserve(); c.set_line_width(5); c.set_source_rgba(*col, .9); c.stroke(); c.set_dash([])
        c.rectangle(W / 2 - 250, TRAPPE_Y - 118, 500, 118); g = cairo.LinearGradient(0, TRAPPE_Y - 118, 0, TRAPPE_Y); b = s.pal["fond"][1]
        g.add_color_stop_rgb(0, *(q * 1.5 + .15 for q in b)); g.add_color_stop_rgb(1, *(q * .9 + .04 for q in b))
        c.set_source(g); c.fill_preserve(); c.set_source_rgb(*(q / 255 for q in s.coul[k])); c.set_line_width(7); c.stroke()
        bascule = T.finv[k] + .55; suiv = k < der and v >= bascule; kk = k + suiv
        poser(c, texte(("NEXT: %d" if suiv else "+%d") % T.L[kk][1], 92, tuple(s.coul[kk])), W / 2, TRAPPE_Y - 60, min(1.35, rebond(v - (bascule if suiv else T.tv[k]))) if v > .4 else 1)
        c.restore()
        if k < der:
            poser(c, texte("EVERY DROP " + ("DOUBLES" if s.regle == 2 else "TRIPLES"), 78, (255, 214, 0)), W / 2, 215); poser(c, texte("WILL IT OVERFLOW?", 112), W / 2, 318)
        else:
            poser(c, texte("WILL IT OVERFLOW?", 112), W / 2, 270)
        poser(c, texte(f"{n:,}" + (" BALL" if n == 1 else " BALLS"), 84), W / 2, GBOT + 118, 1 + .05 * math.exp(-6 * u))
        if v > T.annonce:
            q = v - T.annonce; e, al = 1 + 1.2 * math.exp(-9 * q), min(1, q * 9)
            flash, mot, cm, sous = {"deborde": ((1, .1, .2), "YES!!!", (255, 45, 85), ""), "tient": ((.2, 1, .5), "NOPE!", (0, 230, 118), "NOT A SINGLE BALL"),
                                    "justesse": ((1, .7, .1), "YES!!!", (255, 45, 85), "BY %d BALL%s" % (T.nb_dehors, "" if T.nb_dehors == 1 else "S"))}[s.fin]
            if s.fin == "deborde": al *= max(0, min(1, (2.0 - q) * 3))
            c.set_source_rgba(*flash, .35 * math.exp(-5 * q)); c.paint()
            poser(c, texte(mot, 250, cm, 16), W / 2, 900, e, al, -.07)
            if sous: poser(c, texte(sous, 104, (255, 214, 0), 12), W / 2, 1085, 1, min(1, max(0, q - .35) * 6), -.07)
        return im


_D = None


def _init(npz, args):
    global _D
    d = np.load(npz); _D = Dessin({k: d[k] for k in d.files}, *args)


def _morceau(a):
    nom, f0, f1 = a
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "19", "-threads", "2", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709",
                          "-color_trc", "bt709", "-pix_fmt", "yuv420p", nom], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(bytes(_D.image(f / FPS).get_data()))
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg a échoué sur " + nom)
    return nom


# ------------------------------------------------------------------ son
def sonner(S, T, wav, graine, ton):
    from scipy.io import wavfile
    from scipy.signal import butter, sosfilt
    SR = 48000; N = int(T.total * SR); rng = np.random.default_rng(graine)
    bus = {k: np.zeros((N + SR * 4, 2)) for k in ("billes", "grave", "mus")}
    P, V, K = S["P"], S["V"], S["K"]; der = len(T.L) - 1
    tt = lambda d: np.arange(int(d * SR)) / SR
    hz = lambda m: 440 * 2 ** ((m + ton - 69) / 12)
    filt = lambda x, f, k="low": sosfilt(butter(2, f, k, fs=SR, output="sos"), x)

    def mettre(b, x, t, g=1., pan=0.):
        i = int(t * SR)
        if 0 <= i < N:
            bus[b][i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2); bus[b][i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2)
    cache = {}

    def verre(m):
        if m not in cache:
            t = tt(.35); f = hz(m)
            x = np.sin(2 * np.pi * f * t) * np.exp(-t * 13) + .35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 28) + .15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 60)
            x[:96] *= np.linspace(0, 1, 96); cache[m] = x
        return cache[m]
    note = lambda d: [60, 63, 65, 67, 70][d % 5] + 12 * (d // 5)
    dv = np.diff(V, axis=0); dv[..., 1] -= 2600 / HZ; ch = np.nan_to_num(np.hypot(dv[..., 0], dv[..., 1])); nb = (~np.isnan(P[..., 0])).sum(1)
    for f in range(len(ch)):                                      # tintements : saut de vitesse d'une image à l'autre = vrai choc
        j = np.flatnonzero(ch[f] > 260)
        for q in j[np.argsort(-ch[f][j])][:4]:
            fo = min(1, ch[f, q] / 1500) ** 1.3
            mettre("billes", verre(note(int(K[q]) + int(rng.integers(0, 3)) + 3)), T.vid(f / HZ) + rng.uniform(0, .007),
                   .5 * fo / (1 + .012 * min(511, nb[f])) ** .5, float(np.clip((P[f, q, 0] - 540) / 800, -.7, .7)))
    for k, t in enumerate(T.tv):                                  # chaque lâcher : coup grave + souffle, de plus en plus fort
        w = 9 - (der - k); a = .25 + .06 * w + (.35 if k == der else 0); d = .35 + .09 * w; u = tt(d + .3); n = T.finv[k] - t
        mettre("grave", np.sin(2 * np.pi * (45 * u + 60 / 22 * (1 - np.exp(-22 * u)))) * np.exp(-u * 5 / d), t, a)
        if T.L[k][1] > 12:
            u = tt(n + .5); mettre("grave", filt(rng.normal(size=len(u)), [500, 5000], "band") * np.minimum(1, u * 12) * np.minimum(1, (n + .5 - u) * 3), t, .05 + .012 * w)
        if k < der:
            for i in range(3): mettre("mus", verre(note(k + 2 * i) + 12), t + i * .06, .16)
    suite = [[36, 36, 39, 34], [36, 32, 34, 36], [36, 39, 32, 34]][graine % 3]; b, i = 0., 0
    while b < T.total - .1:
        if b < T.att or T.tv[der] <= b < (T.annonce if T.fin != "deborde" else 1e9) + 9:
            w = 9 - (der - max(j for j, x in enumerate(T.tv) if b >= x - 1e-6)); u = tt(.23); f = hz(suite[int(b // 2) % 4])
            mettre("mus", filt(2 * ((f * u) % 1) - 1, 160 + 130 * w) * np.exp(-u * 9) * np.minimum(1, u * 400), b, .16 + .018 * w)
            if w >= 5 and i % 2 == 0: u = tt(.25); mettre("grave", np.sin(2 * np.pi * (48 * u + 110 / 40 * (1 - np.exp(-40 * u)))) * np.exp(-u * 14), b, .4)
        b += .25; i += 1
    b = T.att + .05
    while b < T.tv[der] - .2:                                     # attente : battements de cœur + montée
        for d, g in ((0, .8), (.17, .55)): u = tt(.22); mettre("grave", np.sin(2 * np.pi * 58 * u) * np.exp(-u * 16), b + d, g)
        b += .62
    d = T.tv[der] - T.att; u = tt(d); f = 110 * 2 ** (2 * (u / d) ** 2)
    mettre("mus", np.sin(2 * np.pi * np.cumsum(f) / SR) * (u / d) ** 2.2 + .3 * filt(rng.normal(size=len(u)), 3000, "high") * (u / d) ** 3, T.att, .16)
    v = T.annonce; u = tt(2.2)
    mettre("grave", np.sin(2 * np.pi * (36 * u + 90 / 12 * (1 - np.exp(-12 * u)))) * np.exp(-u * 2.2), v, .9)
    mettre("grave", filt(rng.normal(size=len(u)), 2500, "high") * np.exp(-u * 3), v, .12)
    for m in ((60, 64, 67, 72, 76) if T.fin == "tient" else (60, 63, 67, 72, 75)):
        u = tt(2.5); mettre("mus", filt(2 * ((hz(m) * u) % 1) - 1, 2600) * np.exp(-u * 1.5) * np.minimum(1, u * 60), v, .08)
    mix = (bus["billes"] * .9 + bus["grave"] * .75 + bus["mus"])[:N]
    mix[-int(.12 * SR):] *= np.linspace(1, 0, int(.12 * SR))[:, None]
    mix = np.tanh(mix / np.abs(mix).max() * 2.0); wavfile.write(wav, SR, (mix / np.abs(mix).max() * .9 * 32767).astype(np.int16))


def assembler(out):
    """Bannière « follow » sur les 2 dernières secondes, gain FIXE vers -14 LUFS (loudnorm écrasait le moment fort)."""
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out + "_v.mp4"], capture_output=True, text=True, check=True).stdout) - 2.0
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out + ".wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    gain = -14.0 - float(m[m.rindex("I:"):].split()[1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out + "_v.mp4", "-i", out + ".wav", "-loop", "1", "-i", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "bande_follow.png"), "-filter_complex",
                    f"[0:v][2:v]overlay=x=(W-w)/2:y='1300+(H-1300)*pow(1-min(1,max(0,(t-{d:.2f})/0.3)),3)':enable='gte(t,{d:.2f})':shortest=1:format=yuv420,format=yuv420p[v];"
                    f"[1:a]volume={gain:.2f}dB,alimiter=limit=0.8:level=false:attack=2:release=60[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".mp4"], check=True)


# ------------------------------------------------------------------ textes (jamais la réponse dans le titre)
TITRES = ["Will It Overflow?", "Every Drop {M}... Will It Overflow?", "{N} Balls vs One {V}", "Can This {V} Hold {N} Balls?", "1 Ball. Then It {M}. Will It Overflow?",
          "How Many Drops Until It Overflows?", "This {V} Is Almost Full... One Drop Left"]
NOMS = dict(verre="Glass", evase="Bucket", bol="Bowl", vase="Vase", boule="Fishbowl")
QUESTIONS = ["Which drop did you think would do it? 👇", "Be honest: did you guess right? 👇", "What shape should we fill next? 👇", "Guess the number of balls BEFORE the last drop 👇",
             "Doubles or triples next time? You decide 👇", "At which drop did you get nervous? 👇"]
MENTION = "Made with code and AI tools. The ball physics are a real simulation."
TAGS = [["#shorts", "#satisfying", "#simulation", "#physics", "#oddlysatisfying"], ["#shorts", "#willitoverflow", "#satisfying", "#balls", "#simulation"],
        ["#shorts", "#oddlysatisfying", "#physics", "#marbles", "#satisfying"]]


def choix(numero):
    """Forme, règle, fin et couleurs tournent à des rythmes différents : pas deux vidéos de suite identiques."""
    return FORMES[numero % 5], REGLES[numero % 3], FINS[numero % 7], (numero // 2) % 4


def generer(numero, sortie):
    os.makedirs(sortie, exist_ok=True)
    forme, regle, fin, pal = choix(numero); ep = "EP%03d" % numero; out = os.path.join(sortie, ep); rnd = random.Random(numero * 7919 + 13)
    for fin in [fin] + [f for f in ("deborde", "tient") if f != fin]:   # secours : une autre fin plutôt qu'une vidéo en moins
        try:
            _, _, _, r, graine = chercher(forme, regle, fin, numero)
            break
        except RuntimeError as exc:
            print(exc, file=sys.stderr)
    else:
        raise RuntimeError(f"aucune partie trouvée pour {ep}")
    S = simuler(forme, regle, r, graine, lachers(regle)[-1][0] + 5.5, vite=fin == "deborde")
    T = Temps(S, forme, regle, fin); npz = out + "_sim.npz"; np.savez(npz, **S)
    N = int(T.total * FPS); morceaux = [(out + f"_m{i:02d}.mp4", a, min(N, a + 60)) for i, a in enumerate(range(0, N, 60))]
    with Pool(min(8, os.cpu_count() or 2), _init, (npz, (forme, regle, fin, pal))) as p:
        attente = p.map_async(_morceau, morceaux, 1)
        sonner(S, T, out + ".wav", numero, (numero * 5) % 7 - 3)
        noms = attente.get()
    with open(out + "_l.txt", "w", encoding="utf-8") as f:
        f.write("".join(f"file '{os.path.basename(n)}'\n" for n in noms))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", out + "_l.txt", "-c", "copy", out + "_v.mp4"], check=True)
    assembler(out)
    for f in noms + [out + "_l.txt", out + "_v.mp4", out + ".wav", npz]:
        os.remove(f)
    t_min = round(T.tv[-1] - .3, 2)                               # couverture : plein, juste avant le dernier lâcher
    for nom, filtre in ((out + ".jpg", "scale=320:-2"), (out + "_couverture.jpg", "scale=720:-2")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t_min), "-i", out + ".mp4", "-frames:v", "1", "-vf", filtre, "-q:v", "4", nom], check=True)
    total = len(S["K"]); titre = rnd.choice(TITRES if fin == "deborde" else TITRES[:-1]).format(   # le dernier titre n'est vrai que pour un verre déjà plein
        M="Doubles" if regle == 2 else "Triples", N=f"{total:,}", V=NOMS[forme]); q = rnd.choice(QUESTIONS)
    texte_ = f"{q}\n\n{MENTION}"
    meta = dict(id=ep, titre=titre, legende=texte_, youtube_description=texte_, hashtags=list(rnd.choice(TAGS)), test=False, miniature_s=t_min,
                sondage=dict(question=q, choix=[], ligne=q, commentaire=q),
                _info=dict(scenario="billes", forme=forme, regle=regle, fin=fin, palette=pal, rayon=r, graine=graine, billes=total, tombees=T.nb_dehors, duree=round(T.total, 1)))
    json.dump(meta, open(out + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return meta


if __name__ == "__main__":
    print(json.dumps(generer(int(sys.argv[1]), sys.argv[2])["_info"], ensure_ascii=False))
