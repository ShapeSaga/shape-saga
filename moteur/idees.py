"""Les 30 concepts loufoques de Shape Saga. Chaque fonction prépare une scène et renvoie sa mise à jour (60 fois par seconde).
Le résultat n'est jamais écrit d'avance : il sort de la simulation (graine différente = histoire différente)."""
import math

import cairo
import pymunk

from bizarre import (BLANC, BLEU, FPS, GRIS, H, JAUNE, NOIR, ORANGE, ROSE, ROUGE, VERT, VIOLET, W, bete, ligne, ovale, poly, rgb, rond, texte, poser, volume, yeux)

DT = 1 / FPS
hyp = math.hypot


def perso(nom, humeur=""): return lambda c, sh: bete(c, sh.radius, nom, getattr(sh, "humeur", humeur))


def vitesse(sh, v):
    """Garde une vitesse constante (mondes sans gravité)."""
    q = sh.body.velocity; n = q.length or 1; sh.body.velocity = q * (v / n) if n > 1 else (v, 0)


def anneau(s, x, y, R, trou, col, n=48, e=7, el=1.0):
    """Cercle creux avec une ouverture (trou = angle en radians), sur un corps qui peut tourner."""
    b = pymunk.Body(body_type=pymunk.Body.KINEMATIC); b.position = (x, y); s.sp.add(b); a = [trou / 2 + (2 * math.pi - trou) * i / n for i in range(n + 1)]
    segs = [s.mur((R * math.cos(p), R * math.sin(p)), (R * math.cos(q), R * math.sin(q)), e, col, el, 0, b) for p, q in zip(a, a[1:])]
    for g in segs: g.vif = False
    b.R, b.trou, b.col, b.e, b.segs = R, trou, col, e, segs; return b


def dessin_anneau(c, b):
    x, y = b.position; a = b.angle
    for ep, al in ((b.e * 2 + 14, .16), (b.e * 2, 1)): c.new_path(); c.arc(x, y, b.R, a + b.trou / 2, a + 2 * math.pi - b.trou / 2); c.set_line_width(ep); c.set_line_cap(cairo.LINE_CAP_ROUND); rgb(c, b.col, al); c.stroke()


# ================================================================== 1-10
def trou_noir(s):
    s.sp.gravity = (0, 0); X0, X1, Y0, Y1 = 60, 1020, 500, 1640
    s.mur((X0, Y0), (400, Y0), el=1, fr=0); s.mur((680, Y0), (X1, Y0), el=1, fr=0); s.cadre(X0, Y0, X1, Y1, haut=False)
    B = [s.balle(s.rnd.uniform(110, 970), s.rnd.choice([s.rnd.uniform(560, 860), s.rnd.uniform(1280, 1580)]), 15, v=(s.rnd.uniform(-430, 430), s.rnd.uniform(-430, 430)), el=1, fr=0) for _ in range(150)]
    e = dict(R=30., mange=0, sauf=0); s.trou = e; cx, cy = 540, 1070

    def maj():
        for b in list(B):
            x, y = b.body.position; d = hyp(x - cx, y - cy) or 1
            if y < Y0 - 20: B.remove(b); s.retirer(b); e["sauf"] += 1; s.popup("ESCAPED!", x, Y0 + 60, VERT, 70); s.son("pop", .6, 6); continue
            if d < e["R"] + 4: B.remove(b); s.retirer(b); e["mange"] += 1; e["R"] = math.sqrt(e["R"] ** 2 + 620); s.son("miam", .5); continue
            a = 1100 * e["R"] / d ** 1.15 * (1 + s.t / 12); b.body.velocity += (((cx - x) - .45 * (cy - y)) / d * a * DT, ((cy - y) + .45 * (cx - x)) / d * a * DT); q = b.body.velocity.length
            if q > 1100: b.body.velocity *= 1100 / q
        s.compteur = f"EATEN: {e['mange']}   ESCAPED: {e['sauf']}"
        if not B: s.finir("BURP." if e["sauf"] else "NOTHING LEFT", ROUGE, f"ONLY {e['sauf']} ESCAPED" if e["sauf"] else "IT ATE EVERYTHING")
        if s.fin: e["R"] += 3

    def fond(c):
        R = e["R"]
        for i in range(7):
            c.save(); c.translate(cx, cy); c.rotate(s.t * (2.2 - i * .22) + i); c.scale(1, .72 + .03 * i); c.arc(0, 0, R * (1.15 + .17 * i), 0, 4.4); c.restore(); rgb(c, [(255, 160, 40), (255, 90, 120), (170, 90, 255)][i % 3], .55 - .06 * i); c.set_line_width(R * .13); c.stroke()
        rond(c, cx, cy, R, (0, 0, 0)); c.arc(cx, cy, R, 0, 7); rgb(c, (255, 200, 120)); c.set_line_width(4); c.stroke()
        c.save(); c.translate(cx, cy); yeux(c, R, -.1, .33, .2, "mechant"); c.restore()
    s.derriere = fond; return maj


