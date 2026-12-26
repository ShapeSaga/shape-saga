"""Envoi direct des Shorts à YouTube, sans Buffer (Buffer gratuit : 1 Short par 24 h et par chaîne, constaté depuis le 18/12).

Concerne les vidéos dont le créneau n'est pas dans config.yaml > publication.youtube_creneaux (celles de 20 h).
La vidéo est envoyée jusqu'à 36 h avant, en privé avec une heure de publication : YouTube la rend publique à l'heure pile.
Autorisation (une seule fois) : bouton « 🔐 Autoriser YouTube » sur Telegram -> page Google -> réceptionniste Cloudflare
(/youtube, base KV privée) -> le robot l'échange au passage suivant. Jamais dans le dépôt public, jamais dans les journaux.
Secrets GitHub : YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET. Sans eux, cette étape ne fait rien.
Une vidéo n'est jamais envoyée deux fois : l'état passe à « en cours » avant l'envoi du fichier.
"""
from __future__ import annotations

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests

from . import planning
from .etat import PROGRAMME, PUBLIE
from .reseau import requete
from .telegram_bot import echapper

log = logging.getLogger(__name__)
API = "https://www.googleapis.com"
PORTEES = f"{API}/auth/youtube.upload {API}/auth/youtube.readonly"
REDEMANDER = timedelta(hours=24)     # rappel du bouton tant que l'autorisation n'est pas donnée
AVANCE = timedelta(hours=36)         # GitHub ne passe que toutes les 5 à 7 h : on envoie bien avant l'heure
RETARD_MAX = timedelta(hours=12)     # créneau passé depuis plus longtemps : on laisse tomber
ESSAIS_MAX = 3                       # ouvertures d'envoi refusées (aucune vidéo créée) avant d'abandonner


