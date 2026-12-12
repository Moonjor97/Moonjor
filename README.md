# 🌙 Moonjor

**Télécharge ta musique depuis YouTube avec une interface soignée.**
Recherche, colle un lien (vidéo, playlist, YouTube Music) et récupère des fichiers propres, avec pochette et tags, prêts pour ta bibliothèque.

Moonjor est une application locale : un petit serveur Python (Flask + [yt-dlp](https://github.com/yt-dlp/yt-dlp)) avec une interface web qui s'ouvre dans une fenêtre native (pywebview) ou dans ton navigateur. Rien ne sort de ta machine, à part les requêtes vers YouTube.

## ✨ Fonctionnalités

| | |
|---|---|
| 🔎 **Recherche intégrée** | Cherche sur YouTube sans quitter l'app, avec aperçu vidéo intégré |
| 🔗 **Liens & playlists** | Vidéos, playlists, YouTube Music. Sélection des titres à la carte, filtre dans la playlist |
| 🎧 **Formats** | MP3, M4A, OPUS, FLAC, WAV et **MP4 vidéo** (360p → 4K) |
| 🎚️ **Qualité** | 128 → 320 kbps, ou sans perte |
| 🖼️ **Pochette** | Miniature intégrée comme cover, avec **recadrage carré** façon album |
| 🏷️ **Tags** | Titre, artiste, album, date. Détection auto de « Artiste - Titre » et nettoyage de « (Official Video) », « [Lyrics] »… Tu peux tout modifier avant le téléchargement |
| ✂️ **Découpe** | Double glissière pour ne garder qu'un extrait, ou découpe en un clic sur un chapitre |
| 📚 **Chapitres** | Option pour découper un mix ou un album en un fichier par chapitre |
| 🔊 **Normalisation** | Volume homogène (−14 LUFS, comme Spotify) |
| ⏭️ **SponsorBlock** | Coupe automatiquement intros, sponsors et passages non musicaux |
| ⚡ **File parallèle** | 1 à 8 téléchargements simultanés, progression, vitesse et temps restant en direct, annuler/réessayer |
| 🎵 **Lecteur intégré** | Bibliothèque en grille ou en liste, lecture avec visualiseur audio, aléatoire, répétition, touches multimédia |
| 🕘 **Historique** | Retrouve et re-télécharge en un clic |
| 🎛️ **Studio** | Importe tes propres fichiers (bouton ou glisser-déposer) et remasterise-les : Clarté, Punch, Volume homogène, Nettoyage ou Mastering complet, avec écoute avant/après au même volume |
| 🎨 **Interface** | Thème sombre « Nuit maîtrisée », barre de titre aux couleurs de l'app, 6 couleurs d'accent, polices intégrées (marche hors ligne) |
| ⌨️ **Raccourcis** | `/` ou `Ctrl K` pour chercher, `Ctrl V` n'importe où pour coller un lien, glisser-déposer de lien, `Espace` lecture/pause, `←/→` ±10 s, `1`–`5` pour changer de page |
| 🎤 **Paroles** | Intégrées au fichier + `.lrc` synchronisé, affichage karaoké dans le lecteur |
| 🧩 **Extension Chrome** | Bouton « Télécharger avec Moonjor » sous chaque vidéo YouTube |
| 🔔 **Notifications** | Notification système à la fin des téléchargements |
| 🔄 **Mises à jour** | yt-dlp mis à jour automatiquement depuis l'interface |
| 🏷️ **Éditeur de tags** | Corrige titre, artiste, album, année, piste, genre et pochette après coup, renommage automatique |
| 📋 **Import de listes** | Colle ou glisse plusieurs liens, ou importe un `.txt` / `.csv` |
| 🔄 **Mise à jour de Moonjor** | Nouvelle version proposée dans l'app, installée et relancée en un clic |
| 🖥️ **Zone de notification** | Fermer la fenêtre garde Moonjor actif ; option « Démarrer avec Windows » |
| 🐞 **Rapport de bug** | « Signaler un problème » prépare un rapport (sans données perso) à relire avant envoi |
| 🍪 **Cookies navigateur** | Pour les vidéos avec restriction d'âge ou réservées aux membres |

## 🚀 Installation

### Windows : installateur (recommandé)

1. Télécharge **`Moonjor-Setup-x.y.z.exe`** :
   - **Releases** du dépôt GitHub (versions publiées), ou
   - onglet **Actions** → dernière exécution réussie de « Installateur Windows » → section *Artifacts*.
2. Double-clique dessus et suis l'assistant. Aucun droit administrateur n'est nécessaire.

Tout est inclus : Python, **FFmpeg** et **Deno**, rien d'autre à installer. L'installateur crée les raccourcis (menu Démarrer, bureau), le lien `moonjor://` utilisé par l'extension Chrome et un désinstalleur (Paramètres → Applications).

> Windows SmartScreen peut afficher « Windows a protégé votre ordinateur », car l'installateur n'est pas signé numériquement (un certificat coûte plusieurs centaines d'euros par an). Clique sur **Informations complémentaires → Exécuter quand même**.

### Depuis le code source (Windows, macOS, Linux)

Prérequis : **Python 3.9+**, **FFmpeg** (`winget install ffmpeg`, `brew install ffmpeg`, `sudo apt install ffmpeg`) et **Deno** (`winget install DenoLand.Deno`, `brew install deno`, `curl -fsSL https://deno.land/install.sh | sh`) ou Node.js. YouTube exige désormais un moteur JavaScript.

- **Windows** : double-clique sur `start.bat`
- **macOS / Linux** : `./start.sh`

Ou à la main : `pip install -r requirements.txt` puis `python run.py` (`--browser`, `--port 9000`, `--headless`).

## 🧩 Extension Chrome

Un bouton **Télécharger avec Moonjor** apparaît sous chaque vidéo YouTube (et en bas à droite sur YouTube Music). La flèche ouvre un menu pour choisir MP3, M4A, FLAC, OPUS, MP4, ou toute la playlist. L'icône de l'extension affiche la vidéo de l'onglet et la progression des téléchargements. Un clic droit sur un lien YouTube propose aussi « Télécharger avec Moonjor ».

Installation : Moonjor → **Réglages → Extension Chrome → Ouvrir**, puis dans Chrome :
1. `chrome://extensions` → active le **Mode développeur** (en haut à droite)
2. **Charger l'extension non empaquetée** → choisis ce dossier

Moonjor doit être lancé. S'il est fermé, le bouton propose de le démarrer : Windows ouvre l'application via le lien `moonjor://` et le téléchargement démarre tout seul. L'extension marche aussi dans Edge, Brave et Opera. Le Chrome Web Store refuse les extensions de téléchargement YouTube, d'où l'installation manuelle.

## 🎛️ Studio : importer et remasteriser

- **Importer** : bouton « Importer » (Bibliothèque ou Studio), ou glisse des fichiers audio sur la fenêtre (MP3, M4A, FLAC, OPUS, OGG, WAV, AAC). Ils sont copiés dans le sous-dossier `Importés` de ta bibliothèque, avec leur fichier `.lrc` s'il existe.
- **Remasteriser** : choisis un ou plusieurs morceaux, un préréglage et une intensité (légère, normale, forte), puis le format du fichier créé (FLAC 24 bits, MP3 320 kbps, ou le même que l'original).
  - *Clarté* : aigus et voix ravivés, y compris au-dessus de la coupure des MP3 (excitateur d'harmoniques).
  - *Punch* : basses plus présentes, compression douce.
  - *Volume homogène* : tous les titres à −14 LUFS, sans toucher au son.
  - *Nettoyage* : souffle, clics et grésillements réduits.
  - *Mastering complet* : tout combiné, plus une légère largeur stéréo ; les titres trop faibles remontent à −11 LUFS.
- **Avant / après** : 20 secondes du morceau, l'original et le remaster joués en même temps au même volume ; on bascule avec le bouton ou les touches `A` et `B`.
- **L'original n'est jamais modifié** : le résultat s'appelle « Titre (Remaster).flac », à côté de l'original, avec ses tags, sa pochette et ses paroles. Les remasters passent par la même file d'attente que les téléchargements.
- Un remaster ne recrée pas ce que la compression a effacé : il rend le son plus clair, plus équilibré et plus régulier. Un limiteur garde toujours les crêtes sous −1 dB.

## 🎤 Paroles, notifications, mises à jour

- **Paroles** : récupérées sur [LRCLIB](https://lrclib.net) (base libre et gratuite), intégrées au fichier (lisibles par la plupart des lecteurs) et enregistrées dans un fichier `.lrc` synchronisé. Dans le lecteur de Moonjor, le bouton 🎤 (ou la touche `L`) affiche les paroles en mode karaoké ; clique sur une ligne pour y sauter. Pour un ancien titre sans paroles : « Chercher les paroles ».
- **Notifications** : une notification Windows (ou macOS/Linux) quand un téléchargement se termine pendant que Moonjor est en arrière-plan, avec la pochette et un bouton « Ouvrir le dossier ». Plusieurs téléchargements sont regroupés en une seule notification.
- **Mises à jour de yt-dlp** : vérifiées au démarrage et installées automatiquement (désactivable). Réglages → « Moteur yt-dlp » affiche la version et propose Vérifier, Mettre à jour, Redémarrer. Dans l'application installée, la mise à jour se télécharge depuis PyPI, sa somme de contrôle est vérifiée, et elle est utilisée au prochain démarrage.

## 🔄 Mises à jour de Moonjor

Moonjor vérifie au démarrage, puis deux fois par jour, si une nouvelle version est publiée dans les **Releases** du dépôt GitHub. Si c'est le cas :
1. un bandeau « Moonjor x.y.z est disponible » s'affiche (avec les nouveautés), plus une notification Windows ;
2. **Mettre à jour** télécharge l'installateur et vérifie son empreinte **SHA-256** (une mise à jour sans empreinte est refusée) ;
3. **Installer et redémarrer** : Moonjor se ferme, s'installe par-dessus en silence et se relance. Réglages, historique et musique sont conservés.

**Publier une nouvelle version** (pour toi, le développeur) :
1. change la version dans `moonjor/__init__.py` et `packaging/version_info.txt` (et `extension/manifest.json` si l'extension change) ;
2. écris les nouveautés dans `CHANGELOG-release.md` ;
3. `git tag v1.3.0 && git push origin v1.3.0`.

GitHub Actions teste tout sous Windows, construit l'installateur et publie la Release avec le `.exe` et son empreinte. Tous les Moonjor installés la proposent ensuite. Si le tag ne correspond pas à la version du code, la publication s'arrête.

## 🖥️ Zone de notification et démarrage

- **Fermer la fenêtre** laisse Moonjor actif dans la zone de notification (près de l'horloge), pour que les téléchargements continuent et que l'extension Chrome marche toujours. Clic sur l'icône : rouvrir ; clic droit → **Quitter Moonjor**. Désactivable dans Réglages.
- **Démarrer avec Windows** (Réglages) : Moonjor se lance discrètement à l'ouverture de session, sans fenêtre. La désinstallation retire cette entrée.
- Relancer Moonjor alors qu'il tourne déjà **rouvre sa fenêtre** au lieu d'en démarrer un second.

## 🐞 Un problème ?

Réglages → **Aide → Signaler un problème** : décris ce qui s'est passé, Moonjor ajoute la version, le système et les dernières erreurs, en remplaçant ton nom d'utilisateur par `<utilisateur>` dans les chemins. Le rapport s'ouvre sur GitHub, où tu le relis avant de l'envoyer : rien n'est envoyé automatiquement. Chaque téléchargement en erreur a aussi un bouton « Signaler ». Le journal (`moonjor.log`) s'ouvre depuis le même endroit.

## 📁 Où sont mes fichiers ?

Par défaut dans le dossier **Musique** de Windows (même s'il est dans OneDrive), sous-dossier `Moonjor` (modifiable dans **Réglages**). Les réglages et l'historique sont dans `~/.moonjor/`.

Le modèle de nom de fichier utilise la [syntaxe yt-dlp](https://github.com/yt-dlp/yt-dlp#output-template). Exemples :
- `%(artist,uploader)s - %(track,title)s` → `Daft Punk - One More Time.mp3`
- `%(artist,uploader)s/%(track,title)s` → un dossier par artiste

## 🛠️ Structure

```
run.py                 Lanceur (fenêtre native ou navigateur)
moonjor/core.py        Moteur : yt-dlp, file d'attente, réglages, bibliothèque
moonjor/lyrics.py      Paroles (LRCLIB), intégration aux fichiers, .lrc
moonjor/notify.py      Notifications système
moonjor/updater.py     Mises à jour de yt-dlp
moonjor/app_update.py  Mises à jour de Moonjor (GitHub Releases)
moonjor/tags.py        Éditeur de tags et de pochette
moonjor/studio.py      Studio : import de fichiers, remaster FFmpeg, aperçu avant/après
moonjor/desktop.py     Zone de notification, démarrage avec Windows, barre de titre
moonjor/diagnostics.py Journal et rapport de bug
extension/             Extension Chrome (Manifest V3)
packaging/             PyInstaller, Inno Setup, icônes, tests de l'exécutable et de l'installateur
moonjor/server.py      API locale Flask (127.0.0.1 uniquement) + flux temps réel (SSE)
moonjor/static/        Interface (HTML/CSS/JS sans framework)
```

## 🧪 Tests

```bash
pip install pytest
pytest                     # 135 tests : moteur, API, sécurité, paroles, tags, mises à jour, zone de notification, YouTube/SponsorBlock/LRCLIB/GitHub réels
pytest -m "not network"    # sans Internet
```

Les tests lancent le vrai pipeline yt-dlp + FFmpeg sur des médias générés et servis localement : formats, débit, tags, pochette carrée, découpe, normalisation, chapitres, annulation, téléchargements simultanés, absence d'écrasement des fichiers, sécurité des chemins.

Test de l'interface dans un vrai navigateur (Playwright) :

```bash
python tests/e2e/server.py &      # Moonjor avec des vidéos de test
node tests/e2e/ui.test.js         # NETWORK=0 pour sauter les étapes YouTube réelles
PORT=8765 python tests/e2e/server.py & node tests/e2e/extension.test.js   # extension Chrome
```

L'installateur Windows est construit et testé par GitHub Actions (`.github/workflows/windows-installer.yml`) sur une vraie machine Windows : tests, compilation PyInstaller, test de l'exécutable, puis installation silencieuse, lancement, lien `moonjor://` et désinstallation. Pour publier une version : `git tag v1.1.0 && git push --tags`, l'installateur est alors joint à une Release GitHub.

## ❓ Dépannage

- **Cookies du navigateur** : sous Windows, Chrome et Edge chiffrent désormais leurs cookies d'une façon que yt-dlp ne sait pas lire. Utilise **Firefox** (connecté à YouTube).
- **« Vérification anti-robot » / vidéo restreinte** : active *Cookies du navigateur* dans Réglages (en étant connecté à YouTube dans ce navigateur).
- **Erreur de format / téléchargement qui échoue** : mets yt-dlp à jour (`pip install -U yt-dlp`, ou relance `start.bat` / `start.sh`).
- **Pas de pochette ou pas de MP3** : vérifie que FFmpeg est installé (pastille verte en bas à gauche).

## ⚖️ Usage responsable

Moonjor est destiné à un usage personnel : télécharge uniquement du contenu dont tu as les droits ou que l'auteur autorise (licences libres, tes propres vidéos, etc.). Respecte les conditions d'utilisation de YouTube et le droit d'auteur de ton pays.
