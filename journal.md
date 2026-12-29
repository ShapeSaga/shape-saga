# Journal
- 18/10/2026 — Création du dossier Shape Saga : robot de publication simplifié (réutilise Telegram, hébergement, Buffer de l'ancien
  projet), module Buffer corrigé d'après la doc actuelle (champs « IA » YouTube/Instagram supprimés, mode brouillon pour les tests),
  4 tests passent avec de faux serveurs. Étape suivante : installation par Chahine + test des connexions.

## 2026-10-19 — Session : générateur d'épisodes v1
- Constat : l'histoire « The Last One » exacte est trop rare (1/8000). Nouvelle histoire fréquente : « le dernier survivant »
  (une seule forme s'échappe, les 3 autres tombent espacés) → ~3 % des courses, ≤ 20,5 s, les 4 formes peuvent être héros.
- Ajouté `moteur/` : `generateur.py` (un numéro = un épisode, toujours identique : vérifié par empreinte), `panneaux.py`
  (planches génériques), `animaux.py` (42 animaux du pack), `fabrique.py` (fabrique ce dont le robot a besoin avant chaque cycle),
  `data/textes.json` + `data/themes.json` (155 morales, 60 titres, 40 légendes, 10 décors).
- Les vidéos ne sont plus stockées dans GitHub (`episodes/*.mp4` ignorés sauf EP000) : refaites au besoin.
- `contenu_ia` passé à `true` ; mention IA dans chaque légende.
- Workflow `cycle.yml` : ubuntu-24.04 fixé, installation ffmpeg/cairo/polices, étape « Fabriquer les épisodes ».
- PAS ENCORE TESTÉ sur GitHub (testé en local : 2 épisodes fabriqués en 78 s). Pas encore fait : stories Instagram, sondages,
  autres niveaux de jeu, héros animal pour les « amis » (fantômes encore en formes géométriques).

## 2026-10-19 (suite) — Décors et planches de qualité
- `moteur/decor.py` : 10 décors illustrés (volcans, nuages, marais, montagnes enneigées, lune, dunes, bonbons, forêt, nébuleuse, engrenages),
  murs en vrais matériaux (brique, pierre, glace avec stalactites, grès, rayures bonbon, bois, cristal, métal rivetté, mousse),
  liquide lumineux animé (dégradé, écume, caustiques, bulles, croûte pour lave/métal) et particules (braises, neige, lucioles…).
- `moteur/effets.py` : 13 fonds de planches. Émotion : pluie, vitre, sakura, coucher, aube, plumes, étoiles (lanternes).
  Shonen : vitesse, éclair, aura (flammes), onde de choc, explosion, soleil. Choix par type de scène (`SCENES` : chute / défi / fin).
- La carte finale reprend le fond de la dernière planche en filigrane. `_info.fonds` mémorise les fonds choisis.
- Toujours déterministe (même numéro = même vidéo). Durée de fabrication : 30–45 s par épisode.
- Idées à faire : variantes de plateformes/niveaux, héros en animal aussi pour les amis, effets animés dans les planches (pluie qui tombe,
  éclairs qui clignotent), stories Instagram.

## 2026-10-20 — v3 : scénarios, niveaux, musique, rendu « fait main » (réponse au retour : « répétitif, ça fait IA »)
- Constat de l'utilisateur : les vidéos avaient le même squelette (même niveau, même histoire, mêmes planches), seuls l'animal et la couleur changeaient.
- 3 scénarios (`moteur/detecteurs.py`) repérés dans de vraies courses, avec des structures différentes :
  « dernier » (survivant seul), « presque » (le dernier à tomber avait presque atteint la sortie : fin triste), « duel » (photo-finish : rival juste derrière).
- 6 architectures de niveaux (`moteur/niveaux.py`) : étages, cheminée, plinko, labyrinthe, escaliers, piliers. Décor variable à chaque épisode (graine + teintes).
- Les 4 amis sont maintenant des animaux (ouverture « cast », fantômes en animaux). Nouvelles planches : intro, espoir, chute, adieu, duel (page diagonale), perdant ;
  onomatopées lettrées à la main, cases de narration, 6 styles d'entrée de planche (impact, glisse, iris, zoom, tourne, coupe).
- Musique (`moteur/musique.py`) : 6 styles (orchestral, thriller, guerre, mélancolie, électro, espoir), mode/tempo/progression tirés par épisode,
  suspense piloté par la course réelle (distance liquide/formes), crescendo, quasi-silence avant le sommet, coup final (triomphal ou dramatique).
- Rendu « fait main » (`moteur/artisanal.py` + filtre ffmpeg) : trait tremblé, encre irrégulière, grain de papier, léger décalage d'impression.
- Toujours déterministe (vérifié par empreinte). Durée de fabrication : ~65 s par épisode.
- Non testé sur GitHub. À faire : effets animés dans les planches, plus de scénarios (rescapé, sacrifice), niveaux avec obstacles mobiles.

## 2026-10-21 — v4 (EN COURS, NON VALIDÉ) : nouveau moteur de jeu et 7 histoires
Retour utilisateur : « la lave ne monte jamais assez (≈20 %), les formes perdent trop tôt, je veux de l'imprévisible (0 à 4 gagnants), des rebonds naturels,
des obstacles animés, une musique plus puissante, des histoires variées (prison avec PV, sacrifice, réussite collective, complot) ».
- `moteur/sim2.py` (nouveau) : rotation réelle des formes, restitution variable, petites rafales aléatoires, obstacles animés (glissières, barres tournantes),
  liquide à profil aléatoire (final 60–100 % du niveau ; linéaire/accélérant/vagues/à-coups), mode PRISON (cellule qui se resserre, PV, dégâts selon impact et masse, porte au plafond).
- `moteur/detecteurs.py` : + sacrifice, trahison, ensemble (union), prison. `moteur/generateur.py` v4 : 7 scénarios, 2 modes.
- `moteur/monteur.py` : dessin des obstacles, rotation des formes, barres de vie ; `moteur/decor.py` : décor « prison ».
- Suno : PAS d'API publique (oct. 2026) ; seulement revendeurs payants / bidouilles non officielles → écarté (0 €).
- VÉRIFIÉ : épisode prison (numéro 1) vu sur planche-contact ; épisode sacrifice (numéro 2) généré mais PAS regardé.
- NON VÉRIFIÉ : trahison, ensemble, dernier/presque/duel avec sim2, obstacles animés à l'image (le test n'en avait aucun), musique à l'écoute,
  exécution sur GitHub Actions. Le « relais coopératif » (interrupteurs/portes) n'est pas fait. Effets de planche toujours fixes.

