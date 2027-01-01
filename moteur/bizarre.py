"""Moteur commun des concepts « loufoques » (voir idees.py) : physique pymunk, dessin cairo, son synthétisé, textes à l'écran.
Une scène = une fonction qui prépare le décor et renvoie sa mise à jour, appelée 60 fois par seconde."""
import json
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np
import pymunk

import billes
from billes import FPS, H, PALETTES, W, poser, rebond

SUB, SR = 4, 48000
BLANC, JAUNE, ROUGE, VERT, BLEU, ROSE, ORANGE, VIOLET, NOIR, GRIS = (255, 255, 255), (255, 214, 0), (255, 45, 85), (0, 230, 118), (41, 150, 255), (255, 100, 180), \
    (255, 130, 20), (150, 90, 255), (25, 20, 35), (150, 155, 170)
MENTION = "Made with code and AI tools. Everything you see is simulated."
MAXI = 27.0                                                       # une scène doit finir avant (secondes)


MINIATURE = dict(peinture=.36, gelee=.37, roues=.44, boulet=.64)      # part du temps jusqu'au résultat

def rgb(c, col, a=1.0):
    c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, a)


def texte(s, t, coul=BLANC, cont=9):
    if len(billes._c) > 80:
        billes._c.clear()
    return billes.texte(s, t, tuple(coul), cont)


def rond(c, x, y, r, col, a=1.0):
    c.arc(x, y, max(r, .1), 0, 7); rgb(c, col, a); c.fill()


def poly(c, pts, col, a=1.0, trait=None, ep=4):
    c.new_path()
    for p in pts: c.line_to(*p)
    c.close_path(); rgb(c, col, a)
    if trait: c.fill_preserve(); rgb(c, trait); c.set_line_width(ep); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    else: c.fill()


def ligne(c, pts, col, ep, a=1.0):
    c.new_path()
    for p in pts: c.line_to(*p)
    c.set_line_width(ep); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); rgb(c, col, a); c.stroke()