class YouTubeDirect:
    def __init__(self, orch):
        self.o = orch
        self.client_id = (os.environ.get("YOUTUBE_CLIENT_ID") or "").strip()
        self.client_secret = (os.environ.get("YOUTUBE_CLIENT_SECRET") or "").strip()
        self.session = orch.session or requests.Session()
        self._secrets = [self.client_secret]

    # ------------------------------------------------------------------ outils
    def masquer(self, texte: str) -> str:
        texte = self.o.secrets.masquer(texte)
        for v in self._secrets:
            if v and len(v) >= 6:
                texte = texte.replace(v, "***")
        return texte

    @property
    def tg(self) -> str:
        return self.o.secrets.telegram_token

    def etat(self) -> dict:
        return self.o.etat.donnees.setdefault("youtube", {})

    def relais(self) -> str | None:
        return self.o.adresse_relais()

    def cle_relais(self) -> dict:
        return {"X-Cle": hashlib.sha256(f"{self.tg}:robot".encode()).hexdigest()[:48]}

    def etat_oauth(self) -> str:
        return hashlib.sha256(f"{self.tg}:youtube".encode()).hexdigest()[:32]

    def lien_autorisation(self, relais: str) -> str:
        return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
            "client_id": self.client_id, "redirect_uri": relais + "/youtube", "response_type": "code",
            "scope": PORTEES, "access_type": "offline", "prompt": "consent", "state": self.etat_oauth()})

    # ------------------------------------------------------------------ autorisation
    def coffre(self, relais: str) -> dict:
        return requete(self.session, "GET", relais + "/youtube/jeton", headers=self.cle_relais(),
                       etiquette="Réceptionniste YouTube").json()

    def ranger(self, relais: str, chemin: str, corps: dict | None = None) -> None:
        requete(self.session, "POST", relais + chemin, json=corps or {}, headers=self.cle_relais(),
                etiquette="Réceptionniste YouTube")

    def echanger(self, relais: str, code: str) -> str:
        r = requete(self.session, "POST", "https://oauth2.googleapis.com/token", data={
            "code": code, "client_id": self.client_id, "client_secret": self.client_secret,
            "redirect_uri": relais + "/youtube", "grant_type": "authorization_code"},
            accepter=(400, 401), etiquette="Google (autorisation)")
        corps = r.json()
        if not corps.get("refresh_token"):
            raise RuntimeError(f"Google a refusé l'autorisation : {corps.get('error_description') or corps.get('error')}")
        self._secrets.append(corps["refresh_token"])
        return corps["refresh_token"]

    def acces(self, refresh: str) -> str | None:
        """Jeton d'accès d'une heure. None si l'autorisation a été retirée (il faudra la redemander)."""
        r = requete(self.session, "POST", "https://oauth2.googleapis.com/token", data={
            "refresh_token": refresh, "client_id": self.client_id, "client_secret": self.client_secret,
            "grant_type": "refresh_token"}, accepter=(400, 401), etiquette="Google (accès)")
        corps = r.json()
        if corps.get("error") == "invalid_grant":
            return None
        if not corps.get("access_token"):
            raise RuntimeError(f"Google : {corps.get('error_description') or corps.get('error')}")
        self._secrets.append(corps["access_token"])
        return corps["access_token"]

    def chaine(self, jeton: str) -> str:
        r = requete(self.session, "GET", f"{API}/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                    headers={"Authorization": f"Bearer {jeton}"}, etiquette="YouTube chaîne").json()
        return ((r.get("items") or [{}])[0].get("snippet") or {}).get("title", "")

    def demander(self, relais: str) -> None:
        e = self.etat()
        der = e.get("demande_le")
        if der and self.o.maintenant() - datetime.fromisoformat(der) < REDEMANDER:
            return
        nom = echapper(self.o.conf["identite"]["nom_compte"])
        texte = ("🔐 <b>Autorisation YouTube</b>\n"
                 "Pour que la vidéo de 20 h sorte aussi sur YouTube, il faut ton accord une seule fois.\n\n"
                 f"1. Touche le bouton ci-dessous (page Google officielle) et choisis la chaîne <b>{nom}</b>.\n"
                 "2. Si Google affiche « appli non validée » : <i>Paramètres avancés</i> → <i>Accéder</i> "
                 "(normal, c'est ton robot à toi).\n3. Touche <b>Autoriser</b>.\n\nLe robot confirme ici au passage suivant.")
        self.o.bot.appel("sendMessage", json_corps={
            "chat_id": self.o.bot.chat_id, "text": texte, "parse_mode": "HTML", "disable_web_page_preview": True,
            "reply_markup": {"inline_keyboard": [[{"text": "🔐 Autoriser YouTube", "url": self.lien_autorisation(relais)}]]}})
        e["demande_le"] = self.o.maintenant().isoformat()

    def autorisation(self, relais: str) -> str | None:
        """Jeton d'accès prêt à servir, ou None (autorisation demandée sur Telegram)."""
        c = self.coffre(relais)
        refresh = c.get("refresh")
        if refresh:
            self._secrets.append(refresh)
        if c.get("code"):                                                # nouvel accord donné : il l'emporte
            self._secrets.append(c["code"])
            try:
                refresh = self.echanger(relais, c["code"])
            finally:
                self.ranger(relais, "/youtube/code-lu")                 # un code ne sert qu'une fois
            jeton, nom = self.acces(refresh), self.o.conf["identite"]["nom_compte"]
            chaine = self.chaine(jeton) if jeton else ""
            if chaine.replace(" ", "").casefold() != nom.replace(" ", "").casefold():     # jamais sur la chaîne d'un autre projet
                self.etat()["demande_le"] = None
                self.o.bot.envoyer_message(f"❌ Mauvaise chaîne YouTube : « {echapper(chaine or 'aucune')} ». "
                                           f"Recommence avec la chaîne <b>{echapper(nom)}</b>.")
                self.demander(relais)
                return None
            self.ranger(relais, "/youtube/jeton", {"refresh": refresh})
            self.etat().update(autorise_le=self.o.maintenant().isoformat(), demande_le=None)
            self.o.bot.envoyer_message("✅ <b>YouTube autorisé</b> : les vidéos de 20 h sortiront aussi sur YouTube.")
            return jeton
        if not refresh:
            self.demander(relais)
            return None
        jeton = self.acces(refresh)
        if jeton is None:                                                # autorisation retirée côté Google
            self.ranger(relais, "/youtube/oubli")
            self.etat().update(autorise_le=None, demande_le=None)
            self.o.alerter("youtube-retire", "L'autorisation YouTube a été retirée : le robot la redemande.")
            self.demander(relais)
        return jeton

    # ------------------------------------------------------------------ envoi
    def a_envoyer(self) -> list[tuple[str, dict]]:
        t = self.o.maintenant()
        return [(cle, f) for cle, f in sorted(self.o.etat.episodes.items())
                if f["statut"] in (PROGRAMME, PUBLIE) and not f.get("test") and not f.get("youtube_direct")
                and (f.get("abandon") or {}).get("youtube") and "youtube" not in (f.get("programme") or {})
                and f.get("creneau") and f.get("video_url") and f.get("meta") and not f.get("nettoye")
                and t - RETARD_MAX <= datetime.fromisoformat(f["creneau"]) <= t + AVANCE]

    def ouvrir(self, jeton: str, f: dict) -> tuple[str, bytes, bool]:
        """Prépare l'envoi (aucune vidéo n'est encore créée). Renvoie (adresse d'envoi, vidéo, programmée ?)."""
        m, pub = f["meta"], self.o.conf["publication"]
        video = requete(self.session, "GET", f["video_url"], timeout=300, etiquette="Vidéo hébergée").content
        creneau = datetime.fromisoformat(f["creneau"]).astimezone(timezone.utc)
        plus_tard = creneau > self.o.maintenant() + timedelta(minutes=15)
        statut = {"privacyStatus": "private" if plus_tard else "public", "selfDeclaredMadeForKids": False,
                  "containsSyntheticMedia": bool(pub.get("contenu_ia"))}
        if plus_tard:
            statut["publishAt"] = creneau.strftime("%Y-%m-%dT%H:%M:%SZ")
        texte = f"{m.get('youtube_description') or m.get('legende', '')}\n\n{' '.join(m.get('hashtags') or [])}".strip()
        corps = {"snippet": {"title": m["titre"][:100], "description": texte,
                             "categoryId": str(pub["buffer"].get("youtube_categorie", "24"))}, "status": statut}
        r = requete(self.session, "POST", f"{API}/upload/youtube/v3/videos",
                    params={"uploadType": "resumable", "part": "snippet,status"}, json=corps,
                    headers={"Authorization": f"Bearer {jeton}", "X-Upload-Content-Type": "video/mp4",
                             "X-Upload-Content-Length": str(len(video))}, etiquette="YouTube ouverture d'envoi")
        return r.headers["Location"], video, plus_tard

    def envoyer(self, jeton: str, cle: str, f: dict) -> None:
        def detail(exc):
            return self.masquer(f"{exc} {getattr(exc, 'corps', '')}")[:400]
        try:
            adresse, video, plus_tard = self.ouvrir(jeton, f)
        except Exception as exc:  # noqa: BLE001
            f["youtube_essais"] = f.get("youtube_essais", 0) + 1
            if f["youtube_essais"] >= ESSAIS_MAX:
                f["youtube_direct"] = "échec : " + detail(exc)
            self.o.alerter(f"yt-ouverture-{cle}", f"{cle} : YouTube refuse l'envoi (essai {f['youtube_essais']}/{ESSAIS_MAX}). {detail(exc)}")
            return
        f["youtube_direct"] = "en cours"
        self.o.etat.sauvegarder()
        try:
            v = requete(self.session, "PUT", adresse, data=video, timeout=600, tentatives=1, etiquette="YouTube envoi",
                        headers={"Authorization": f"Bearer {jeton}", "Content-Type": "video/mp4"}).json()
        except Exception as exc:  # noqa: BLE001  (la vidéo est peut-être arrivée : jamais de nouvel essai seul)
            f["youtube_direct"] = "échec : " + detail(exc)
            self.o.alerter(f"yt-direct-{cle}", f"{cle} : envoi à YouTube interrompu, à vérifier dans YouTube Studio. {detail(exc)}")
            return
        f["youtube_id"] = v["id"]
        f["youtube_direct"] = f"{v['status'].get('privacyStatus')} / {v['status'].get('publishAt') or v['status'].get('uploadStatus')}"
        self.o.etat.sauvegarder()
        quand = "publication " + planning.en_clair(datetime.fromisoformat(f["creneau"]), self.o.conf["cadence"]) if plus_tard else "en ligne"
        self.o.bot.envoyer_message(f"▶️ <b>{echapper(cle)}</b> envoyé à YouTube, {echapper(quand)}\nhttps://youtube.com/shorts/{v['id']}")

    def cycle(self) -> None:
        if not (self.client_id and self.client_secret):
            return
        relais = self.relais()
        liste = self.a_envoyer()
        if not relais or (self.etat().get("autorise_le") and not liste):
            return
        jeton = self.autorisation(relais)
        for cle, f in liste if jeton else []:
            self.envoyer(jeton, cle, f)
            self.o.etat.sauvegarder()