## 2026-10-26 — Travail direct sur le PC (plus de zip) + validation v4 + Duel de murs (NON ENVOYÉ sur GitHub)
- Le dépôt GitHub Desktop est `D:\ZONE IA\CLAUDE_DB\ShapeSaga\shape-saga`. Sur GitHub il n'y avait que la version du 18/10 (aucune mise à jour 1–4 installée).
  La v4 a été copiée dans ce dossier ; outils installés sur le PC : ffmpeg (winget), pymunk 7.3.1, pycairo, numpy, scipy, tzdata (Python 3.14), polices du projet.
- Validation v4 : les 7 histoires fabriquées et regardées (planches-contact). Durées 20–28 s, fabrication 25–230 s par épisode sur le PC.
- Corrigé : liquide qui n'atteignait pas 60 % quand l'histoire finissait tôt (montée en 10–17 s + partie rejetée si < 60 % au moment décisif) ;
  texte illisible dans les bulles de cri (coupé en 2 lignes, bulles plus grandes) ; répétition (décor, casting et niveau en rotation : jamais deux fois de suite) ;
  texte trop petit des bulles ovales ; ordre de dessin des murs qui rendait la vidéo non reproductible.
- Nouveau : accroche en anglais en haut de l'écran pendant le jeu (s'efface quand une forme approche de la sortie).
- Nouveau mode « Duel de murs » (`moteur/murs.py`), inspiré des vidéos de référence pokyygame : 2 formes sur une grille 7×9, chacune avance ou pose
  un mur (4 chacune), deux IA de niveaux tirés au hasard, 4 histoires (photo, retournement, piège, domination), 4 plateaux (nuit, papier, ardoise, sable),
  planches manga (défi, piège, victoire, perdant), 22–24 s. 4 épisodes sur 18 dans `ORDRE`. Statistiques sur 400 parties : 100 % terminées, gagnants 209/191.
