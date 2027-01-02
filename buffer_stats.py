"""Statistiques des posts déjà sortis, LECTURE SEULE, par l'API officielle de Buffer (TikTok, Instagram, YouTube).

Le résultat est chiffré avec la clé publique du PC (demande["certificat"]) : les dépôts sont publics, pas les statistiques.
Quota Buffer : 100 requêtes / 24 h, partagées avec la publication -> MAX_PAGES bas.
"""
import base64
import gzip
import json
import subprocess
import tempfile
from pathlib import Path

MAX_PAGES = 8
Q = """query($o:OrganizationId!,$n:Int,$a:String){posts(first:$n,after:$a,input:{organizationId:$o,
 sort:[{field:dueAt,direction:desc}],filter:{status:[sent]}}){
 pageInfo{hasNextPage endCursor} edges{node{id text dueAt sentAt channelService externalLink metricsUpdatedAt metrics{type value}}}}}"""


def lire(gql, cle, depuis=""):
    """Un post par ligne, du plus récent au plus ancien, jusqu'à la date « depuis » (AAAA-MM-JJ)."""
    org = gql(cle, "{account{organizations{id}}}")["account"]["organizations"][0]["id"]
    posts, apres = [], None
    for _ in range(MAX_PAGES):
        page = gql(cle, Q, {"o": org, "n": 100, "a": apres})["posts"]
        for e in page["edges"]:
            n = e["node"]
            posts.append({"id": n["id"], "reseau": n["channelService"], "quand": n["sentAt"] or n["dueAt"],
                          "texte": (n["text"] or "")[:160], "lien": n["externalLink"], "maj": n["metricsUpdatedAt"],
                          **{m["type"]: m["value"] for m in n["metrics"] or []}})
        apres = page["pageInfo"]["endCursor"]
        if not page["pageInfo"]["hasNextPage"] or (posts and (posts[-1]["quand"] or "") < depuis):
            break
    return posts


def chiffrer(donnees, certificat):
    with tempfile.TemporaryDirectory() as t:
        cert = Path(t) / "c.pem"
        cert.write_text(certificat, encoding="ascii")
        r = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes256", "-outform", "DER", str(cert)],
                           input=gzip.compress(json.dumps(donnees, ensure_ascii=False).encode()), capture_output=True)
        if r.returncode:
            raise RuntimeError("chiffrement impossible")
        return base64.b64encode(r.stdout).decode()