def ovale(c, x, y, rx, ry, col, a=1.0, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(max(rx, .1), max(ry, .1)); c.arc(0, 0, 1, 0, 7); c.restore(); rgb(c, col, a); c.fill()


def volume(c, r, col):
    """Boule brillante centrée en 0,0."""
    q = [v / 255 for v in col]; g = cairo.RadialGradient(-r * .35, -r * .4, r * .1, 0, 0, r)
    g.add_color_stop_rgb(0, *(v + (1 - v) * .5 for v in q)); g.add_color_stop_rgb(.5, *q); g.add_color_stop_rgb(1, *(v * .5 for v in q))
    c.arc(0, 0, r, 0, 7); c.set_source(g); c.fill(); ovale(c, -r * .36, -r * .48, r * .26, r * .14, BLANC, .7, -.6)


def yeux(c, r, y=-.12, e=.34, t=.24, humeur="", regard=(0, 0)):
    for k in (-1, 1):
        if humeur == "mort":
            ligne(c, [(k * e * r - r * .13, (y - .13) * r), (k * e * r + r * .13, (y + .13) * r)], NOIR, r * .08); ligne(c, [(k * e * r + r * .13, (y - .13) * r), (k * e * r - r * .13, (y + .13) * r)], NOIR, r * .08)
            continue
        g = t * (1.35 if humeur == "peur" else 1)
        rond(c, k * e * r, y * r, g * r, BLANC); rond(c, k * e * r + regard[0] * r * .08, y * r + regard[1] * r * .08, r * (.09 if humeur == "peur" else .13), NOIR)
        if humeur == "mechant": ligne(c, [(k * (e - .2) * r, (y - .16) * r), (k * (e + .22) * r, (y - .38) * r)], NOIR, r * .09)


def bete(c, r, nom, humeur=""):
    """Animaux et personnages ronds, dessinés par le code."""
    if nom == "vache":
        for k in (-1, 1): poly(c, [(k * .45 * r, -.75 * r), (k * .85 * r, -1.25 * r), (k * .75 * r, -.6 * r)], (235, 220, 180)); ovale(c, k * r * 1.02, -r * .4, r * .32, r * .17, (90, 60, 50), 1, k * .3)
        volume(c, r, (245, 245, 245)); ovale(c, -r * .5, -r * .35, r * .32, r * .4, (50, 42, 48)); ovale(c, r * .55, r * .05, r * .2, r * .3, (50, 42, 48)); ovale(c, 0, r * .5, r * .6, r * .36, (255, 170, 180))
        for k in (-1, 1): ovale(c, k * r * .22, r * .48, r * .07, r * .1, (170, 80, 95))
        yeux(c, r, -.18, .36, .22, humeur)
    elif nom == "canard":
        poly(c, [(-.7 * r, .2 * r), (-1.45 * r, -.25 * r), (-.8 * r, .6 * r)], (255, 190, 0)); volume(c, r, (255, 214, 20)); ovale(c, .85 * r, .15 * r, .48 * r, .2 * r, (255, 120, 0)); yeux(c, r, -.22, .3, .22, humeur)
    elif nom == "chat":
        for k in (-1, 1): poly(c, [(k * .2 * r, -.85 * r), (k * .85 * r, -1.45 * r), (k * .95 * r, -.3 * r)], (240, 140, 50)); poly(c, [(k * .42 * r, -.85 * r), (k * .78 * r, -1.2 * r), (k * .82 * r, -.5 * r)], (255, 190, 190))
        volume(c, r, (250, 155, 60)); ovale(c, 0, .38 * r, .36 * r, .26 * r, (255, 235, 210)); poly(c, [(-.1 * r, .2 * r), (.1 * r, .2 * r), (0, .34 * r)], (255, 110, 130))
        for k in (-1, 1):
            for j in (-.08, .08): ligne(c, [(k * .3 * r, (.36 + j) * r), (k * 1.1 * r, (.32 + 2.5 * j) * r)], BLANC, r * .035)
        yeux(c, r, -.15, .38, .25, humeur)
    elif nom == "pingouin":
        for k in (-1, 1): ovale(c, k * r * .38, r * .98, r * .3, r * .14, ORANGE); ovale(c, k * r * .98, r * .15, r * .18, r * .5, (20, 28, 50), 1, -k * .35)
        volume(c, r, (38, 48, 80)); ovale(c, 0, r * .25, r * .62, r * .68, BLANC); yeux(c, r, -.25, .28, .2, humeur); poly(c, [(-.17 * r, 0), (.17 * r, 0), (0, .26 * r)], ORANGE)
    elif nom == "cochon":
        for k in (-1, 1): poly(c, [(k * .3 * r, -.8 * r), (k * .8 * r, -1.2 * r), (k * .85 * r, -.45 * r)], (240, 120, 150))
        volume(c, r, (255, 155, 180)); ovale(c, 0, .3 * r, .36 * r, .26 * r, (240, 110, 145)); yeux(c, r, -.2, .36, .22, humeur)
        for k in (-1, 1): ovale(c, k * .13 * r, .3 * r, .06 * r, .1 * r, (150, 50, 80))
    elif nom == "elephant":
        for k in (-1, 1): ovale(c, k * r * 1.05, -r * .1, r * .5, r * .65, (125, 135, 160)); ovale(c, k * r * 1.05, -r * .1, r * .32, r * .45, (190, 150, 170))
        volume(c, r, (150, 160, 185)); ligne(c, [(0, .1 * r), (.04 * r, .6 * r), (.2 * r, .95 * r), (.45 * r, .9 * r)], (125, 135, 160), r * .28); yeux(c, r, -.2, .4, .2, humeur)
    elif nom == "souris":
        for k in (-1, 1): rond(c, k * r * .75, -r * .8, r * .55, (165, 160, 170)); rond(c, k * r * .75, -r * .8, r * .33, (255, 180, 190))
        volume(c, r, (190, 185, 195)); rond(c, 0, .3 * r, .14 * r, ROSE); yeux(c, r, -.15, .36, .23, humeur)
    elif nom == "baleine":
        poly(c, [(-.8 * r, 0), (-1.5 * r, -.6 * r), (-1.35 * r, .1 * r), (-1.5 * r, .5 * r)], (40, 100, 190)); volume(c, r, (60, 130, 225)); ovale(c, .1 * r, .55 * r, .72 * r, .38 * r, (215, 235, 255)); yeux(c, r, -.15, .42, .18, humeur)
    elif nom == "chien":
        volume(c, r, (200, 150, 100))
        for k in (-1, 1): ovale(c, k * r * .92, -r * .15, r * .25, r * .6, (120, 75, 45), 1, -k * .2)
        ovale(c, 0, .38 * r, .42 * r, .32 * r, (245, 225, 200)); ovale(c, 0, .2 * r, .16 * r, .12 * r, NOIR); yeux(c, r, -.2, .34, .22, humeur)
    elif nom == "oeuf":
        c.save(); c.scale(.82, 1.12); volume(c, r, (255, 238, 215)); c.restore(); yeux(c, r, -.1, .27, .18, humeur); ovale(c, 0, .32 * r, .1 * r, (.16 if humeur == "peur" else .05) * r, NOIR)
    elif nom == "bonhomme":
        volume(c, r, (235, 245, 255)); rond(c, 0, -r * 1.35, r * .68, (245, 250, 255)); poly(c, [(0, -1.4 * r), (.75 * r, -1.25 * r), (0, -1.15 * r)], ORANGE)
        for k in (-1, 1): rond(c, k * r * .24, -r * 1.55, r * .09, NOIR)
        c.rectangle(-.5 * r, -2.1 * r, r, r * .16); c.rectangle(-.33 * r, -2.6 * r, .66 * r, .55 * r); rgb(c, NOIR); c.fill()
    elif nom == "poisson":
        poly(c, [(-.7 * r, 0), (-1.55 * r, -.6 * r), (-1.55 * r, .6 * r)], ORANGE)


class Scene:
    def __init__(s, graine, pal):
        s.rnd = random.Random(graine); s.pal = PALETTES[pal]; s.coul = s.pal["billes"][1:]
        s.sp = pymunk.Space(threaded=False); s.sp.gravity = (0, 1800); s.sp.iterations = 14; s.sp.collision_slop = .3
        s.t = 0.0; s.formes, s.part, s.sons, s.chocs, s.popups = [], [], [], [], []
        s.compteur, s.fin, s.t_fin, s.secousse, s.flash, s.cam = "", None, None, 0.0, None, 0.0
        s.derriere = s.devant = s.choc = None                     # accroches de dessin et de réaction aux chocs
        s.tension, s.duree_fin, s.muet = 0.0, 2.8, False
        s.sp.on_collision(None, None, begin=s._debut)

    def _debut(s, arb, sp, data):
        a, b = arb.shapes
        if a.sensor or b.sensor: v = 0
        else: v = (a.body.velocity - b.body.velocity).length
        p = arb.contact_point_set.points
        s.chocs.append((a, b, v, p[0].point_a if p else a.body.position))

    # --- création
    def _ajout(s, sh, col, des, el, fr, note):
        sh.elasticity, sh.friction = el, fr; sh.col, sh.des, sh.note, sh.vif = col, des, note, True
        if not hasattr(sh, "trainee"): sh.trainee, sh.sprite = False, None
        s.formes.append(sh); return sh

    def balle(s, x, y, r, col=None, v=(0, 0), el=.5, fr=.4, m=None, des=None, note=None, tourne=True, trainee=False):
        m = m or r * r * .003; b = pymunk.Body(m, pymunk.moment_for_circle(m, 0, r) if tourne else float("inf")); b.position, b.velocity = (x, y), v
        sh = pymunk.Circle(b, r); s.sp.add(b, sh); sh.trainee = trainee; sh.sprite = None
        return s._ajout(sh, col or s.rnd.choice(s.coul), des, el, fr, s.rnd.randrange(8) if note is None else note)

    def boite(s, x, y, w, h, col=None, v=(0, 0), el=.2, fr=.6, m=None, des=None, note=0, rot=0, fixe=False, rayon=2):
        if fixe: b = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        else: m = m or w * h * .003 / math.pi; b = pymunk.Body(m, pymunk.moment_for_box(m, (w, h)))
        b.position, b.velocity, b.angle = (x, y), v, rot; sh = pymunk.Poly.create_box(b, (w - 2 * rayon, h - 2 * rayon), rayon); s.sp.add(b, sh); sh.wh = (w, h)
        return s._ajout(sh, col or s.rnd.choice(s.coul), des, el, fr, note)

    def mur(s, p, q, e=8, col=(200, 225, 255), el=.5, fr=.5, body=None, visible=True):
        sh = pymunk.Segment(body or s.sp.static_body, p, q, e); s.sp.add(sh); s._ajout(sh, col, None, el, fr, None); sh.vif = visible; return sh

    def cadre(s, x0, y0, x1, y1, el=1.0, fr=0, e=8, haut=True):
        P = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        return [s.mur(P[i], P[(i + 1) % 4], e, el=el, fr=fr) for i in range(4 if haut else 3)]

    def retirer(s, sh):
        if sh not in s.formes: return
        s.formes.remove(sh); b = sh.body; s.sp.remove(sh)
        if b is not s.sp.static_body and not b.shapes:
            for j in list(b.constraints): s.sp.remove(j)
            if b in s.sp.bodies: s.sp.remove(b)

    def rayon(s, sh, r):
        sh.unsafe_set_radius(r); m = r * r * .003; sh.body.mass = m; sh.body.moment = pymunk.moment_for_circle(m, 0, r) if sh.body.moment != float("inf") else float("inf")

    # --- effets
    def son(s, genre, g=1.0, note=0): s.sons.append((s.t, genre, g, note))

    def eclats(s, x, y, col, n=14, v=500, r=8):
        for _ in range(n):
            a, q = s.rnd.uniform(0, 6.283), s.rnd.uniform(.3, 1) * v; s.part.append([x, y, q * math.cos(a), q * math.sin(a) - v * .3, s.rnd.uniform(.4, 1) * r, s.rnd.uniform(.4, .9), col])

    def popup(s, txt, x, y, col=JAUNE, t=80): s.popups.append([s.t, txt, x, y, col, t])

    def finir(s, mot, col=ROUGE, sous=""):
        if s.fin is None:
            s.fin, s.t_fin = (mot, col, sous), s.t; s.flash = (s.t, col); s.secousse = max(s.secousse, 14); s.son("final", 1.0, 1 if col == VERT else 0)

    # --- avance
    def avancer(s, maj):
        cp = s.compteur; deja = s.fin is not None; maj()
        if deja: s.compteur = cp                                  # le compteur se fige avec le résultat
        F = [(b, b.force) for b in s.sp.bodies if b.force.length > 0]   # pymunk oublie les forces après chaque pas : on les remet
        for k in range(SUB):
            if k:
                for b, f in F: b.force = f
            s.sp.step(1 / FPS / SUB)
        ch, s.chocs = s.chocs, []; n = 0
        for a, b, v, p in sorted(ch, key=lambda q: -q[2]):
            if not s.muet and n < 4 and v > 170:
                nt = a.note if a.note is not None else b.note
                if nt is not None: s.sons.append((s.t, "tint", min(1, v / 1400) ** 1.2 * .5, nt)); n += 1
            if s.choc and a in s.formes and b in s.formes: s.choc(a, b, v, p)
        for q in s.part: q[0] += q[2] / FPS; q[1] += q[3] / FPS; q[3] += 1500 / FPS; q[5] -= 1 / FPS
        s.part = [q for q in s.part if q[5] > 0][-500:]; s.popups = [q for q in s.popups if s.t - q[0] < .9][-12:]
        s.secousse *= .9; s.t += 1 / FPS

    # --- dessin
    def forme(s, c, sh):
        b = sh.body
        if isinstance(sh, pymunk.Segment):
            p, q = b.local_to_world(sh.a), b.local_to_world(sh.b); ligne(c, [p, q], sh.col, sh.radius * 2 + 12, .15); ligne(c, [p, q], sh.col, sh.radius * 2); return
        x, y = b.position
        if isinstance(sh, pymunk.Circle) and sh.trainee:
            vx, vy = b.velocity; ligne(c, [(x, y), (x - vx * .045, y - vy * .045)], sh.col, sh.radius * 1.4, .28)
        if isinstance(sh, pymunk.Circle) and sh.des is None:
            r = sh.radius
            if sh.sprite is None or sh.sprite[0] != (r, sh.col): sh.sprite = ((r, sh.col), s._sprite(r, sh.col))
            im = sh.sprite[1]; m = im.get_width() / 2; c.set_source_surface(im, x - m, y - m); c.paint(); return
        c.save(); c.translate(x, y); c.rotate(b.angle)
        if sh.des: sh.des(c, sh)
        else:
            w, h = sh.wh; poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], sh.col, 1, tuple(int(v * .45) for v in sh.col), 4)
            rgb(c, BLANC, .22); c.rectangle(-w / 2 + 4, -h / 2 + 4, w - 8, max(3, h * .18)); c.fill()
        c.restore()

    _sp = {}

    def _sprite(s, r, col):
        k = (round(r, 1), tuple(col))
        if k not in s._sp:
            if len(s._sp) > 400: s._sp.clear()
            s._sp[k] = billes.bille(col, r)
        return s._sp[k]

    def _fond(s):
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(im); g = cairo.LinearGradient(0, 0, 0, H)
        for p, q in zip((0, .6, 1), s.pal["fond"]): g.add_color_stop_rgb(p, *q)
        c.set_source(g); c.paint(); g = cairo.RadialGradient(W / 2, 1050, 50, W / 2, 1050, 900); g.add_color_stop_rgba(0, *s.pal["halo"], .28); g.add_color_stop_rgba(1, *s.pal["halo"], 0); c.set_source(g); c.paint(); return im

    def image(s, l1, l2):
        if not hasattr(s, "_f"): s._f = s._fond()
        im = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(im); c.set_source_surface(s._f, 0, 0); c.paint()
        c.save(); c.translate(s.secousse * math.sin(s.t * 71), s.secousse * math.cos(s.t * 57) - s.cam)
        if s.derriere: c.save(); s.derriere(c); c.restore()
        for sh in s.formes:
            if sh.vif: s.forme(c, sh)
        if s.devant: c.save(); s.devant(c); c.restore()
        for x, y, _, _, r, v, col in s.part: rond(c, x, y, r * min(1, v * 3), col, min(1, v * 2))
        for t0, txt, x, y, col, t in s.popups: u = s.t - t0; poser(c, texte(txt, t, col), min(max(x, 160), W - 160), y - 90 * u, min(1.3, rebond(u)), min(1, (.9 - u) * 4))
        c.restore()
        if s.cam > 1:                                             # le décor défile sous le titre : bande sombre pour rester lisible
            g = cairo.LinearGradient(0, 0, 0, 520); g.add_color_stop_rgba(0, .03, .02, .06, .9); g.add_color_stop_rgba(.8, .03, .02, .06, .75); g.add_color_stop_rgba(1, .03, .02, .06, 0); c.set_source(g); c.rectangle(0, 0, W, 520); c.fill()
        for txt, t, col, y in ((l1, 74, JAUNE, 205), (l2, 108, BLANC, 305)):
            g = texte(txt, t, col); poser(c, g, W / 2, y, min(1, 1010 / g.get_width()))
        if s.compteur: g = texte(s.compteur, 78); poser(c, g, W / 2, 412, min(1, 1000 / g.get_width()))
        if s.flash and s.t - s.flash[0] < .6: rgb(c, s.flash[1], .35 * math.exp(-6 * (s.t - s.flash[0]))); c.paint()
        if s.fin and s.t > s.t_fin + .1:
            q = s.t - s.t_fin - .1; g = texte(s.fin[0], 200, s.fin[1], 16); e = min(1, 1000 / g.get_width())
            poser(c, g, W / 2, 900, e * (1 + 1.2 * math.exp(-9 * q)), min(1, q * 9), -.06)
            if s.fin[2]: g = texte(s.fin[2], 100, JAUNE, 12); poser(c, g, W / 2, 1065, min(1, 980 / g.get_width()), min(1, max(0, q - .3) * 6), -.06)
        return im