def trop_gros(s):
    s.sp.gravity = (0, 700); cx, cy = 540, 1060; gap = s.rnd.uniform(88, 112); A = [anneau(s, cx, cy, R, 2 * math.asin(gap / R), s.coul[i % 9]) for i, R in enumerate(range(180, 480, 58))]
    for i, a in enumerate(A): a.angular_velocity = (1.25 - .1 * i) * (-1) ** i; a.angle = s.rnd.uniform(0, 6)
    b = s.balle(cx, cy, 17, JAUNE, (s.rnd.choice([-1, 1]) * 330, -250), 1.0, 0, tourne=False, trainee=True); b.des = lambda c, sh: (volume(c, sh.radius, JAUNE), yeux(c, sh.radius, humeur="peur" if sh.radius > 48 else "")); e = dict(d=0., n=0)

    def choc(p, q, v, pt):
        if s.t - e["d"] > .16: e["d"] = s.t; e["n"] += 1; s.rayon(b, min(b.radius + .5, 90)); s.son("pop", .25, min(9, e["n"] // 5))
    s.choc = choc

    def maj():
        x, y = b.body.position; d = hyp(x - cx, y - cy)
        if b.body.velocity.length < 800: vitesse(b, 1000)
        if b.body.velocity.length > 1300: vitesse(b, 1200)
        while A and d > A[0].R + 6:
            a = A.pop(0); s.son("crac", .8)
            for k in range(26): t = k * .24; s.eclats(cx + a.R * math.cos(t), cy + a.R * math.sin(t), a.col, 2, 300, 9)
            for g in list(a.segs): s.retirer(g)
            s.secousse = 9
        s.compteur = f"RINGS LEFT: {len(A)}"
        if not A and s.fin is None: s.finir("FREE!!!", VERT, f"AFTER {e['n']} BOUNCES")
        elif A and s.fin is None and (b.radius > 72 or s.t > 23): s.finir("TOO FAT!" if b.radius > 45 else "NOT TODAY", ROUGE, f"STUCK WITH {len(A)} RING{'S' if len(A) > 1 else ''} LEFT")
    s.derriere = lambda c: [dessin_anneau(c, a) for a in A]; return maj


def hydre(s):
    s.sp.gravity = (0, 1100); cx, cy, R = 540, 1050, 440; a = anneau(s, cx, cy, R, s.rnd.uniform(1.0, 1.25), BLANC, 64, 9); a.angular_velocity = .9; a.angle = s.rnd.uniform(0, 6); B = []; e = dict(n=0, m=2)
    def neuf(): B.append(s.balle(cx + s.rnd.uniform(-60, 60), cy + s.rnd.uniform(-60, 60), 17, v=(s.rnd.uniform(-450, 450), s.rnd.uniform(-450, 100)), el=1.0, fr=0))
    neuf(); neuf(); neuf()

    def maj():
        for b in list(B):
            x, y = b.body.position
            if hyp(x - cx, y - cy) > R + 30 and b.vif is True: b.vif = 2; e["n"] += 1; s.son("pop", .5, min(12, e["n"] // 8)); [neuf() for _ in range(2)]
            if y > 2050 or not -80 < x < 1160: B.remove(b); s.retirer(b)
        dedans = sum(b.vif is True for b in B); e["m"] = max(e["m"], dedans); s.compteur = f"{dedans} BALLS"
        if dedans >= 160: s.finir("OUT OF CONTROL", ROUGE, f"{e['n']} ESCAPED. {dedans} INSIDE.")
    s.derriere = lambda c: dessin_anneau(c, a); s.duree_fin = 2.4; return maj


def popcorn(s):
    x0, x1, y0, y1 = 190, 890, 960, 1520; col = (190, 200, 215); s.mur((x0, y0), (x0, y1), 14, col, .2); s.mur((x1, y0), (x1, y1), 14, col, .2); s.mur((x0, y1), (x1, y1), 14, col, .2)
    s.mur((-10, 1690), (1090, 1690), 10, (90, 80, 120), .3); s.mur((-12, 300), (-12, 1700), 12, visible=False); s.mur((1092, 300), (1092, 1700), 12, visible=False); G, e = [], dict(n=0, pr=.0, tenu=None)
    lourd = s.rnd.uniform(10, 34); ouv = s.rnd.uniform(2, 14)
    lid = s.boite(540, 940, 760, 36, (220, 60, 70), m=lourd, fr=.4, rayon=6, des=lambda c, sh: (poly(c, [(-380, 18), (-330, -26), (330, -26), (380, 18)], (225, 60, 75), 1, (120, 25, 40), 5), rond(c, 0, -44, 26, (60, 40, 50))))

    def des(c, sh):
        r = sh.radius
        if sh.pop:
            for k in range(5): rond(c, .52 * r * math.cos(k * 1.257), .52 * r * math.sin(k * 1.257), .56 * r, (255, 250, 235) if k % 2 else (255, 240, 205))
            rond(c, 0, 0, r * .5, (255, 252, 242)); ovale(c, .1 * r, .15 * r, .2 * r, .14 * r, (240, 190, 90))
        else: ovale(c, 0, 0, r * .85, r * 1.05, (240, 165, 40)); ovale(c, -r * .25, -r * .4, r * .22, r * .25, (255, 225, 140))
    for i in range(120): b = s.balle(s.rnd.uniform(230, 850), s.rnd.uniform(1300, 1500), 13, el=.3, des=des); b.pop = False; b.g = 13; G.append(b)

    def maj():
        e["pr"] += DT * (.6 + max(0, s.t - 1.5) ** 1.5 * .36)
        while e["pr"] > 1:
            e["pr"] -= 1; L = [b for b in G if not b.pop]
            if L and s.t > 1.2: b = s.rnd.choice(L); b.pop = True; b.g = s.rnd.uniform(29, 29 + ouv); e["n"] += 1; b.body.velocity += (s.rnd.uniform(-250, 250), s.rnd.uniform(-900, -300)); s.son("pop", .8, s.rnd.randrange(9))
        for b in G:
            if b.radius < b.g: s.rayon(b, min(b.g, b.radius + 5)); b.body.mass = .7
        s.compteur = f"POPPED: {e['n']} / 120"; x, y = lid.body.position
        if y < 860 and s.secousse < 3: s.secousse = 4
        if (abs(x - 540) > 200 or y > 1200 or y < 760 or abs(lid.body.angle) > .45) and s.fin is None: s.finir("LID: GONE", ROUGE, f"IT TOOK {e['n']} POPS")
        if e["n"] == 120 and s.fin is None:
            e["tenu"] = e["tenu"] or s.t
            if s.t - e["tenu"] > 2.5: s.finir("THE LID HELD!", VERT, "BARELY")

    def feu(c):
        for i in range(12): f = 60 + 40 * math.sin(s.t * 11 + i * 2.1); poly(c, [(230 + i * 56, 1690), (258 + i * 56, 1640 - f), (290 + i * 56, 1690)], ORANGE if i % 2 else JAUNE, .9)
    s.derriere = feu; return maj


def boulet(s):
    s.mur((-100, 1640), (1180, 1640), 20, (110, 100, 150), .1, .8); px, py, L = 520, 520, 960; br = []; lourd = s.rnd.uniform(.003, .02); colle = s.rnd.uniform(.5, 1.1)
    for j in range(17):
        for i in range(7 if j % 2 else 6): br.append(s.boite(400 + i * 62 + (0 if j % 2 else 31), 1601 - j * 38, 60, 37, s.coul[j % 9], fr=colle, el=.05, note=j % 8))
    s.sp.step(1 / 240); e = dict(k=0, t0=1.2, b=None, j=None); R = [30, 42, 58, 78, 102, 130, 150]
    for b in br: b.dep = (b.body.position.x, b.body.position.y); b.tombe = False

    def des(c, sh): volume(c, sh.radius, (75, 80, 100)); yeux(c, sh.radius, humeur="mechant")

    def maj():
        if s.t >= e["t0"] and s.fin is None and e["k"] < 7:
            if e["b"]: s.eclats(*e["b"].body.position, GRIS, 16); s.retirer(e["b"])
            r = R[e["k"]]; an = 1.35; e["b"] = s.balle(px - L * math.sin(an), py + L * math.cos(an), r, el=.1, fr=.3, m=r * r * lourd, des=des, note=0); e["j"] = pymunk.PinJoint(s.sp.static_body, e["b"].body, (px, py), (0, 0)); s.sp.add(e["j"]); e["k"] += 1; e["t0"] = s.t + 3.0; s.son("souffle", .7); s.popup(f"HIT {e['k']}", 250, 700, JAUNE, 110)
        n = 0
        for b in br:
            if not b.tombe and hyp(b.body.position.x - b.dep[0], b.body.position.y - b.dep[1]) > 75: b.tombe = True
            n += b.tombe
        s.compteur = f"DESTROYED: {100 * n // len(br)}%"
        if n >= .93 * len(br): s.finir("DEMOLISHED", ROUGE, f"{e['k']} HITS. THE BALL GREW EVERY TIME.")
        elif e["k"] == 7 and s.t > e["t0"]: s.finir("STILL STANDING", VERT, f"ONLY {100 * n // len(br)}% DESTROYED")

    def choc(a, b, v, p):
        if e["b"] in (a, b) and v > 700: s.secousse = min(16, v / 110); s.son("boum", min(1, v / 1800))
    s.choc = choc; s.derriere = lambda c: (e["b"] and ligne(c, [(px, py), e["b"].body.position], GRIS, 9), rond(c, px, py, 18, BLANC)); return maj


def oeuf(s):
    sol = 1600; s.mur((-50, sol), (1130, sol), 16, (150, 120, 220), .25, .8); seuil = s.rnd.uniform(1150, 2050); hs = [90, 170, 280, 410, 560, 730, 900, 1000]; e = dict(k=-1, t=0., b=None, etat="pose", casse=None, vmax=0); metres = [1, 2, 4, 8, 16, 32, 64, 100]

    def choc(a, b, v, p):
        if e["b"] in (a, b) and e["etat"] == "tombe":
            e["vmax"] = max(e["vmax"], v)
            if v > seuil:
                x, y = e["b"].body.position; s.retirer(e["b"]); e["casse"] = (x, sol - 16); e["b"] = None; s.son("crac", 1.3); s.son("plouf", 1); s.eclats(x, sol - 30, (255, 238, 215), 40, 900, 12); s.eclats(x, sol - 30, JAUNE, 40, 700, 12); s.finir("SPLAT.", JAUNE, f"SURVIVED {metres[e['k'] - 1] if e['k'] else 0} M. NOT {metres[e['k']]} M."); e["etat"] = "fin"
            elif v > 200: s.son("boum", v / 2500); s.secousse = v / 200
    s.choc = choc

    def maj():
        if s.fin: return
        if e["etat"] in ("pose", "tombe") and (e["k"] < 0 or (s.t - e["t"] > 1.75)):
            if e["k"] == 7: s.finir("UNBREAKABLE", VERT, "THIS EGG IS NOT NORMAL"); return
            if e["b"]: s.retirer(e["b"])
            e["k"] += 1; h = hs[e["k"]]; e["b"] = s.balle(540, sol - 16 - 88 - h, 78, el=.25, fr=.8, des=perso("oeuf")); e["b"].body.velocity = (0, 0); e["etat"] = "haut"; e["t"] = s.t; s.son("bip", .6, e["k"])
        if e["etat"] == "haut":
            b = e["b"]; b.body.velocity = (0, 0); b.body.position = (540 + (3 if e["k"] > 3 else 0) * math.sin(s.t * 60), sol - 104 - hs[e["k"]]); b.body.angle = 0; b.humeur = "peur" if e["k"] > 2 else ""
            if s.t - e["t"] > .75: e["etat"] = "tombe"; e["t"] = s.t; b.body.angular_velocity = s.rnd.uniform(-1.5, 1.5)
        s.compteur = f"DROP {e['k'] + 1}: {metres[max(0, e['k'])]} METERS"

    def fond(c):
        for k, h in enumerate(hs):
            y = sol - 16 - h; ligne(c, [(90, y), (150, y)], VERT if k < e["k"] else (JAUNE if k == e["k"] else GRIS), 6); poser(c, texte(f"{metres[k]} M", 44, VERT if k < e["k"] else BLANC, 5), 215, y)
        if e["casse"]: x, y = e["casse"]; ovale(c, x, y, 190, 26, BLANC, .9); ovale(c, x + 10, y - 14, 62, 34, JAUNE)
        elif e["b"] and e["etat"] == "haut": x, y = e["b"].body.position; ligne(c, [(1080, y + 114), (620, y + 107)], (255, 205, 170), 44); ligne(c, [(650, y + 107), (450, y + 101)], (255, 205, 170), 26)
    s.derriere = fond; return maj


def toilettes(s):
    s.sp.gravity = (0, 1500); P = [(130, 880), (170, 1080), (290, 1270), (475, 1400), (475, 1660)]; col = (235, 242, 255)
    for q in (P, [(1080 - x, y) for x, y in P]):
        for a, b in zip(q, q[1:]): s.mur(a, b, 13, col, .2, .25)
    s.mur((130, 880), (60, 300), 5, visible=False); s.mur((950, 880), (1020, 300), 5, visible=False); D = []; e = dict(v=0, t=.3, n=0, passe=0, calme=0., tot=0); vagues = [4, 8, 16, 32, 64]; grand = s.rnd.uniform(33, 43)

    def maj():
        if e["v"] < 5 and s.t > e["t"] and e["n"] == 0 and s.fin is None: e["n"] = vagues[e["v"]]; e["v"] += 1; e["t"] = s.t + [2, 2.3, 3, 4, 5][e["v"] - 1]; s.popup(f"+{e['n']} DUCKS", 540, 640, JAUNE, 110); s.son("souffle", 1)
        if e["n"] and int(s.t * 60) % 3 == 0: e["n"] -= 1; e["tot"] += 1; r = s.rnd.uniform(20, grand); D.append(s.balle(s.rnd.uniform(250, 830), 560, r, el=.25, fr=.45, v=(0, 300), des=perso("canard")))
        for b in list(D):
            x, y = b.body.position
            if y > 1330 and abs(x - 540) < 60 and b.vif is True: b.vif = 2; e["passe"] += 1; e["calme"] = s.t; s.son("plouf", .5)
            if y > 2000: D.remove(b); s.retirer(b)
            elif y > 900: d = 1 if math.sin(s.t * 2.2) > 0 else -1; b.body.apply_force_at_world_point((d * 420 * b.body.mass, 0), (x, y))
        s.compteur = f"FLUSHED: {e['passe']} / {e['tot']}"; reste = sum(b.vif is True for b in D)
        if s.fin is None and e["v"] == 5 and e["n"] == 0:
            if reste == 0: s.finir("ALL GONE", VERT, f"{e['passe']} DUCKS FLUSHED")
            elif s.t - max(e["calme"], e["t"] - 4) > 2: s.finir("CLOGGED", ROUGE, f"BY {reste} DUCKS. CALL A PLUMBER.")

    def fond(c):
        poly(c, P + [(1080 - x, y) for x, y in P[::-1]], (90, 190, 255), .22)
        for i in range(5): c.save(); c.translate(540, 1010 + 62 * i); c.scale(1, .22); c.arc(0, 0, 330 - 58 * i, s.t * 5 + i, s.t * 5 + i + 3.6); c.restore(); rgb(c, (170, 225, 255), .6); c.set_line_width(9); c.stroke()
        c.rectangle(90, 1700, 900, 40); rgb(c, col, .15); c.fill()
    s.derriere = fond; s.devant = lambda c: (ovale(c, 540, 872, 455, 34, BLANC, .25), ligne(c, [(90, 872), (190, 872)], BLANC, 34), ligne(c, [(890, 872), (990, 872)], BLANC, 34)); return maj


def chat_verres(s):
    ty = 1080; s.mur((330, ty), (905, ty), 14, (170, 110, 70), .1, .35); s.mur((-50, 1660), (1130, 1660), 16, (110, 90, 150), .1, .8); V = []; n = s.rnd.randint(6, 8); e = dict(casse=0, x=120., cible=0, tap=0.)

    def des(c, sh): w, h = sh.wh; poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2 - 6, h / 2), (-w / 2 + 6, h / 2)], (190, 230, 255), .28, (215, 240, 255), 5); poly(c, [(-w / 2 + 5, -h * .1), (w / 2 - 5, -h * .1), (w / 2 - 9, h / 2 - 5), (-w / 2 + 9, h / 2 - 5)], sh.col, .85); ligne(c, [(-w / 2 + 11, -h * .35), (-w / 2 + 13, h * .25)], BLANC, 4, .6)
    for i in range(n): V.append(s.boite(425 + i * 60, ty - 14 - 48, 54, 96, s.coul[i % 9], fr=.35, el=.05, des=des, note=i))
    patte = s.boite(-60, ty - 60, 420, 58, (250, 155, 60), fixe=True, fr=.2, el=0, rayon=20, des=lambda c, sh: (ligne(c, [(-700, 0), (185, 0)], (250, 155, 60), 62), ligne(c, [(185, 0), (186, 0)], (255, 235, 210), 74), [ligne(c, [(205, k * 15), (217, k * 15)], (200, 110, 40), 5) for k in (-1, 0, 1)]))

    def choc(a, b, v, p):
        for g in (a, b):
            if g in V and g.body.position.y > 1480: V.remove(g); x, y = g.body.position; s.eclats(x, 1630, (200, 235, 255), 26, 800, 10); s.eclats(x, 1630, g.col, 14, 500, 9); s.retirer(g); e["casse"] += 1; s.son("crac", 1.2); s.secousse = 9
    s.choc = choc

    def maj():
        if s.fin: patte.body.velocity = (0, 0); return
        reste = len(V); cyc = s.t % 2.4; lent = reste == 1; v = 0
        if s.t > 1 and cyc < (.8 if not lent else 2.4): v = 210 if not lent else 52
        elif cyc > 2.05 and not lent: v = -34
        if patte.body.position.x > 730: v = 0
        patte.body.velocity = (v, 0); s.compteur = f"BROKEN: {e['casse']} / {n}"
        if not V: s.finir("NO REGRETS", ORANGE, f"ALL {n} GLASSES. ON PURPOSE.")
        elif s.t > 24: s.finir("GOT BORED", VERT, f"{reste} SURVIVED")

    def chat(c):
        c.save(); c.translate(190, 830 + 6 * math.sin(s.t * 2)); q = "mechant" if len(V) <= 1 else ""; bete(c, 170, "chat", q); c.restore()
    s.derriere = lambda c: (chat(c), ligne(c, [(860, ty), (860, 1660)], (130, 80, 50), 26), ligne(c, [(380, ty), (380, 1660)], (130, 80, 50), 26)); return maj


def gelee(s):
    s.sp.gravity = (0, 1500); s.sp.iterations = 25; X, Y, R, N = 540, 600, 118, 24; col = s.rnd.choice([(90, 230, 130), (255, 90, 160), (90, 190, 255), (255, 190, 50)]); trous = [230, 170, 125, 92, 66, s.rnd.choice([44, 54, 64])]; ys = [800, 960, 1120, 1280, 1440, 1600]; e = dict(k=0, t=0.)
    for y, g in zip(ys, trous): s.mur((40, y - 70), (X - g / 2, y), 9, (200, 215, 255), 0, .02); s.mur((1040, y - 70), (X + g / 2, y), 9, (200, 215, 255), 0, .02)
    B = []
    for i in range(N): b = s.balle(X + R * math.cos(i * 2 * math.pi / N), Y + R * math.sin(i * 2 * math.pi / N), 13, col, el=0, fr=.02, m=1, tourne=False); b.filter = pymunk.ShapeFilter(group=1); b.vif = False; B.append(b)
    for i in range(N):
        for k, st in ((1, 1500), (2, 500)): a, b = B[i].body, B[(i + k) % N].body; s.sp.add(pymunk.DampedSpring(a, b, (0, 0), (0, 0), (a.position - b.position).length * .92, st, 14))
    A0 = math.pi * R * R; mou = s.rnd.uniform(.8, 4)

    def maj():
        P = [b.body.position for b in B]; A = abs(sum(P[i - 1].x * P[i].y - P[i].x * P[i - 1].y for i in range(N))) / 2; pr = max(-4000, min(9000, (A0 / max(A, 2000) - 1) * 5200 / mou))
        for i in range(N): a, b = P[i - 1], P[(i + 1) % N]; nx, ny = (b.y - a.y), -(b.x - a.x); l = hyp(nx, ny) or 1; B[i].body.apply_force_at_world_point((nx / l * pr, ny / l * pr), P[i]); B[i].body.velocity *= .996
        yy = sorted(p.y for p in P)
        if e["k"] < 6 and yy[2] > ys[e["k"]] + 5: e["k"] += 1; e["t"] = s.t; s.son("plouf", 1, 0); s.popup("SQUEEZE!", 540, ys[e["k"] - 1] - 40, VERT)
        s.compteur = f"HOLE {min(6, e['k'] + 1)} / 6"
        if e["k"] == 6: s.finir("IT FIT!", VERT, "THROUGH ALL 6 HOLES")
        elif s.t - e["t"] > 5.5 and s.t > 9: s.finir("STUCK", ROUGE, f"HOLE {e['k'] + 1} WAS TOO SMALL")

    def dev(c):
        P = [b.body.position for b in B]; c.new_path(); M = [((P[i].x + P[(i + 1) % N].x) / 2, (P[i].y + P[(i + 1) % N].y) / 2) for i in range(N)]; c.move_to(*M[-1])
        for i in range(N): (x0, y0), (x1, y1), q = c.get_current_point(), M[i], P[i]; c.curve_to(x0 + (q.x - x0) * .67, y0 + (q.y - y0) * .67, x1 + (q.x - x1) * .67, y1 + (q.y - y1) * .67, x1, y1)
        rgb(c, col, .82); c.fill_preserve(); c.set_line_width(24); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke(); cx, cy = sum(p.x for p in P) / N, sum(p.y for p in P) / N; c.save(); c.translate(cx, cy); yeux(c, 85, 0, .36, .26, "peur" if s.t - e["t"] > 1 else ""); c.restore()
    s.devant = dev; return maj


def dominos(s):
    s.sp.gravity = (0, 3000); s.mur((-200, 1600), (1500, 1600), 16, (150, 130, 210), 0, 1.0); ec, fro = s.rnd.uniform(.42, .8), s.rnd.uniform(.05, .9); K = [1.25, 1.35, 1.5, 1.7, 1.95, 2.3]; e = dict(m=-1, t=-9, D=[], ok=0, h=0)

    def manche(k):
        for d in e["D"]: s.retirer(d)
        q = K[k]; h, hh = 38., []
        while len(hh) < 12 and h < 900: hh.append(h); h *= q
        while sum(ec * v for v in hh) > 900: hh.pop()
        x = 540 - sum(ec * v for v in hh) / 2 + 20; D = []
        for i, v in enumerate(hh): D.append(s.boite(x, 1584 - v / 2, max(8, v * .15), v, s.coul[i % 9], fr=fro, el=0, note=min(12, i), rayon=1)); x += ec * v * (1 + q) / 2
        e.update(D=D, m=k, t=s.t, h=hh)

    def maj():
        u = s.t - e["t"]
        if e["m"] < 0 or (e.get("suite") and s.fin is None): e["suite"] = False; manche(e["m"] + 1); return
        D = e["D"]
        if u < .8: s.compteur = f"EACH ONE IS {K[e['m']]}x BIGGER"
        if abs(u - .8) < DT / 2: D[0].body.apply_impulse_at_local_point((D[0].body.mass * 260, 0), (0, -D[0].wh[1] / 2)); s.son("bip", 1, 5)
        if s.fin is None and u > 1.4:
            if abs(D[-1].body.angle) > 1.0: e["ok"] += 1; e["suite"] = u > 1.6; s.secousse = 12; s.son("boum", 1); s.popup("YES", 540, 800, VERT, 160)
            elif u > 6: s.finir("NOT THIS TIME", ROUGE, f"{K[e['m']]}x IS TOO MUCH")
            if e["suite"] and e["m"] == 5: e["suite"] = False; s.finir("ALL OF THEM!", VERT, "EVEN 2.3x BIGGER")
        if e["suite"]: e["suite"] = False; e["att"] = s.t
        if e.get("att") and s.t - e["att"] > .9: e["att"] = None; e["suite"] = True
    base = maj

    def maj2():
        if e.get("att"):
            if s.t - e["att"] > .9: e["att"] = None; e["suite"] = True; base()
        else: base()
    return maj2


# ================================================================== 11-20
def vache_ballons(s):
    s.sp.gravity = (0, 1100); s.mur((-300, 1640), (1380, 1640), 18, (70, 170, 90), .1, 1); m = s.rnd.uniform(34, 62); v = s.balle(540, 1500, 118, el=.1, fr=1, m=m, des=perso("vache")); v.body.moment = 1e6; B, e = [], dict(t=.6, n=0, vol=None)

    def des(c, sh): r = sh.radius; c.save(); c.scale(.92, 1.1); volume(c, r, sh.col); c.restore(); poly(c, [(-7, r * 1.1), (7, r * 1.1), (0, r * .98)], sh.col)

    def maj():
        if s.t > e["t"] and e["vol"] is None and s.fin is None:
            e["t"] = s.t + max(.17, .62 - .012 * e["n"]); e["n"] += 1; b = s.balle(540 + s.rnd.uniform(-160, 160), 1330, 40, el=.4, fr=.1, m=.25, des=des, note=e["n"] % 10); b.body.moment = 1e4; s.sp.add(pymunk.SlideJoint(v.body, b.body, (0, -90), (0, 42), 0, s.rnd.uniform(240, 560))); B.append(b); s.son("pop", .7, e["n"] % 12)
        for b in B:
            b.body.apply_force_at_world_point((s.rnd.uniform(-60, 60), -1650), b.body.position); b.body.velocity *= .985
        v.body.angular_velocity *= .9; v.body.angle *= .97; y = v.body.position.y; s.compteur = f"BALLOONS: {e['n']}"
        if y < 1440 and e["vol"] is None: e["vol"] = s.t; v.humeur = "peur"; s.popup("LIFT OFF!", 540, 1200, VERT, 130); s.son("souffle", 1.3)
        if e["vol"] and (y < 1050 or s.t - e["vol"] > 3): s.finir("COWS CAN FLY", VERT, f"IT TOOK {e['n']} BALLOONS")
    s.derriere = lambda c: [ligne(c, [v.body.local_to_world((0, -90)), b.body.local_to_world((0, 42))], BLANC, 2.5, .6) for b in B]; return maj


def pont(s):
    yb = 1150; s.mur((-20, yb), (150, yb), 20, (120, 160, 110), .1, 1); s.mur((930, yb), (1100, yb), 20, (120, 160, 110), .1, 1); PL, J = [], []; n = 13; lg = 780 / n
    for i in range(n): ya, yc = [yb + 130 * (1 - ((q / n) * 2 - 1) ** 2) for q in (i, i + 1)]; b = s.boite(150 + lg * (i + .5), (ya + yc) / 2, hyp(lg, yc - ya) - 4, 22, rot=math.atan2(yc - ya, lg), col= (185, 125, 75), m=1.2, fr=.9, el=.05); b.filter = pymunk.ShapeFilter(group=2); PL.append(b)
    for i in range(n + 1): a = s.sp.static_body if i == 0 else PL[i - 1].body; b = s.sp.static_body if i == n else PL[i].body; j = pymunk.PivotJoint(a, b, (150 + lg * i, yb + 130 * (1 - ((i / n) * 2 - 1) ** 2))); j.collide_bodies = False; s.sp.add(j); J.append(j)
    s.mur((-10, 400), (-10, yb), 10, visible=False); s.mur((1090, 400), (1090, yb), 10, visible=False)
    L = [("souris", "MOUSE", 26, .5), ("chat", "CAT", 38, 3), ("canard", "FAT DUCK", 44, 6), ("chien", "DOG", 52, 12), ("cochon", "PIG", 62, 25), ("vache", "COW", 78, 55), ("elephant", "ELEPHANT", 100, 130), ("baleine", "WHALE", 130, 300)]
    seuil = s.rnd.choice([38, 60, 95, 160, 270, 420]) * 1.15e4; e = dict(k=-1, t=.5, casse=False, der="")

    def maj():
        if s.fin is None and not e["casse"] and s.t > e["t"] and e["k"] < 7: e["k"] += 1; nom, en, r, m = L[e["k"]]; s.balle(s.rnd.uniform(400, 680), 620, r, el=.05, fr=.9, m=m, des=perso(nom), note=8 - e["k"]); e["t"] = s.t + 2.15; e["der"] = en; s.popup("+ " + en, 540, 560, JAUNE, 110); s.son("bip", 1, 8 - e["k"])
        s.compteur = f"ON THE BRIDGE: {e['k'] + 1}"
        if not e["casse"] and s.t > 1:
            F = [j.impulse * FPS * 4 for j in J]; q = max(F); s.tension = q / seuil
            if q > seuil: i = F.index(q); s.sp.remove(J[i]); J.pop(i); e["casse"] = True; e["tc"] = s.t; s.son("crac", 1.5); s.son("boum", 1); s.eclats(150 + lg * i, yb, (185, 125, 75), 40, 800, 10); s.secousse = 20
        if e["casse"] and s.t - e["tc"] > .45: s.finir("SNAP!", ROUGE, f"THE {e['der']} WAS TOO MUCH")
        if not e["casse"] and e["k"] == 7 and s.t > e["t"] + .5: s.finir("STILL HOLDING", VERT, "EVEN WITH A WHALE")

    def fond(c):
        for x0, x1 in ((-20, 150), (930, 1100)): c.rectangle(x0, yb, x1 - x0, 800); rgb(c, (80, 70, 95)); c.fill()
        for i in range(9): u = i * 135 + 30 * math.sin(s.t * 2 + i); ovale(c, u, 1790, 100, 40, (60, 140, 230), .5)
        c.rectangle(0, 1790, W, 200); rgb(c, (40, 100, 200)); c.fill()
    s.derriere = fond; return maj


def machine_a_laver(s):
    cx, cy, R = 540, 1070, 395; a = anneau(s, cx, cy, R, .215, (200, 215, 235), 60, 11, .3)
    for k in range(4): t = .8 + k * 1.5; s.mur((R * math.cos(t), R * math.sin(t)), ((R - 95) * math.cos(t), (R - 95) * math.sin(t)), 11, (200, 215, 235), .3, .8, a)
    CH, e = [], dict(perdu=0, der=0.)

    def des(c, sh):
        ligne(c, [(-13, -20), (-13, 10), (14, 14)], sh.col, 25); ligne(c, [(-13, -22), (-13, -19)], BLANC, 27); yeux(c, 26, .15, .32, .24)
    for i in range(46): CH.append(s.balle(cx + s.rnd.uniform(-220, 220), cy + s.rnd.uniform(-220, 220), 24, s.coul[i % 9], des=des, el=.3, fr=.8))

    def maj():
        a.angular_velocity = min(3.3, .5 + s.t * .17) * (1 if math.sin(s.t * .8) > -.6 else -1)
        for b in list(CH):
            x, y = b.body.position
            if hyp(x - cx, y - cy) > R + 25: CH.remove(b); b.filter = pymunk.ShapeFilter(mask=0); e["perdu"] += 1; e["der"] = s.t; s.popup("BYE", x, y, JAUNE, 70); s.son("pop", .8, e["perdu"] % 10)
        s.compteur = f"SOCKS LOST: {e['perdu']}"
        if s.t > 18.5 or not CH: s.finir("WASH COMPLETE", BLEU, f"{e['perdu']} SOCKS LOST FOREVER")

    def fond(c):
        x0, y0, w, h = 60, 520, 960, 1130; poly(c, [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)], (235, 238, 245), .95); rond(c, cx, cy, R + 45, (170, 180, 200)); rond(c, cx, cy, R + 4, (35, 60, 110)); ovale(c, cx, cy + 180, R * .85, R * .5, (90, 170, 255), .35)
        rond(c, 180, 590, 34, GRIS); rond(c, 290, 590, 34, ROUGE if math.sin(s.t * 6) > 0 else (120, 40, 50)); dessin_anneau(c, a)
        for g in a.shapes:
            if g not in a.segs and isinstance(g, pymunk.Segment): ligne(c, [a.local_to_world(g.a), a.local_to_world(g.b)], (200, 215, 235), 22)
    s.derriere = fond; return maj