- Vérifié : 7 tests du robot OK ; même numéro = même vidéo (empreinte identique) pour un duel et une histoire classique.
- NON vérifié : exécution sur GitHub Actions, musique à l'écoute, rendu sur téléphone.

## 2026-10-26 (nuit) — Passage en publication réelle
- `mode_test: false` : un ✅ programme désormais VRAIMENT la publication (12 h / 19 h Paris).
- Chaque vidéo envoyée sur Telegram est suivie d'une fiche : statut, date de publication prévue, réseaux, titre YouTube, sondage,
  1er commentaire Instagram, puis la miniature en photo. La miniature = 1re planche forte (ne dévoile pas la fin), transmise à Buffer (thumbnailOffset).
- Sondage : les vrais sondages à boutons n'existent pas dans l'API Buffer → vote en commentaires (ligne dans la légende + 1er commentaire Instagram).
- Vérifié en local (faux Telegram) ; NON vérifié en réel : acceptation de firstComment et thumbnailOffset par Buffer.

## 2026-10-26 (nuit, suite) — Calendrier quotidien (demande de Chahine)
- Chaque soir dès 19 h (passage du robot vers 19 h 07–19 h 15), les 2 vidéos du LENDEMAIN arrivent sur Telegram, une par créneau (12 h et 20 h),
  précédées d'un message « 🌙 Vidéos de mardi 27/10 ». Chahine valide quand il veut la nuit ; chaque vidéo validée est programmée dans Buffer à SON heure.