# ------------------------------------------------------------------ son
def sonner(s, wav, graine):
    from scipy.io import wavfile
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(graine); tot = s.t; N = int(tot * SR); mix = np.zeros(N + SR * 4); mus = np.zeros(N + SR * 4)
    tt = lambda d: np.arange(int(d * SR)) / SR
    ton = (graine * 5) % 7 - 3; hz = lambda m: 440 * 2 ** ((m + ton - 69) / 12); gam = [[0, 3, 5, 7, 10], [0, 2, 4, 7, 9], [0, 2, 3, 7, 8]][graine % 3]
    note = lambda d: 60 + gam[int(d) % 5] + 12 * (int(d) // 5)
    filt = lambda x, f, k="low": sosfilt(butter(2, f, k, fs=SR, output="sos"), x)
    bruit = lambda d: rng.normal(size=int(d * SR)); timbre = graine % 4; cache = {}

    def glisse(f0, f1, d, k=8.): u = tt(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-k * u)) / SR)

    def faire(genre, n):
        if genre == "tint":
            u = tt(.32); f = hz(note(n) + 6)
            x = (np.sin(2 * np.pi * f * u) * np.exp(-u * 13) + .35 * np.sin(2 * np.pi * f * [2.76, 4, 2, 3][timbre] * u) * np.exp(-u * 26)) if timbre < 3 else np.sign(np.sin(2 * np.pi * f * u)) * np.exp(-u * 18) * .35
        elif genre == "pop": u = tt(.12); x = glisse(300 + 60 * n, 900 + 90 * n, .12, 30) * np.exp(-u * 32)
        elif genre == "boum": u = tt(.9); x = glisse(150, 38, .9, 14) * np.exp(-u * 4.5) + .35 * filt(bruit(.9), 900) * np.exp(-u * 8)
        elif genre == "crac": u = tt(.35); x = filt(bruit(.35), 2200, "high") * np.exp(-u * 16) * .6 + .3 * np.sin(2 * np.pi * 3100 * u) * np.exp(-u * 20) + .2 * np.sin(2 * np.pi * 4270 * u) * np.exp(-u * 14)
        elif genre == "plouf": u = tt(.4); x = glisse(700, 180, .4, 9) * np.exp(-u * 9) * .5 + filt(bruit(.4), 1400) * np.exp(-u * 12) * .5
        elif genre == "souffle": u = tt(.7); x = filt(bruit(.7), [400, 3500], "band") * np.sin(np.pi * u / .7) ** 2 * .6
        elif genre == "bip": u = tt(.09); x = np.sin(2 * np.pi * (880 + 110 * n) * u) * np.minimum(1, (.09 - u) * 60) * .5
        elif genre == "coeur": u = tt(.4); x = np.sin(2 * np.pi * 58 * u) * np.exp(-u * 16) + np.concatenate([np.zeros(int(.17 * SR)), (np.sin(2 * np.pi * 58 * u) * np.exp(-u * 16))])[:len(u)] * .7
        elif genre == "miam": u = tt(.16); x = filt(np.sign(np.sin(2 * np.pi * np.cumsum(180 + 160 * np.sin(u * 40)) / SR)), 1200) * np.exp(-u * 12) * .6
        elif genre == "final":
            u = tt(2.4); x = glisse(126, 36, 2.4, 12) * np.exp(-u * 2.2) * 1.3 + filt(bruit(2.4), 2500, "high") * np.exp(-u * 3) * .14
            for m in ((60, 64, 67, 72, 76) if n else (60, 63, 67, 72, 75)): x = x + filt(2 * ((hz(m) * u) % 1) - 1, 2600) * np.exp(-u * 1.5) * np.minimum(1, u * 60) * .1
        x[:60] *= np.linspace(0, 1, 60); return x
    dens = {}
    for t, genre, g, n in s.sons:
        i = int(t * SR)
        if i >= N: continue
        k = (genre, int(n)); q = int(t * 15); dens[q] = dens.get(q, 0) + 1
        if k not in cache: cache[k] = faire(genre, n)
        x = cache[k]; mix[i:i + len(x)] += x * g * (1 if genre == "final" else 1 / math.sqrt(dens[q])) * (1 if genre != "tint" else .8)
    suite = [[36, 36, 39, 34], [36, 32, 34, 36], [36, 41, 43, 36], [36, 34, 32, 34]][graine % 4]; pas = [.25, .2143, .2308][graine % 3]; b, i = 0., 0
    motif = [[1, 1, 1, 1, 1, 1, 1, 1], [1, 0, 1, 1, 0, 1, 1, 0], [1, 0, 0, 1, 0, 0, 1, 0], [1, 1, 0, 1, 1, 0, 1, 1]][(graine // 2) % 4]
    fin = s.t_fin or tot
    while b < tot - .1:
        o = min(1, b / max(fin, 1)); j = int(b * SR)
        if motif[i % 8] and not fin - .35 < b < fin:
            u = tt(.23); f = hz(suite[(i // 8) % 4]); x = filt(2 * ((f * u) % 1) - 1, 200 + 1100 * o) * np.exp(-u * 9) * np.minimum(1, u * 400); mus[j:j + len(x)] += x * (.17 + .12 * o)
        if i % 4 == 0 and o > .2: u = tt(.25); x = glisse(160, 48, .25, 40) * np.exp(-u * 14); mus[j:j + len(x)] += x * .4
        if i % 4 == 2 and o > .45: u = tt(.06); x = filt(bruit(.06), 6000, "high") * np.exp(-u * 60); mus[j:j + len(x)] += x * .12
        b += pas; i += 1
    d = min(4., fin * .4); u = tt(d); j = int((fin - d) * SR); x = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * (u / d) ** 2)) / SR) * (u / d) ** 2.4 * .14; mus[j:j + len(x)] += x
    x = (mix + mus)[:N]; x[-int(.12 * SR):] *= np.linspace(1, 0, int(.12 * SR)); x = np.tanh(x / np.abs(x).max() * 2.0)
    wavfile.write(wav, SR, (np.repeat((x / np.abs(x).max() * .9)[:, None], 2, 1) * 32767).astype(np.int16))


# ------------------------------------------------------------------ fabrication
def jouer(fn, graine, pal, l1="", l2="", ecrire=None, vues=None):
    """Joue une scène jusqu'au bout. ecrire(image) reçoit chaque image ; sinon on ne fait que vérifier (rapide)."""
    s = Scene(graine, pal); maj = fn(s); f = 0; s.avancer(maj)
    while s.t < MAXI and not (s.fin and s.t > s.t_fin + s.duree_fin):
        if ecrire and (vues is None or f in vues): ecrire(s.image(l1, l2))
        s.avancer(maj); f += 1
    return s


CIBLE, TETE, QUEUE, APRES, ACCEL = 14.8, 1.5, 2.0, 2.2, 2.4   # vidéo de 15 s : début, chute et résultat à vitesse normale, seul le milieu accélère


class Rythme:
    """Temps du jeu -> temps de la vidéo."""
    def __init__(r, fin, total):
        r.fin = fin; r.total = min(total, fin + APRES); m = max(.01, fin - TETE - QUEUE)
        r.k = min(ACCEL, max(1.0, m / max(.1, CIBLE - TETE - QUEUE - (r.total - fin)))); r.b = fin - QUEUE; r.duree = r.vid(r.total)

    def vid(r, t):
        if t <= TETE: return t
        if t <= r.b: return TETE + (t - TETE) / r.k
        return TETE + (r.b - TETE) / r.k + t - r.b

    def images(r):
        """Numéros des images du jeu à garder."""
        out, f, n = [], 0, 0
        for f in range(int(r.total * FPS)):
            if r.vid(f / FPS) * FPS >= n - 1e-6: out.append(f); n += 1
        return out


def temps_mort(fn, g, pal, l1, l2):
    """Secondes au début où rien ne bouge à l'écran (3 s au plus) : coupées, la vidéo commence sur l'action (Chahine, 29/12)."""
    import numpy as np
    avant, bouge, n = [None], [], [0]

    def voir(im):
        h, l = H // 120 * 120, W // 120 * 120; a = np.ndarray((H, W, 4), np.uint8, bytes(im.get_data()))[:h, :l, :3].mean(2, dtype=np.float32).reshape(h // 12, 12, l // 12, 12).mean((1, 3))
        if avant[0] is not None and np.abs(a - avant[0]).reshape(a.shape[0] // 10, 10, a.shape[1] // 10, 10).mean((1, 3)).max() > 4: bouge.append(n[0])
        avant[0] = a; n[0] += 1
    pas = FPS // 15; jouer(fn, g, pal, l1, l2, voir, set(range(0, 3 * FPS, pas)))
    vrai = next((b for i, b in enumerate(bouge) if sum(b <= x < b + 5 for x in bouge[i:]) >= 3), 0)      # un vrai mouvement dure ; un sursaut d'une image ne compte pas
    return max(0, vrai - 1) * pas / FPS


def convient(s): return s.fin is not None and s.t < MAXI and s.t >= 9.5


def generer(numero, sortie, cle):
    """Fabrique l'épisode numero avec l'idée « cle »."""
    import idees
    fn, l1, l2, titres, questions = idees.IDEES[cle]; os.makedirs(sortie, exist_ok=True); ep = "EP%03d" % numero; out = os.path.join(sortie, ep); pal = numero % 4
    meilleur, vus = None, 0
    for g in range(numero * 100, numero * 100 + 60):              # on garde la première vraie partie qui se termine dans les temps
        s = jouer(fn, g, pal)
        if convient(s):
            ry = Rythme(s.t_fin, s.t)
            if meilleur is None or ry.k < meilleur[0].k: meilleur = (ry, g)
            if ry.k <= 1.35: break                                # presque à vitesse normale : on la garde
            vus += 1
            if vus >= 12: break                                   # la moins accélérée des 12
    if meilleur is None: raise RuntimeError("aucune partie correcte pour " + cle)
    ry, g = meilleur; mort = temps_mort(fn, g, pal, l1, l2)
    if mort: ry = Rythme(ry.fin - mort, ry.total - mort)
    saut = round(mort * FPS)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "19", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-pix_fmt", "yuv420p", out + "_v.mp4"], stdin=subprocess.PIPE)
    s = jouer(fn, g, pal, l1, l2, lambda im: p.stdin.write(bytes(im.get_data())), {f + saut for f in ry.images()}); p.stdin.close()
    if p.wait(): raise RuntimeError("ffmpeg a échoué")
    s.sons = [(ry.vid(t - mort), a, b, c) for t, a, b, c in s.sons if t >= mort]; s.t_fin, s.t = ry.vid(s.t_fin - mort), ry.duree
    sonner(s, out + ".wav", numero); billes.assembler(out)
    for f in (out + "_v.mp4", out + ".wav"): os.remove(f)
    # miniature (Chahine, 01/01) : le moment critique juste avant le résultat ; plus tôt quand la suite donnerait la réponse
    t_min = round(max(1.0, s.t_fin * MINIATURE.get(cle, .88)), 2)
    for nom, filtre in ((out + ".jpg", "scale=320:-2"), (out + "_couverture.jpg", "scale=720:-2")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t_min), "-i", out + ".mp4", "-frames:v", "1", "-vf", filtre, "-q:v", "4", nom], check=True)
    rnd = random.Random(numero * 7919 + 13); q = rnd.choice(questions) + " 👇"; leg = f"{q}\n\n{MENTION}"
    meta = dict(id=ep, titre=rnd.choice(titres), legende=leg, youtube_description=leg, hashtags=list(rnd.choice(billes.TAGS[:1] + billes.TAGS[2:])), test=False, miniature_s=t_min,
                sondage=dict(question=q, choix=[], ligne=q, commentaire=q),
                _info=dict(scenario="bizarre", idee=cle, graine=g, palette=pal, resultat=" / ".join(x for x in (s.fin[0], s.fin[2]) if x), duree=round(s.t, 1)))
    json.dump(meta, open(out + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return meta


if __name__ == "__main__":
    print(json.dumps(generer(int(sys.argv[1]), sys.argv[2], sys.argv[3])["_info"], ensure_ascii=False))