def glouton(s):
    s.sp.gravity = (0, 900); e = dict(R=95., n=0, bouche=0., t=0., boum=None, ou=0.); lim = s.rnd.uniform(370, 440); cy = lambda: 1650 - e["R"]; F = []
    b = pymunk.Body(body_type=pymunk.Body.KINEMATIC); b.position = (540, cy()); corps = pymunk.Circle(b, 60); s.sp.add(b, corps); s._ajout(corps, VERT, None, .5, .3, None); corps.vif = False; s.mur((-50, 1665), (1130, 1665), 14, (120, 100, 170), .4); s.mur((-10, 400), (-10, 1700), 10, visible=False); s.mur((1090, 400), (1090, 1700), 10, visible=False)

    def burger(c, sh): r = sh.radius; ovale(c, 0, r * .55, r, r * .4, (225, 150, 70)); ovale(c, 0, r * .2, r * 1.05, r * .25, (110, 60, 35)); ovale(c, 0, 0, r * 1.1, r * .2, (90, 200, 80)); c.arc(0, -r * .05, r, math.pi, 0); rgb(c, (240, 165, 80)); c.fill()
    def donut(c, sh): r = sh.radius; rond(c, 0, 0, r, sh.col); rond(c, 0, 0, r * .36, (70, 40, 60)); [rond(c, .68 * r * math.cos(k), .68 * r * math.sin(k), r * .09, BLANC) for k in range(6)]
    def pizza(c, sh): r = sh.radius; poly(c, [(-r, -r * .7), (r, -r * .7), (0, r * 1.1)], JAUNE); ligne(c, [(-r, -r * .7), (r, -r * .7)], (190, 110, 50), r * .35); [rond(c, x * r, y * r, r * .17, ROUGE) for x, y in ((-.35, -.25), (.3, -.2), (0, .3))]

    def maj():
        if e["boum"]: return
        if s.t > e["t"] and s.fin is None: e["t"] = s.t + max(.045, .5 - s.t * .032); r = s.rnd.uniform(24, 36); F.append(s.balle(540 + s.rnd.uniform(-1, 1) * min(420, 120 + e["R"]), 500, r, el=.4, des=s.rnd.choice([burger, donut, pizza]), v=(0, 200)))
        R = e["R"]; e["bouche"] *= .88; corps.unsafe_set_radius(max(20, R * .8)); b.position = (540, cy())
        for f in list(F):
            x, y = f.body.position; d = hyp(x - 540, y - cy())
            if d < R + f.radius * .7: F.remove(f); s.retirer(f); e["n"] += 1; e["R"] = math.sqrt(R * R + f.radius ** 2 * 1.45); R = e["R"]; e["bouche"] = 1; s.son("miam", .9, 0)
            else: f.body.velocity += ((540 - x) * 1.6 * DT, 0)
        s.compteur = f"EATEN: {e['n']}"; s.tension = R / lim
        if R > lim * .85: s.secousse = max(s.secousse, 5 * (R / lim - .8) * 5)
        if R > lim:
            e["boum"] = s.t; s.retirer(corps); s.son("boum", 1.5); s.secousse = 28
            for _ in range(130): t = s.rnd.uniform(0, 6.28); q = s.rnd.uniform(0, R); f = s.balle(540 + q * math.cos(t), cy() + q * math.sin(t), s.rnd.uniform(20, 32), el=.5, des=s.rnd.choice([burger, donut, pizza]), v=(1500 * math.cos(t), 1500 * math.sin(t) - 700)); F.append(f)
            s.eclats(540, cy(), VERT, 120, 1500, 22); s.finir("KABOOM", ROUGE, f"SNACK No {e['n']} WAS THE LAST ONE")

    def dess(c):
        if e["boum"]: return
        R = e["R"]; g = R / lim; c.translate(540, cy()); volume(c, R, (int(70 + 185 * max(0, g - .5) * 2), int(215 - 120 * max(0, g - .5) * 2), 110)); yeux(c, R, -.3, .36, .2, "peur" if g > .8 else ""); o = e["bouche"]; ovale(c, 0, R * .28, R * .42, R * (.06 + .27 * o), (90, 15, 30)); ovale(c, 0, R * (.3 + .16 * o), R * .24, R * .12 * o, ROSE)
        for k in (-1, 1): ovale(c, k * R * .68, R * .12, R * .13, R * .09, (255, 120, 130), .7)
    s.derriere = dess; return maj