- ❌ = remplacée au passage suivant (jusqu'à 10 h 30 le jour même). Non validée avant son heure = non publiée (⌛).
- Nouveau `robot/planning.py` (calendrier partagé robot + fabrique) ; la fabrique ne fabrique que pour les créneaux libres.
- 2e créneau passé de 19 h à 20 h. Tests : 11 OK, dont une journée complète simulée (envoi, ✅, ❌ + remplaçant, expiration).

## 2026-10-27 — Audit complet + corrections (du plus grave au moins grave) + planification 7 jours
- Audit par un sous-agent indépendant : 17 constats. Cause n°1 probable des ✅/❌ perdus : un AUTRE programme lit le même bot
  (ancien robot chat-malin : même secret, même cron, répond « Vidéo inconnue ») ; diagnostic réel : clic en attente puis 0 lu.
- Corrigé : une seule lecture Telegram par passe, confirmation au passage suivant seulement (plus aucun clic perdu si un passage
  plante) ; chaque clic traité à part ; alerte « un autre programme lit ton bot @… » ; commandes de secours /ok EP005 et /non EP005.
- Corrigé : fiche enregistrée dès l'envoi Telegram (plus de vidéo envoyée deux fois) ; vidéo hébergée dès l'envoi (plus jamais
  refabriquée) ; createPost Buffer sans nouvel essai automatique (plus de doublon) ; créneau raté -> prochain créneau + alerte ;
  abandon après 3 refus définitifs (quota Buffer préservé) ; état sauvegardé après chaque réseau ; secrets masqués dans les journaux ;
  ménage des vidéos refusées/expirées.
- Rapidité : passage léger (< 1 min, sans ffmpeg/cairo) toutes les 10 min ; outils vidéo installés seulement s'il faut fabriquer ;
  sauvegarde git avec 3 essais.
- Planification : 7 jours d'avance (config cadence.jours_avance), envoi dès qu'il manque des vidéos, par paquets de 4, puis veille ;
  Buffer ne reçoit que les 4 prochains jours (limite de 10 posts de l'offre gratuite), le reste attend validé dans l'état.
- Tests : 16 OK. NON vérifié en réel : tout ce qui précède sur GitHub.

## 2026-10-27 (suite) — Réceptionniste Telegram (Cloudflare Worker) + ❌/🔁 remplacés
- `relais/worker.js` : webhook Telegram ; répond tout de suite « ✅ bien reçu », remplace les 3 boutons par un bouton inactif
  (plus de double clic ✅/❌), garde les clics (KV) ; le robot les lit (GET /clics) et les confirme au passage suivant (POST /ack).
  Un webhook actif bloque aussi tout autre lecteur du bot. Workflow « Installer le réceptionniste » (1 clic, wrangler) ;
  clés dérivées du jeton Telegram (aucun nouveau secret à part Cloudflare).
- ❌ et 🔁 libèrent le créneau : une nouvelle vidéo + miniature est fabriquée et envoyée au passage suivant.
- Réel 27/10 00:36 : le robot corrigé a reçu le ✅ d'EP008 et envoyé EP009–EP012 (semaine). 17 tests OK. Réceptionniste NON encore installé.

## 2026-12-24 — Mode « Will it overflow? » (style validé par Chahine)
- `moteur/billes.py` : 5 verres, ×2 ou ×3, 3 fins réelles (déborde / tient / déborde de quelques billes), 4 palettes, son calé sur les chocs.
- ÉTEINT par défaut : `fabrique.billes_depuis: 0` dans config.yaml ; `billes_part` = part des vidéos (1.0 = toutes). EP160–163 déjà validés en manga → mettre 164 ou plus.
- Vérifié sur PC : 30 combinaisons sur 30 trouvent une partie, 5 vidéos rendues, passage par generateur.py, 28 tests OK. NON vérifié : fabrication sur GitHub (environ 1 min par vidéo sur PC, plus lent là-bas).

## 2026-12-25 — 30 idées loufoques (demande de Chahine)
- `moteur/idees.py` = les 30 scènes (une fonction par idée + table IDEES : textes, titres, questions) ; `moteur/bizarre.py` = moteur commun (physique, dessin, son).
- Même interrupteur que les billes (`billes_depuis` / `billes_part`). Rotation : les 30 passent avant d'en revoir une ; débordement toutes les 6 vidéos ; idée ratée = vidéo de billes à la place.
- Refaire une idée : `py -3.14 moteur/bizarre.py NUMERO DOSSIER cle` (cle = nom dans IDEES). Le résultat vient de la simulation (graine).
- Vérifié sur PC : 30 vidéos complètes de 10 à 26 s, son vers -14 à -16 LUFS, tests OK. NON vérifié : fabrication sur GitHub.

## 2026-12-26 — Ancien stock remplacé par les idées loufoques (demande de Chahine)
- EP152–155 et EP158–163 (animaux) retirés de Buffer par `publication.file_a_vider` (config.yaml) ; remplacés à partir d'EP168.
- YouTube seulement au créneau de 12 h (`youtube_creneaux`) : Buffer y refusait déjà celles de 20 h.
- Chaque push sur main lance le robot ; 6 vidéos fabriquées par passage au lieu de 4.
- Vérifié en réel : 10 retraits sans erreur, EP168–173 fabriqués par GitHub en 5 min et programmés du 27 au 29/12.

## 2026-12-29 — Contrôle du début avant publication (demande de Chahine)
- `moteur/controle_accroche.py` (copie de CLAUDE_DB\30_RESEAUX-SOCIAUX_VIDEO\controle-accroche) : image 1, mouvement et son dès le départ, pause de plus de 3 s, mots interdits.
- `fabrique.py` : une vidéo NEUVE avec un défaut est écartée, son numéro noté dans `etat/refus_accroche.json` et jamais refait ; une vidéo déjà validée n'est jamais écartée ; contrôle en panne = vidéo gardée.
- `bizarre.py` : le temps mort du début est coupé (`temps_mort`), la vidéo commence sur l'action.
- Vérifié sur PC : 28 idées sur 30 passent (21 avant) ; restent refusées sur l'essai : chat_verres, pieges. 46 tests OK.