def boule_neige(s):
    s.sp.gravity = (0, 700); col = (190, 215, 245); R = [((-10, 540), (740, 640)), ((1090, 830), (380, 925)), ((-10, 1150), (640, 1235))]
    for p, q in R: s.mur(p, q, 14, col, .05, 1)
    s.mur((-50, 1660), (1130, 1660), 20, col, .05, 1); s.mur((-14, 300), (-14, 1700), 12, visible=False); s.mur((1094, 300), (1094, 1700), 12, visible=False); e = dict(t=.4, n=0, k=0, max=0); N, BO = [], []; tot = 9
    for i in range(tot): b = s.balle(330 + i * 84 + s.rnd.uniform(-8, 8), 1600, 32, el=.1, fr=.9, m=2, des=perso("bonhomme"), note=i); b.body.moment = 6e3; BO.append(b); b.ko = False
    taux = s.rnd.uniform(.009, .024)

    def des(c, sh): r = sh.radius; volume(c, r, (225, 240, 255)); [rond(c, .55 * r * math.cos(k * 2), .55 * r * math.sin(k * 2), r * .12, (180, 205, 235)) for k in range(4)]; yeux(c, r, humeur="mechant")

    def choc(a, b, v, p):
        for n in (a, b):
            if n in N:
                o = b if n is a else a
                if o in BO and v > 90 and not o.ko and n.radius > 28: o.ko = True; x, y = o.body.position; s.eclats(x, y, BLANC, 26, 700, 13); s.retirer(o); s.son("boum", .7); s.secousse = 10; s.popup("NOOO", x, y - 60, ROUGE, 80)
    s.choc = choc

    def maj():
        if s.t > e["t"] and e["k"] < 5 and s.fin is None: e["k"] += 1; e["t"] = s.t + 3.2; b = s.balle(60, 500, 11 + 2 * e["k"], el=.05, fr=1, v=(s.rnd.uniform(60, 420), 0), des=des); N.append(b); s.son("souffle", .8)
        for b in list(N):
            if b.radius < 150 and b.body.position.y < 1500: s.rayon(b, b.radius + abs(b.body.angular_velocity) * b.radius * DT * taux * (1 + .15 * e["k"]))
            e["max"] = max(e["max"], b.radius)
            if b.body.position.y > 1400 and s.t - getattr(b, "bas", s.t) > 2.6: N.remove(b); s.eclats(*b.body.position, BLANC, 40, 600, 16); s.retirer(b); continue
            if b.body.position.y > 1400 and not hasattr(b, "bas"): b.bas = s.t; b.body.velocity = (s.rnd.choice([-1, -1, 1]) * s.rnd.uniform(150, 620), b.body.velocity.y)
        ko = sum(b.ko for b in BO); s.compteur = f"SNOWMEN LEFT: {tot - ko}"
        if ko == tot: s.finir("NO SURVIVORS", ROUGE, f"{e['k']} SNOWBALLS WERE ENOUGH")
        elif e["k"] == 5 and s.t > e["t"] + 2.2: s.finir("THEY MADE IT!", VERT, f"{tot - ko} SNOWM{'E' if tot - ko > 1 else 'A'}N SURVIVED")
    return maj


def soda(s):
    s.sp.gravity = (0, 0); G = [(330, 1640), (330, 1080), (468, 860), (468, 660)]; col = (140, 230, 170)
    for q in (G, [(1080 - x, y) for x, y in G]):
        for a, b in zip(q, q[1:]): s.mur(a, b, 9, col, .5, .1, visible=False)
    s.mur((330, 1640), (750, 1640), 12, col, .5, visible=False); bou = s.boite(540, 690, 122, 96, (215, 160, 105), m=8, fr=.5); mb = bou.body.moment; bou.body.body_type = pymunk.Body.KINEMATIC; e = dict(n=0, t=1.0, sec=-9, saute=None, dep=0.); lim = s.rnd.randint(7, 13); B = []

    def bul(): B.append(s.balle(s.rnd.uniform(360, 720), s.rnd.uniform(1450, 1610), s.rnd.uniform(9, 17), (235, 250, 255), v=(s.rnd.uniform(-200, 200), -300), el=.7, fr=0, note=s.rnd.randrange(10)))
    for _ in range(12): bul()

    def maj():
        if s.fin is None and e["saute"] is None and s.t > e["t"]: e["n"] += 1; e["sec"] = s.t; e["t"] = s.t + 1.45; [bul() for _ in range(9)]; s.son("souffle", 1); s.popup(f"SHAKE {e['n']}", 200 if e["n"] % 2 else 880, 900, JAUNE, 90)
        u = s.t - e["sec"]; k = min(1, e["n"] / lim)
        if u < .55 and not e["saute"]:
            e["dep"] = 34 * math.sin(u * 46); s.secousse = max(s.secousse, 5)
            for b in B: b.body.velocity += (s.rnd.uniform(-1, 1) * 260, s.rnd.uniform(-1, 1) * 260)
        else: e["dep"] = 0 if e["saute"] else 3 * k * math.sin(s.t * 70)
        for b in list(B):
            x, y = b.body.position; b.body.velocity = b.body.velocity * .985 + ((0, -14) if not e["saute"] else ((0, -95) if 440 < x < 640 and y > 600 else ((540 - x) * .5, -40) if y > 860 else (0, 22)))
            if not -100 < y < 2100: B.remove(b); s.retirer(b)
        s.compteur = f"PRESSURE: {int(100 * k)}%"
        if e["n"] >= lim and u > .8 and e["saute"] is None:
            e["saute"] = s.t; bou.body.body_type = pymunk.Body.DYNAMIC; bou.body.mass = 8; bou.body.velocity = (s.rnd.uniform(-200, 200), -2300); bou.body.moment = mb; bou.body.angular_velocity = 9; s.son("boum", 1.4); s.son("pop", 1.5, 2); s.secousse = 26; s.finir("POP!!!", ROUGE, f"{lim} SHAKES WAS TOO MANY")
        if e["saute"] and s.t - e["saute"] < 2.2:
            for _ in range(5): s.part.append([540 + s.rnd.uniform(-45, 45), 700, s.rnd.uniform(-420, 420), s.rnd.uniform(-1900, -900), s.rnd.uniform(12, 30), 1.4, s.rnd.choice([(235, 250, 255), (200, 240, 220), (255, 235, 200)])])

    def fond(c): c.translate(e["dep"], 0); k = min(1, e["n"] / lim); poly(c, G + [(1080 - x, y) for x, y in G[::-1]], (int(40 + 215 * k), int(170 - 90 * k), 90), .30); Q = G + [(1080 - x, y) for x, y in G[::-1]]; ligne(c, Q, col, 30, .15); ligne(c, Q, col, 18); c.translate(540, 1300); c.scale(1.25, 1); yeux(c, 130, 0, .4, .28, "peur" if k > .55 else "")
    s.derriere = fond; return maj


def zombies(s):
    s.sp.gravity = (0, 0); s.cadre(50, 500, 1030, 1640); P = []; nd = s.rnd.randint(5, 9); vz = s.rnd.uniform(150, 260); virus = s.rnd.uniform(.2, .6)

    def des(c, sh):
        r = sh.radius
        if sh.etat == "z": volume(c, r, (110, 200, 70)); yeux(c, r, humeur="mechant"); ovale(c, 0, r * .42, r * .35, r * .16, (90, 10, 20))
        elif sh.etat == "d": volume(c, r, BLANC); c.rectangle(-r * .14, -r * .95, r * .28, r * .7); c.rectangle(-r * .35, -r * .74, r * .7, r * .28); rgb(c, ROUGE); c.fill(); yeux(c, r, .1)
        else: volume(c, r, (255, 205, 160)); yeux(c, r, humeur="peur")
    for i in range(80 + nd + 1): b = s.balle(*((540, 1070) if i == 0 else (s.rnd.choice([110, 970]), 560 + i * 120) if i <= nd else (s.rnd.uniform(100, 980), s.rnd.uniform(560, 1580))), 27 if i else 34, el=1, fr=0, v=(s.rnd.uniform(-1, 1) * 300, s.rnd.uniform(-1, 1) * 300), des=des, tourne=False, note=i % 6); b.etat = "z" if i == 0 else "d" if i <= nd else "h"; b.vac = 26; P.append(b)
    s.muet = True

    def choc(a, b, v, p):
        if s.fin or not hasattr(a, "etat") or not hasattr(b, "etat"): return
        for x, y in ((a, b), (b, a)):
            if x.etat == "z" and y.etat == "h" and s.rnd.random() < virus: y.etat = "z"; s.eclats(*y.body.position, (110, 200, 70), 8, 300, 7); s.son("miam", .6); return
            if x.etat == "d" and y.etat == "z":
                y.etat = "h"; x.vac -= 1; s.eclats(*y.body.position, BLANC, 10, 300, 7); s.son("tint", .7, 9)
                if x.vac == 0: x.etat = "h"; s.popup("OUT OF VACCINE", *x.body.position, ROUGE, 60)
                return
    s.choc = choc

    def maj():
        Z = [q for q in P if q.etat == "z"]
        for b in P:                                               # un docteur court vers le zombie le plus proche
            if b.etat == "d" and Z:
                x, y = b.body.position; q = min(Z, key=lambda o: hyp(o.body.position.x - x, o.body.position.y - y)); dx, dy = q.body.position.x - x, q.body.position.y - y; d = hyp(dx, dy) or 1
                if s.t > 2: b.body.velocity = b.body.velocity * .9 + (46 * dx / d, 46 * dy / d)
        for b in P: vitesse(b, {"z": vz, "d": 460, "h": 130}[b.etat])
        z = sum(b.etat == "z" for b in P); h = len(P) - z; s.compteur = f"HUMANS {h}   ZOMBIES {z}"
        if z == 0: s.finir("CURED!", VERT, f"{nd} DOCTORS SAVED {h} PEOPLE")
        elif h == 0: s.finir("EVERYONE", (140, 230, 80), f"LASTED {int(s.t)} SECONDS")
        elif s.t > 22: s.finir("STILL GOING", JAUNE, f"{h} HUMAN{'S' if h > 1 else ''} LEFT")
    return maj


def tornade(s):
    sol = 1620; s.sp.gravity = (0, 1500); s.mur((-200, sol), (1280, sol), 18, (80, 160, 90), .1, .8); O = []; e = dict(f=0, x=-200.)

    def maison(c, sh): w, h = sh.wh; poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], sh.col, 1, NOIR, 4); poly(c, [(-w * .6, -h / 2), (w * .6, -h / 2), (0, -h * .95)], (200, 70, 60), 1, NOIR, 4); c.rectangle(-w * .1, 0, w * .2, h / 2); c.rectangle(-w * .38, -h * .3, w * .2, h * .25); c.rectangle(w * .18, -h * .3, w * .2, h * .25); rgb(c, (255, 235, 150)); c.fill()
    def arbre(c, sh): w, h = sh.wh; c.rectangle(-w * .15, 0, w * .3, h / 2); rgb(c, (120, 80, 50)); c.fill(); rond(c, 0, -h * .2, w * .62, (60, 170, 80)); rond(c, w * .25, -h * .02, w * .42, (80, 195, 95))
    def auto(c, sh): w, h = sh.wh; poly(c, [(-w * .3, -h / 2), (w * .2, -h / 2), (w * .34, 0), (w / 2, 0), (w / 2, h * .35), (-w / 2, h * .35), (-w / 2, 0), (-w * .4, 0)], sh.col, 1, NOIR, 3); [rond(c, k * w * .28, h * .35, h * .22, NOIR) for k in (-1, 1)]
    for i in range(24):
        x = 60 + i * 41 + s.rnd.uniform(-10, 10); g = i % 6
        if g in (0, 3): o = s.boite(x, sol - 75, 96, 84, m=s.rnd.uniform(9, 26), des=maison)
        elif g == 1: o = s.boite(x, sol - 75, 50, 96, m=s.rnd.uniform(6, 14), des=arbre)
        elif g == 4: o = s.boite(x, sol - 60, 92, 50, m=s.rnd.uniform(5, 12), des=auto)
        else: o = s.balle(x, sol - 60, 32, m=s.rnd.uniform(2, 34), des=perso(s.rnd.choice(["vache", "cochon", "canard", "chien"])))
        O.append(o)

    def maj():
        f = min(5, 1 + int(s.t / 3.4)); fini = s.t > 17.5
        if f != e["f"]: e["f"] = f; s.popup(f"F{f}", 540, 700, ROUGE, 190); s.son("boum", .5 + .1 * f); s.son("souffle", 1.4)
        if int(s.t * 60) % 40 == 0 and not fini: s.son("souffle", .35 + .12 * f)
        e["x"] = 540 + 430 * math.sin(s.t * .95 - 1.6)
        for o in list(O):
            x, y = o.body.position; d = e["x"] - x
            if not fini and abs(d) < 330:
                k = f / 5 * (1 - abs(d) / 330); a = 5200 * k ** 1.15 * 14
                o.body.apply_force_at_world_point((d * 3.2 * k * 14 + 900 * k * 14 * math.sin(s.t * 6 + y * .01), -a * (1 if y > 700 else .2)), (x, y - 5)); o.body.angular_velocity += s.rnd.uniform(-1, 1) * k
            if y < 380 or not -140 < x < 1220: O.remove(o); s.retirer(o); s.son("pop", .5, s.rnd.randrange(8))
        s.compteur = f"STILL HERE: {len(O)} / 24"
        if not O: s.finir("NOTHING LEFT", ROUGE, f"EVERYTHING GONE AT F{f}")
        elif s.t > 19: s.finir(f"{len(O)} SURVIVED", VERT, "RESPECT")

    def dess(c):
        if s.t > 18.4: return
        al = min(1, (18.4 - s.t))
        for i in range(26): u = i / 25; y = sol - 20 - u * 1180; w = (30 + 250 * u ** 1.3) * (.55 + .09 * e["f"]); x = e["x"] + 40 * math.sin(s.t * 5 - i * .35) * (1 - u * .4); ovale(c, x, y, w, 30, (185, 190, 215), .20 * al); c.save(); c.translate(x, y); c.scale(w, 26); c.arc(0, 0, 1, s.t * 14 + i, s.t * 14 + i + 2.4); c.restore(); rgb(c, BLANC, .5 * al); c.set_line_width(5); c.stroke()
    s.devant = dess; return maj


def gravite_folle(s):
    x0, y0, x1, y1 = 70, 540, 1010, 1480; c0 = (200, 220, 255); s.mur((x0, y0), (x1, y0), el=.35, fr=.1); s.mur((x0, y0), (x0, y1), el=.35, fr=.1); s.mur((x0, y1), (x1, y1), el=.35, fr=.1); s.mur((x1, y0), (x1, y1 - 480), el=.35, fr=.1); s.mur((x1, y1 - 360), (x1, y1), el=.35, fr=.1)
    for i in range(5):
        for j in range(5):
            if s.rnd.random() < .72 and (i, j) != (2, 2):
                x, y = x0 + 155 + i * 158, y0 + 155 + j * 158
                if s.rnd.random() < .5: s.mur((x - 52, y), (x + 52, y), 8, s.coul[(i + j) % 9], .35, .1)
                else: s.mur((x, y - 52), (x, y + 52), 8, s.coul[(i + j) % 9], .35, .1)
    B = [s.balle(480 + (i % 6) * 24, 940 + (i // 6) * 24, 17, el=.4, fr=.1, des=lambda c, sh: (volume(c, sh.radius, sh.col), yeux(c, sh.radius))) for i in range(36)]; e = dict(d=0, t=0., n=0)

    def maj():
        if s.t - e["t"] > max(.75, 1.7 - s.t * .045) and s.fin is None: e["t"] = s.t; e["d"] = (e["d"] + s.rnd.choice([1, 1, 3, 2])) % 4; s.son("bip", 1, e["d"] * 2); s.secousse = 6
        s.sp.gravity = [(0, 2300), (2300, 0), (0, -2300), (-2300, 0)][e["d"]]
        for b in list(B):
            x, y = b.body.position
            if x > x1 + 25: B.remove(b); s.retirer(b); e["n"] += 1; s.popup("OUT", 940, 1060, VERT, 70); s.son("pop", 1, e["n"] % 12)
        s.compteur = f"ESCAPED: {e['n']} / 36"
        if not B: s.finir("ALL OUT!", VERT, f"IN {int(s.t)} SECONDS")
        elif s.t > 21: s.finir(f"{len(B)} STILL IN" if len(B) > 1 else "ONE LEFT BEHIND", ROUGE, "AND VERY DIZZY")

    def fond(c):
        c.translate(540, 1010); c.rotate([0, -math.pi / 2, math.pi, math.pi / 2][e["d"]]); al = .16 + .25 * math.exp(-4 * (s.t - e["t"])); poly(c, [(-70, -190), (70, -190), (70, 40), (170, 40), (0, 220), (-170, 40), (-70, 40)], JAUNE, al)
    s.derriere = fond; return maj


# ================================================================== 21-30
def peinture(s):
    s.sp.gravity = (0, 0); x0, y0, w = 60, 520, 960; s.cadre(x0, y0, x0 + w, y0 + w); nom, titre = s.rnd.choice([("chat", "A CAT"), ("vache", "A COW"), ("cochon", "A PIG"), ("canard", "A DUCK"), ("pingouin", "A PENGUIN"), ("elephant", "AN ELEPHANT")])
    img = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, w); c = cairo.Context(img)
    for i in range(24): poly(c, [(w / 2, w / 2), (w / 2 + 900 * math.cos(i * .2618), w / 2 + 900 * math.sin(i * .2618)), (w / 2 + 900 * math.cos((i + 1) * .2618), w / 2 + 900 * math.sin((i + 1) * .2618))], s.coul[i % 2 + 1], .9)
    c.translate(w / 2, w / 2 + 70); bete(c, 270, nom, "peur" if s.rnd.random() < .3 else ""); mas = cairo.ImageSurface(cairo.FORMAT_A8, w, w); cm = cairo.Context(mas); G = 48; vu = set(); B = []; e = dict(n=0, d=0.)
    def neuf(x, y): a = s.rnd.uniform(0, 6.28); B.append(s.balle(x, y, 24, el=1, fr=0, v=(math.cos(a), math.sin(a)), trainee=True, note=len(B) % 10))
    neuf(540, 1000)

    def maj():
        for b in B: vitesse(b, 760)
        if s.t - e["d"] > max(.12, 1.5 - s.t * .11) and len(B) < 70 and s.fin is None: e["d"] = s.t; p = s.rnd.choice(B).body.position; neuf(*p); s.son("pop", .5, len(B) % 12)
        for b in B:
            x, y = b.body.position.x - x0, b.body.position.y - y0; cm.arc(x, y, 34, 0, 7); cm.fill(); i, j = int(x / w * G), int(y / w * G)
            for a in (-1, 0, 1):
                for d in (-1, 0, 1):
                    if 0 <= i + a < G and 0 <= j + d < G: vu.add((i + a, j + d))
        p = 100 * len(vu) / G / G; s.compteur = f"PAINTED: {int(p)}%"
        if p >= 98.5 or s.t > 21: s.finir(titre, VERT, "OBVIOUSLY." if p >= 98.5 else f"{int(p)}% PAINTED")

    def fond(c): c.rectangle(x0, y0, w, w); rgb(c, (12, 10, 25)); c.fill(); c.set_source_surface(img, x0, y0); c.mask_surface(mas, x0, y0)
    s.derriere = fond; return maj


def piano(s):
    s.sp.gravity = (0, 1500); s.mur((-50, 1660), (1130, 1660), 16, (110, 170, 120), .1, 1); n = 9; X = [180 + i * 90 for i in range(n)]; py = 1010
    def des(c, sh): poly(c, [(-420, -70), (-60, -110), (420, -70), (420, 40), (-420, 40)], (35, 30, 45), 1, (90, 80, 110), 6); c.rectangle(-400, 5, 800, 38); rgb(c, BLANC); c.fill(); [(c.rectangle(-392 + k * 40, 5, 20, 22), rgb(c, NOIR), c.fill()) for k in range(20) if k % 7 not in (2, 6)]; [ligne(c, [(k * 350, 40), (k * 350, 84)], (35, 30, 45), 26) for k in (-1, 1)]
    P = s.boite(540, py, 840, 150, m=60, des=des, el=.05, note=0); J = {}
    for i, x in enumerate(X): j = pymunk.SlideJoint(s.sp.static_body, P.body, (x, 480), (x - 540, -75), 0, py - 75 - 480 + 1); s.sp.add(j); J[i] = j
    b = s.balle(s.rnd.uniform(200, 880), 560, 24, ROUGE, el=1, fr=0, m=.05, trainee=True, tourne=False); b.des = lambda c, sh: (volume(c, sh.radius, ROUGE), yeux(c, sh.radius, humeur="mechant")); b.body.velocity_func = lambda bo, g, d, dt: None; an = s.rnd.uniform(.35, 1.1); b.body.velocity = (560 * math.cos(an), 560 * math.sin(an)); s.mur((40, 480), (1040, 480), 10, (170, 175, 200), 1, 0); s.mur((40, 400), (40, 1000), 6, visible=False, el=1, fr=0); s.mur((1040, 400), (1040, 1000), 6, visible=False, el=1, fr=0)
    can = s.boite(540, 1600, 90, 80, m=1.5, fr=1, des=lambda c, sh: bete(c, 44, "canard", can.h)); can.h = ""; e = dict(d=1.2, tombe=None, ko=False, dir=1, coupes=[])
    b.filter = pymunk.ShapeFilter(categories=2); peur, fuite = s.rnd.uniform(.0, .8), s.rnd.uniform(100, 620)

    def choc(a, q, v, p):
        if can in (a, q) and P in (a, q) and e["tombe"] and v > 250 and not e["ko"]: e["ko"] = True; can.vif = False; s.eclats(*can.body.position, JAUNE, 50, 900, 14)
    s.choc = choc

    def maj():
        x, y = b.body.position; vitesse(b, 610 + 14 * s.t)
        if abs(b.body.velocity.y) < 110: b.body.velocity = (b.body.velocity.x, 190 if y < 700 else -190)
        if y > 955 and not e["tombe"]: b.body.position = (x, 900); b.body.velocity = (b.body.velocity.x, -abs(b.body.velocity.y))
        if s.fin is None and J and s.t > e["d"]:
            for i in list(J):
                xb = J[i].b.local_to_world((X[i] - 540, -75)).x; u = (y - 480) / 455; xr = X[i] + (xb - X[i]) * u
                if abs(x - xr) < 24 and 490 < y < 930: s.sp.remove(J.pop(i)); e["d"] = s.t + 1.15; s.son("crac", .9); s.son("bip", 1, 9 - len(J)); s.eclats(x, y, (230, 200, 140), 16, 450, 8); s.popup("SNIP", x, y, JAUNE, 90); e["coupes"].append((X[i], y)); break
        if not J and e["tombe"] is None: e["tombe"] = s.t; can.h = "peur"; s.son("souffle", 1.2)
        if not e["ko"]:
            cx = can.body.position.x
            if not e["tombe"]: e["dir"] = -1 if cx > 940 else 1 if cx < 140 else e["dir"]; can.body.velocity = (e["dir"] * 190, can.body.velocity.y)
            elif s.t - e["tombe"] > peur * .4: can.body.velocity = ((1 if cx > 540 else -1) * fuite, can.body.velocity.y)
            can.body.angle *= .8; can.body.angular_velocity = 0
        s.compteur = f"ROPES LEFT: {len(J)}"
        if e["tombe"] and s.t - e["tombe"] > 1.0: s.son("boum", 1.4); s.finir("FLAT DUCK", ROUGE, "A MUSICAL ENDING") if e["ko"] else s.finir("DUCK LIVES!", VERT, "THE PIANO DOES NOT")
        elif s.t > 24: s.finir("DUCK LIVES!", VERT, f"{len(J)} ROPES HELD")

    def fond(c):
        for i, j in J.items(): ligne(c, [(X[i], 480), P.body.local_to_world((X[i] - 540, -75))], (230, 200, 140), 9)
        for x, y in e["coupes"]: ligne(c, [(x, 480), (x + 8 * math.sin(s.t * 3 + x), y)], (230, 200, 140), 9, .6)
    s.derriere = fond; return maj


def foreuse(s):
    s.sp.gravity = (0, 1500); nc, tw, th, y0 = 9, 120, 74, 900; C = [("GRASS", (90, 200, 90), 1), ("DIRT", (150, 100, 65), 1), ("STONE", (135, 140, 155), 1), ("BONES", (225, 220, 200), 1), ("GOLD", (255, 205, 50), 1), ("LAVA", (255, 95, 30), 1), ("CORE", (255, 240, 180), 2)]; T = {}; NL = 28; e = dict(prof=0, der=0., cam=0.)
    s.mur((-10, 0), (-10, 4000), 10, visible=False, el=.9); s.mur((1090, 0), (1090, 4000), 10, visible=False, el=.9)

    def des(c, sh):
        w, h = sh.wh; poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], sh.col, 1, tuple(int(v * .6) for v in sh.col), 4)
        if sh.pv < sh.pv0: ligne(c, [(-w * .3, -h * .3), (0, 0), (-w * .1, h * .35)], NOIR, 4, .6); ligne(c, [(0, 0), (w * .3, h * .1)], NOIR, 4, .6)
    for j in range(NL):
        nom, col, pv = C[min(6, j // 4)]
        for i in range(nc): b = s.boite(60 + i * tw, y0 + j * th, tw - 3, th - 3, tuple(max(0, min(255, v + s.rnd.randint(-12, 12))) for v in col), fixe=True, el=1, fr=.1, des=des, note=j // 3); b.pv = b.pv0 = pv; b.j = j; T[b] = nom
    b = s.balle(540, 560, 38, JAUNE, v=(s.rnd.uniform(-200, 200), 300), el=.95, fr=.1, m=6, trainee=True, tourne=False, note=2); b.des = lambda c, sh: (volume(c, sh.radius, JAUNE), yeux(c, sh.radius, humeur="mechant")); ener = s.rnd.uniform(17, 23)

    def choc(p, q, v, pt):
        for g in (p, q):
            if g in T and s.t - getattr(g, "d", -1) > .03:
                g.d = s.t; g.pv -= 1 + (v > 1500)
                if g.pv <= 0: x, y = g.body.position; s.eclats(x, y, g.col, 9, 450, 10); del T[g]; s.retirer(g); s.son("pop", .3, max(0, 9 - g.j // 3)); s.secousse = max(s.secousse, 4)
    s.choc = choc

    def maj():
        x, y = b.body.position; v = b.body.velocity
        if s.fin is None:
            if v.y > 0: b.body.velocity = (v.x, min(1700, v.y + 1600 * DT))
            if v.y < -330: b.body.velocity = (v.x, -330)
            if abs(v.x) < 90: b.body.velocity = (v.x + s.rnd.uniform(-90, 90), b.body.velocity.y)
        e["prof"] = max(e["prof"], y); s.cam += (max(0, e["prof"] - 1150) - s.cam) * .08; k = max(0, min(NL - 1, int((e["prof"] - y0 + th) / th))); s.compteur = f"{C[min(6, k // 4)][0]}: {k * 228:,} KM"
        if e["prof"] > y0 + NL * th - 20: s.finir("THE CORE!", ORANGE, "6,371 KM IN " + str(int(s.t)) + " SECONDS")
        elif s.t > ener: s.finir("OUT OF ENERGY", ROUGE, f"STOPPED AT {k * 228:,} KM")
    s.derriere = lambda c: (rond(c, 540, y0 + NL * th + 420, 460, (255, 200, 90), .5), rond(c, 540, y0 + NL * th + 420, 400, (255, 245, 200))); return maj


def pingouins(s):
    s.sp.gravity = (0, 1300); px, py = 540, 1330; b = pymunk.Body(500, 3.2e7); b.position = (px, py); f = [(-400, -30), (400, -30), (330, 60), (120, 210), (-90, 250), (-300, 90)]
    sh = pymunk.Poly(b, [(-400, -30), (400, -30), (400, 30), (-400, 30)]); s.sp.add(b, sh); s._ajout(sh, BLANC, lambda c, q: (poly(c, f, (215, 240, 255), 1, (150, 200, 240), 6), poly(c, [(-400, -30), (400, -30), (380, 0), (-385, 0)], BLANC)), 0, .42, None)
    s.sp.add(pymunk.PivotJoint(s.sp.static_body, b, (px, py))); s.sp.add(pymunk.DampedRotarySpring(s.sp.static_body, b, 0, s.rnd.uniform(.5e7, 3e7), 1.1e7)); P = []; e = dict(t=.5, n=0, eau=0)

    def maj():
        if s.t > e["t"] and s.fin is None: e["t"] = s.t + max(.3, .95 - .02 * e["n"]); e["n"] += 1; r = s.rnd.uniform(34, 50); p = s.balle(540 + s.rnd.uniform(-260, 260), 480, r, el=.05, fr=.55, v=(0, 200), des=perso("pingouin")); p.body.moment *= 14; P.append(p); s.son("bip", .5, e["n"] % 10)
        for p in list(P):
            x, y = p.body.position; p.body.angular_velocity *= .93
            if y > 1490 and p.vif is True: p.vif = 2; e["eau"] += 1; s.eclats(x, 1490, (120, 190, 255), 16, 600, 10); s.son("plouf", .9); p.humeur = "peur"
            if y > 1490: p.body.velocity = p.body.velocity * .9 + (0, 5)
            if y > 1950: P.remove(p); s.retirer(p)
        a = abs(b.angle); sur = sum(p.vif is True and p.body.position.y > 700 for p in P); s.compteur = f"ON THE ICE: {sur}"
        for p in P:
            if a > .22 and p.vif is True: p.humeur = "peur"
        if a > .56: s.finir("TOO MANY", ROUGE, f"PENGUIN No {e['n']} RUINED IT")
        elif s.t > 23: s.finir("STILL FLOATING", VERT, f"{sur} ON THE ICE, {e['eau']} IN THE WATER")
    s.devant = lambda c: [(c.new_path(), [c.line_to(x, 1470 + k * 70 + 12 * math.sin(x * .012 + s.t * (2 + k) + k)) for x in range(-10, 1100, 30)], c.line_to(1100, 1950), c.line_to(-10, 1950), c.close_path(), rgb(c, (40, 110, 210), .55), c.fill()) for k in range(3)]; return maj


def roues(s):
    s.sp.gravity = (0, 1600); N = [3, 4, 5, 0]; NOMS = ["TRIANGLE", "SQUARE", "PENTAGON", "ROUND"]; s.rnd.shuffle(o := list(range(4))); V = []; e = dict(arr=[])
    for l in range(4):
        y = 750 + l * 280; pts = [(-60, y), (200, y)]; x = 200; ph = s.rnd.uniform(0, 6)
        while x < 1000: x += 40; pts.append((x, y - (13 + 5 * l % 9) * (1 + math.sin(x * .035 + ph)) * min(1, (x - 200) / 120)))
        pts += [(1160, y)]
        for a, q in zip(pts, pts[1:]): s.mur(a, q, 7, s.coul[l], .05, 1)
        k = o[l]; g = pymunk.ShapeFilter(group=10 + l); ch = s.boite(110, y - 82, 124, 30, s.coul[(k * 2 + 1) % 9], m=5, el=0, fr=.3, note=None); ch.filter = g; n = N[k]; R = 34; ch.des = (lambda kk: lambda c, sh: (poly(c, [(-62, 15), (-62, -14), (-28, -20), (-14, -52), (28, -52), (44, -18), (62, -12), (62, 15)], sh.col, 1, NOIR, 4), c.save(), c.translate(6, -58), yeux(c, 36, 0, .4, .28), c.restore()))(k)
        for dx in (-40, 40):
            rb = pymunk.Body(1.6, 1100); rb.position = (110 + dx, y - 52); w = pymunk.Circle(rb, R * .92) if n == 0 else pymunk.Poly(rb, [(R * 1.18 * math.cos(i * 2 * math.pi / n), R * 1.18 * math.sin(i * 2 * math.pi / n)) for i in range(n)], radius=2); w.filter = g; s.sp.add(rb, w)
            s._ajout(w, NOIR, (lambda nn: lambda c, q: (rond(c, 0, 0, R, (40, 38, 55)) if nn == 0 else poly(c, q.get_vertices(), (40, 38, 55), 1, BLANC, 4), rond(c, 0, 0, 10, BLANC), rond(c, 0, 18, 5, BLANC)))(n), 0, 1.3, None)
            s.sp.add(pymunk.PivotJoint(ch.body, rb, (110 + dx, y - 52))); m = pymunk.SimpleMotor(rb, ch.body, 0); m.max_force = 4.5e5; s.sp.add(m); V.append((m, l))
        ch.k = k; ch.l = l; e.setdefault("ch", []).append(ch)

    def maj():
        go = s.t > 1.0; x = [c.body.position.x for c in e["ch"]]
        for m, l in V: m.rate = (3.1 if go and x[l] < 1010 else 0)
        if int(s.t * 60) % 14 == 0 and go: s.son("tint", .35, s.rnd.randrange(6))
        for c in e["ch"]:
            if c.body.position.x > 985 and c.k not in e["arr"]: e["arr"].append(c.k); s.popup(f"No {len(e['arr'])}", 900, c.body.position.y - 60, VERT, 110); s.son("bip", 1, 9)
        s.compteur = f"FINISHED: {len(e['arr'])} / 4"
        if len(e["arr"]) == 4: s.finir("ALL MADE IT!", VERT, f"THE {NOMS[e['arr'][-1]]} CAME LAST")
        elif s.t > 21: s.finir(f"{4 - len(e['arr'])} FAILED", ROUGE, " + ".join(NOMS[k] for k in range(4) if k not in e["arr"]))
    s.derriere = lambda c: [(c.rectangle(990 + 18 * (i % 2), 560 + 18 * i, 18, 18), rgb(c, BLANC, .5), c.fill()) for i in range(58)]; s.devant = lambda c: [poser(c, texte(NOMS[q.k], 46, s.coul[q.l], 5), 860, 750 + q.l * 280 - 165) for q in e["ch"]]; return maj


def glacon(s):
    s.sp.gravity = (0, 520); CH, e = [], dict(k=0, t=.5, ok=0, mort=0); n = 12; s.mur((-6, 400), (-6, 1700), 8, visible=False); s.mur((1086, 400), (1086, 1700), 8, visible=False)
    for j in range(7):
        for i in range(6 if j % 2 else 7): b = pymunk.Body(body_type=pymunk.Body.KINEMATIC); b.position = (60 + i * 160 + (80 if j % 2 else 0), 640 + j * 112); q = pymunk.Circle(b, 23); s.sp.add(b, q); s._ajout(q, ORANGE, lambda c, sh: (rond(c, 0, 0, sh.radius + 12 + 4 * math.sin(s.t * 8 + sh.body.position.x), (255, 80, 20), .25), volume(c, sh.radius, (255, 110, 30))), .75, .2, j)
    for x0, x1 in ((330, 350), (750, 730)): s.mur((x0, 1480), (x1, 1660), 9, (190, 230, 255), .1)
    s.mur((350, 1660), (730, 1660), 9, (190, 230, 255), .1); s.mur((-10, 1420), (330, 1480), 9, (190, 230, 255), .1, .05); s.mur((1090, 1420), (750, 1480), 9, (190, 230, 255), .1, .05); fonte = s.rnd.uniform(2.2, 4.2)

    def des(c, sh): r = sh.radius; q = r * .88; poly(c, [(-q, -q), (q, -q), (q, q), (-q, q)], (170, 225, 255), .85, BLANC, 4); ligne(c, [(-q * .6, -q * .6), (-q * .1, -q * .6)], BLANC, 5); yeux(c, r, humeur="peur")

    def choc(a, b, v, p):
        for g, o in ((a, b), (b, a)):
            if g in CH and o.col == ORANGE and not g.sauf: s.eclats(p[0], p[1], (170, 225, 255), 7, 260, 7); g.radius_ = g.radius - fonte; s.rayon(g, max(6, g.radius_)); s.son("plouf", .35)
            if g in CH and g.radius <= 11 and not g.sauf: CH.remove(g); x, y = g.body.position; s.retirer(g); e["mort"] += 1; s.popup("MELTED", x, y, ROUGE, 70); return
    s.choc = choc

    def maj():
        if e["k"] < n and s.t > e["t"] and s.fin is None: e["k"] += 1; e["t"] = s.t + 1.15; g = s.balle(s.rnd.uniform(150, 930), 500, 50, des=des, el=.6, fr=.2, note=9); g.sauf = False; CH.append(g)
        for g in list(CH):
            x, y = g.body.position
            if not g.sauf and y > 1540 and 330 < x < 750: g.sauf = True; e["ok"] += 1; s.popup("SAFE", x, y - 60, VERT, 80); s.son("tint", 1, 10)
        s.compteur = f"SAFE {e['ok']}   MELTED {e['mort']}"
        if e["ok"] + e["mort"] == n or s.t > 24: s.finir(f"{e['ok']} MADE IT" if e["ok"] else "ALL MELTED", VERT if e["ok"] > n / 2 else ROUGE, f"OUT OF {n} ICE CUBES")
    s.derriere = lambda c: (c.rectangle(345, 1590, 390, 66), rgb(c, (60, 150, 255), .5), c.fill()); return maj


def bombe(s):
    s.sp.gravity = (0, 0); s.cadre(60, 520, 1020, 1620); NOMS = ["vache", "canard", "chat", "pingouin", "cochon", "elephant", "souris", "chien", "baleine", "canard", "chat", "cochon"]; EN = dict(vache="COW", canard="DUCK", chat="CAT", pingouin="PENGUIN", cochon="PIG", elephant="ELEPHANT", souris="MOUSE", chien="DOG", baleine="WHALE")
    s.rnd.shuffle(NOMS); P = []
    for i, n in enumerate(NOMS): b = s.balle(200 + (i % 4) * 225, 720 + (i // 4) * 330, 56, el=1, fr=0, v=(s.rnd.uniform(-1, 1), s.rnd.uniform(-1, 1)), des=perso(n), tourne=False, note=i % 9); b.nom = n; P.append(b)
    e = dict(p=s.rnd.choice(P), t=2.6, pris=0., bip=0.)

    def choc(a, b, v, p):
        for x, y in ((a, b), (b, a)):
            if x is e["p"] and y in P and s.t - e["pris"] > .22: x.humeur = ""; e["p"] = y; e["pris"] = s.t; s.son("pop", .7, 8); return
    s.choc = choc

    def maj():
        for b in P: vitesse(b, 640 if b is e["p"] else 440)
        if s.fin: return
        r = e["t"] - s.t; e["p"].humeur = "peur"
        if s.t > e["bip"]: e["bip"] = s.t + max(.07, r * .2); s.son("bip", .6, 4)
        if r <= 0:
            b = e["p"]; x, y = b.body.position; P.remove(b); s.retirer(b); s.son("boum", 1.2); s.secousse = 18; s.eclats(x, y, ORANGE, 50, 1100, 18); s.eclats(x, y, JAUNE, 30, 800, 14); s.popup("BYE " + EN[b.nom], x, y, ROUGE, 90)
            s.compteur = f"{len(P)} LEFT"
            if len(P) == 1: P[0].humeur = ""; s.finir(f"THE {EN[P[0].nom]}!", VERT, "LAST ONE ALIVE"); return
            e["p"] = min(P, key=lambda q: hyp(q.body.position.x - x, q.body.position.y - y)); e["pris"] = s.t; e["t"] = s.t + max(1.0, 1.9 - .06 * (12 - len(P)))
        s.compteur = f"{len(P)} LEFT"

    def dev(c):
        if s.fin: return
        x, y = e["p"].body.position; r = max(0, e["t"] - s.t); k = 1 + .2 * abs(math.sin(s.t * (6 + 10 / (r + .3)))); c.translate(x, y - 78); c.scale(k, k); rond(c, 0, 0, 33, (30, 28, 40)); ligne(c, [(16, -28), (30, -46)], (200, 170, 120), 7); rond(c, 32, -50, 10 + 4 * math.sin(s.t * 40), JAUNE); poser(c, texte(f"{r:.1f}", 40, ROUGE if r < .7 else BLANC, 4), 0, 2)
    s.devant = dev; return maj


def poissons(s):
    s.sp.gravity = (0, 0); s.cadre(40, 500, 1040, 1660, el=.8); P = []; s.muet = True

    def des(c, sh):
        r = sh.radius; d = -1 if sh.body.velocity.x < 0 else 1; c.scale(d, 1); bete(c, r, "poisson"); poly(c, [(-.75 * r, 0), (-1.45 * r, -.55 * r), (-1.3 * r, 0), (-1.45 * r, .55 * r)], tuple(int(v * .75) for v in sh.col)); ovale(c, 0, 0, r * 1.05, r * .8, sh.col); ovale(c, 0, -r * .3, r * .6, r * .2, BLANC, .25); rond(c, r * .5, -r * .2, r * .24, BLANC); rond(c, r * .57, -r * .2, r * .12, NOIR)
        o = .5 + .5 * math.sin(s.t * 9 + r); ovale(c, r * .88, r * .22, r * .18, r * .2 * o, (110, 20, 40))
    for i in range(75): b = s.balle(s.rnd.uniform(100, 980), s.rnd.uniform(560, 1600), s.rnd.uniform(12, 27), s.coul[i % 9], el=.8, fr=0, v=(s.rnd.uniform(-1, 1), s.rnd.uniform(-1, 1)), des=des, tourne=False); b.an = s.rnd.uniform(0, 6); b.dep = b.radius; b.sensor = True; P.append(b)

    def maj():
        P.sort(key=lambda b: -b.radius)
        for i, b in enumerate(P):
            x, y = b.body.position; b.an += s.rnd.uniform(-.13, .13); pr = None; dm = 1e9
            for q in P[i + 1:]:
                if q.radius < b.radius * .97:
                    d = hyp(q.body.position.x - x, q.body.position.y - y)
                    if d < dm: dm, pr = d, q
            if pr and (dm < 120 or (i < 3 and s.t > 9)): b.an = math.atan2(pr.body.position.y - y, pr.body.position.x - x)
            v = 120 - b.radius * .12 + 9 * s.t; b.body.velocity = b.body.velocity * .9 + (.1 * v * math.cos(b.an), .1 * v * math.sin(b.an)); r = b.radius
            if x < 60 + r or x > 1020 - r: b.an = math.pi - b.an; b.body.position = (min(max(x, 60 + r), 1020 - r), y)
            if y < 520 + r or y > 1640 - r: b.an = -b.an; b.body.position = (b.body.position.x, min(max(y, 520 + r), 1640 - r))
            if pr and dm < b.radius * .95 and s.fin is None and pr in P: P.remove(pr); s.eclats(*pr.body.position, pr.col, 7, 250, 7); s.retirer(pr); s.rayon(b, math.sqrt(b.radius ** 2 + pr.radius ** 2 * .75)); s.son("miam", .8 if b.radius > 60 else .4); break
        s.compteur = f"FISH LEFT: {len(P)}"
        if len(P) == 1 or (len(P) == 2 and P[0].radius - P[1].radius < 1): s.finir("BURP.", VERT, "THE WINNER STARTED " + ("TINY" if P[0].dep < 18 else "MEDIUM" if P[0].dep < 23 else "BIG"))
        elif s.t > 23: s.finir(f"{len(P)} LEFT", JAUNE, "THEY MADE PEACE")
    s.derriere = lambda c: (c.rectangle(40, 500, 1000, 1160), rgb(c, (20, 90, 170), .55), c.fill(), [c.arc(100 + i * 125 + 20 * math.sin(s.t + i), 1640 - (s.t * 120 + i * 173) % 1120, 7 + i % 4 * 3, 0, 7) or (rgb(c, BLANC, .3), c.set_line_width(3), c.stroke()) for i in range(8)]); return maj


def portail(s):
    s.sp.gravity = (0, 0); yh, yb = 540, 1620; e = dict(v=60., n=0, son=0., rat=s.rnd.uniform(.16, .23)); col = s.rnd.choice(["canard", "vache", "cochon", "chat", "pingouin"]); b = s.balle(540, 700, 62, el=0, des=perso(col), tourne=False); lim = 1235; tr = []

    def maj():
        if s.fin: b.vif = False; return
        e["v"] *= 1 + e["rat"] * DT * (1 if s.t > 1 else 0) * (1 + .3 * math.sin(s.t)); v = e["v"] * 6.5; y = b.body.position.y; b.body.velocity = (0, 0); y += min(v, 9000) * DT; b.humeur = "peur" if e["v"] > 330 else ""
        while y > yb: y -= yb - yh; e["n"] += 1; s.son("pop", .5, min(14, e["n"] // 4)) if s.t - e["son"] > .07 else None; e["son"] = s.t if s.t - e["son"] > .07 else e["son"]; s.eclats(540, yb, (90, 180, 255), 3, 400, 7)
        b.body.position = (540 + min(9, e["v"] / 130) * math.sin(s.t * 90), y); s.compteur = f"{int(e['v']):,} KM/H"; s.secousse = max(s.secousse, 13 * (e["v"] / lim) ** 2)
        if e["v"] >= lim: s.son("boum", 1.6); s.son("crac", 1); s.eclats(540, y, JAUNE, 90, 1700, 20); s.eclats(540, y, BLANC, 60, 1300, 16); s.secousse = 34; e["y"] = y; s.finir("BOOM!!!", ORANGE, f"SOUND BARRIER AFTER {e['n']} LOOPS")

    def fond(c):
        k = e["v"] / lim
        for i in range(40): y = (i * 97 + s.t * 0 - e["n"] * 0 - b.body.position.y * 1.0 * (i % 3 + 1)) % 1080 + yh; x = (i * 211) % 1000 + 40; ligne(c, [(x, y), (x, y + 20 + 260 * k)], BLANC, 4, .10 + .25 * k)
        lon = min(1000, 30 + 1200 * k); y = b.body.position.y
        if s.fin is None:
            for q in range(10): ovale(c, 540, y - lon * q / 10, 60 * (1 - q / 14), 60, s.coul[q % 9] if k > .3 else BLANC, .22 * (1 - q / 11))
        for yy, cc in ((yh, (255, 150, 30)), (yb, (60, 150, 255))):
            for q in range(4): c.save(); c.translate(540, yy); c.scale(1, .2); c.arc(0, 0, 175 - q * 22 + 5 * math.sin(s.t * 9 + q), 0, 7); c.restore(); rgb(c, cc, .9 - q * .2); c.set_line_width(12); c.stroke()
    s.derriere = fond; return maj


def pieges(s):
    s.sp.gravity = (0, 1500); s.mur((-10, 300), (-10, 1700), 10, visible=False, el=.8); s.mur((1090, 300), (1090, 1700), 10, visible=False, el=.8); s.mur((-10, 455), (1090, 455), 6, visible=False, el=.8); T, B = [], []; e = dict(n=0, der=0., lance=False)

    def des(c, sh):
        w, h = sh.wh; c.rectangle(-w / 2, -h / 2, w, h); rgb(c, (190, 135, 80)); c.fill(); an = -math.pi * .92 if not sh.parti else -.15; u = min(1, (s.t - sh.tp) * 12) if sh.parti else 0; an = -.15 - (math.pi * .8) * u; ligne(c, [(w * .36, -h / 2), (w * .36 + w * .72 * math.cos(math.pi + an * -1 if not sh.parti else math.pi - an), -h / 2 - abs(w * .72 * math.sin(an)))], GRIS, 5)
        if not sh.parti: rond(c, -2, -h / 2 - 12, 12, sh.bc)
    Y = [(1640, 0, 13, 83), (1330, 25, 4, 83), (1330, 745, 4, 83), (1030, 290, 6, 83)]
    for y, x0, n, p in Y:
        for i in range(n): b = s.boite(x0 + 42 + i * p, y, p - 6, 22, fixe=True, el=.3, fr=.5, des=des, note=None); b.parti = False; b.tp = 0; b.bc = s.rnd.choice(s.coul); T.append(b)
    tot = len(T); faibl = s.rnd.uniform(.72, 1.0)

    def choc(a, b, v, p):
        for g, o in ((a, b), (b, a)):
            if g in T and not g.parti and o in B: g.parti = True; g.tp = s.t; e["n"] += 1; e["der"] = s.t; x, y = g.body.position; B.append(s.balle(x, y - 40, 13, g.bc, v=(s.rnd.uniform(-420, 420), s.rnd.uniform(-1350, -800) * faibl), el=.72, fr=.2)); o.body.velocity = (s.rnd.uniform(-350, 350), s.rnd.uniform(-1000, -600) * faibl); s.son("crac", .35); s.son("pop", .7, e["n"] % 14); s.secousse = max(s.secousse, 5)
    s.choc = choc

    def maj():
        if not e["lance"]:
            s.compteur = ["3", "2", "1"][min(2, int(s.t))]
            if abs(s.t % 1) < DT: s.son("bip", 1, int(s.t) * 2)
            if s.t > 3: e["lance"] = True; e["der"] = s.t; B.append(s.balle(s.rnd.uniform(200, 880), 480, 22, JAUNE, el=.7, trainee=True, v=(s.rnd.uniform(-200, 200), 0)))
            return
        for b in B:
            if b.body.position.y > 1900 and b in s.formes: s.retirer(b)
        s.compteur = f"SNAPPED: {e['n']} / {tot}"
        if e["n"] == tot: s.finir("ALL OF THEM", VERT, f"IN {s.t - 3:.1f} SECONDS")
        elif s.t - e["der"] > 4: s.finir(f"{tot - e['n']} LEFT", ROUGE, "SO CLOSE" if tot - e["n"] < 6 else "THE CHAIN DIED")
    s.derriere = lambda c: [ligne(c, [(x0, y + 16), (x0 + n * p, y + 16)], (110, 80, 130), 10) for y, x0, n, p in Y]; return maj


def pendules(s):
    n = 16; T = 18.0; k0 = s.rnd.choice([10, 12, 14]); A = .62; e = dict(sg=[1] * n); haut = 500; L = [330 + 1000 * ((k0) / (k0 + i)) ** 2 - 250 * (k0 / (k0 + n)) ** 2 for i in range(n)]; lm = max(L); L = [v / lm * 1080 for v in L]

    def ang(i, t): return A * math.cos(2 * math.pi * (k0 + i) * t / T)

    def maj():
        if s.fin: s.duree_fin = 2.2
        for i in range(n):
            a = ang(i, s.t); g = 1 if a > 0 else -1
            if g != e["sg"][i]: e["sg"][i] = g; s.son("tint", .4, n - 1 - i)
        r = T - s.t; s.compteur = "TOGETHER" if s.t < .8 else "CHAOS" if r > 1.2 else "WAIT FOR IT..."
        if s.t >= T: s.compteur = "TOGETHER AGAIN"; s.finir("PERFECT", VERT, "EVERY SINGLE ONE")

    def dess(c):
        for i in range(n):
            a = ang(i, s.t); x, y = 540 + L[i] * math.sin(a), haut + L[i] * math.cos(a); ligne(c, [(540, haut), (x, y)], BLANC, 3, .35)
        for i in range(n):
            for q in range(6, -1, -1): a = ang(i, s.t - q * .025); x, y = 540 + L[i] * math.sin(a), haut + L[i] * math.cos(a); col = s.coul[i % 9]; rond(c, x, y, 27 - q * 2, col, .13) if q else (c.save(), c.translate(x, y), volume(c, 28, col), c.restore())
        rond(c, 540, haut, 18, BLANC)
    s.derriere = dess; return maj


# ================================================================== table : fonction, ligne 1, ligne 2, titres, questions
IDEES = dict(
    trou_noir=(trou_noir, "IT GROWS EVERY TIME IT EATS", "CAN ANYTHING ESCAPE?", ["This Black Hole Grows Every Time It Eats", "150 Balls vs 1 Hungry Black Hole"], ["What should we feed it next?", "How many did you think would escape?"]),
    trop_gros=(trop_gros, "IT GETS FATTER EVERY BOUNCE", "WILL IT ESCAPE?", ["It Gets Fatter Every Bounce. Will It Escape?", "He Has to Leave Before He Gets Too Big"], ["At which ring did you lose hope?", "Diet or bigger rings?"]),
    hydre=(hydre, "1 ESCAPES. 2 APPEAR.", "WHEN DOES IT END?", ["1 Escapes, 2 Appear. This Gets Bad Fast", "This Never Ends Well"], ["What if 3 came back each time?", "At what number would you unplug it?"]),
    popcorn=(popcorn, "120 KERNELS. 1 LID.", "WILL THE LID HOLD?", ["120 Popcorn Kernels vs 1 Lid", "Will the Lid Survive the Popcorn?"], ["Salty or sweet?", "What should we put under the lid next?"]),
    boulet=(boulet, "THE BALL GROWS EVERY HIT", "HOW MANY HITS?", ["The Wrecking Ball Grows Every Hit", "How Many Hits Until It All Falls?"], ["How many hits did you guess?", "What should we destroy next?"]),
    oeuf=(oeuf, "HIGHER EVERY TIME", "WHEN DOES THE EGG BREAK?", ["1 Meter, 2 Meters, 4 Meters... When Does the Egg Break?", "This Egg Has No Idea What Is Coming"], ["How high did you guess?", "What should we drop next?"]),
    toilettes=(toilettes, "TWICE AS MANY DUCKS EVERY FLUSH", "WILL IT CLOG?", ["Flushing 124 Rubber Ducks. Will It Clog?", "Do Not Try This With Your Toilet"], ["What should we flush next?", "How many ducks can YOUR toilet take?"]),
    chat_verres=(chat_verres, "HE KNOWS WHAT HE IS DOING", "WILL HE STOP?", ["This Cat Chose Violence", "The Cat Looked at Me and Kept Going"], ["What did your cat break last?", "Guilty or innocent?"]),
    gelee=(gelee, "EVERY HOLE IS SMALLER", "WILL THE JELLY FIT?", ["Will the Jelly Fit Through the Last Hole?", "Every Hole Is Smaller Than the Last"], ["Which hole did you bet on?", "What flavor is this jelly?"]),
    dominos=(dominos, "HOW MUCH BIGGER CAN IT BE?", "WILL IT STILL FALL?", ["Can a Domino Knock Over One Twice Its Size?", "Each Domino Is Bigger. When Does It Fail?"], ["Did you guess the limit?", "How big should the last domino be?"]),
    vache_ballons=(vache_ballons, "1 COW. HOW MANY BALLOONS?", "WILL IT FLY?", ["How Many Balloons to Lift a Cow?", "This Cow Is About to Fly"], ["Who should fly next?", "Guess the number BEFORE lift off"]),
    pont=(pont, "HEAVIER EVERY TIME", "WHO BREAKS THE BRIDGE?", ["Mouse, Cat, Pig, Cow... Who Breaks the Bridge?", "1 Bridge vs 8 Animals"], ["Which animal did you bet on?", "Who should cross next?"]),
    machine_a_laver=(machine_a_laver, "WHERE DO SOCKS GO?", "FINALLY, THE ANSWER", ["So THIS Is Where Your Socks Go", "46 Socks Enter. How Many Come Back?"], ["How many socks have you lost?", "What else vanishes in your house?"]),
    glouton=(glouton, "FEED IT UNTIL IT POPS", "HOW MUCH CAN IT EAT?", ["Feeding It Until It Pops", "He Said He Was Still Hungry"], ["What was the last snack too many?", "What should he eat next?"]),
    boule_neige=(boule_neige, "BIGGER EVERY TURN", "WILL THE SNOWMEN SURVIVE?", ["9 Snowmen vs Giant Snowballs", "It Started As a Tiny Snowball"], ["Who deserved to survive?", "Name the last snowman"]),
    soda=(soda, "SHAKE. SHAKE. SHAKE.", "WHEN WILL IT POP?", ["Do NOT Shake This Bottle", "How Many Shakes Until It Pops?"], ["How many shakes did you guess?", "Who would you hand this bottle to?"]),
    zombies=(zombies, "1 ZOMBIE. A FEW DOCTORS.", "CAN THEY SAVE EVERYONE?", ["1 Zombie vs 80 Humans and a Few Doctors", "Can the Doctors Stop This?"], ["How long would you last?", "More doctors or more running?"]),
    tornade=(tornade, "F1 TO F5", "WHAT SURVIVES?", ["What Survives an F5 Tornado?", "The Cow Did Not Expect This"], ["What did you think would survive?", "What should we throw in next?"]),
    gravite_folle=(gravite_folle, "GRAVITY KEEPS TURNING", "HOW MANY GET OUT?", ["Gravity Changes Its Mind Every Second", "36 Balls, 1 Exit, Broken Gravity"], ["How many did you guess?", "Would you get out?"]),
    peinture=(peinture, "THE BALLS ARE PAINTING SOMETHING", "WHAT IS IT?", ["Guess the Picture Before It Is Finished", "The Balls Are Painting Something Weird"], ["When did you recognize it?", "What should they paint next?"]),
    piano=(piano, "EVERY TOUCH CUTS A ROPE", "SAVE THE DUCK!", ["1 Duck. 1 Piano. 9 Ropes.", "The Duck Has No Idea"], ["Team duck or team piano?", "Which rope scared you?"]),
    foreuse=(foreuse, "DIGGING THROUGH THE EARTH", "CAN IT REACH THE CORE?", ["Can a Ball Dig to the Center of the Earth?", "6,371 KM Straight Down"], ["What would you find down there?", "Which layer did you guess?"]),
    pingouins=(pingouins, "ONE MORE PENGUIN...", "WHEN DOES IT FLIP?", ["How Many Penguins Until It Flips?", "There Is Always Room for One More Penguin"], ["Which penguin ruined it?", "How many did you guess?"]),
    roues=(roues, "4 CARS. 4 WEIRD WHEELS.", "WHICH ONE FAILS?", ["Can Square Wheels Work?", "Triangle Wheels Were a Mistake"], ["Which one would you drive?", "What wheel shape should we try next?"]),
    glacon=(glacon, "THEY MELT WITH EVERY HIT", "HOW MANY MAKE IT?", ["12 Ice Cubes vs Red Hot Balls", "They Melt With Every Hit"], ["How many did you guess?", "What should we melt next?"]),
    bombe=(bombe, "TOUCH SOMEONE TO PASS IT", "WHO IS LEFT AT THE END?", ["Hot Potato, But It Explodes", "12 Animals. 1 Bomb."], ["Who did you root for?", "Which animal should join next?"]),
    poissons=(poissons, "BIG FISH EATS SMALL FISH", "ONLY ONE STAYS", ["75 Fish. Only 1 Stays.", "The Biggest Fish Eats Everyone"], ["Did you spot the last one early?", "Which color did you follow?"]),
    portail=(portail, "FALLING FOREVER", "HOW FAST CAN IT GO?", ["Falling Forever Between 2 Portals", "It Just Keeps Getting Faster"], ["Who should fall next?", "What speed did you guess?"]),
    pieges=(pieges, "27 MOUSETRAPS. 1 BALL.", "WILL THEY ALL SNAP?", ["1 Ball vs 27 Mousetraps", "1 Ball Ruined Everything"], ["How many did you think would be left?", "What should we drop next?"]),
    pendules=(pendules, "16 PENDULUMS. TOTAL CHAOS.", "WILL THEY ALIGN AGAIN?", ["Will They Ever Line Up Again?", "Wait for the Last Second"], ["Did you wait until the end?", "Which color did you follow?"]),
)
