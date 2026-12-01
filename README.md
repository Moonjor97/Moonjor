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
| 🎨 **Thèmes** | 6 couleurs d'accent |
| ⌨️ **Raccourcis** | `/` ou `Ctrl K` pour chercher, `Ctrl V` n'importe où pour coller un lien, glisser-déposer de lien, `Espace` lecture/pause, `←/→` ±10 s, `1`–`5` pour changer de page |
| 🍪 **Cookies navigateur** | Pour les vidéos avec restriction d'âge ou réservées aux membres |

## 🚀 Installation

### 1. Prérequis

- **Python 3.9+** : <https://www.python.org/downloads/> (sous Windows, coche « Add Python to PATH »)
- **FFmpeg**, indispensable pour la conversion et les pochettes :
  - Windows : `winget install ffmpeg`
  - macOS : `brew install ffmpeg`
  - Linux : `sudo apt install ffmpeg`
- **Deno** (recommandé), moteur JavaScript que YouTube exige désormais pour fonctionner correctement (Node.js marche aussi) :
  - Windows : `winget install DenoLand.Deno`
  - macOS : `brew install deno`
  - Linux : `curl -fsSL https://deno.land/install.sh | sh`

  Moonjor détecte automatiquement Deno, Node, Bun ou QuickJS et affiche un avertissement s'il n'en trouve aucun.

### 2. Lancer

- **Windows** : double-clique sur `start.bat`
- **macOS / Linux** : `./start.sh`

Au premier lancement, le script crée un environnement virtuel et installe les dépendances. Ensuite, il met simplement yt-dlp à jour (YouTube change souvent, garder yt-dlp à jour évite la plupart des erreurs).

Installation manuelle :

```bash
pip install -r requirements.txt
pip install pywebview   # optionnel : fenêtre native au lieu du navigateur
python run.py
```

Options : `python run.py --browser` (forcer le navigateur), `--port 9000`, `--headless` (serveur seul).

## 📁 Où sont mes fichiers ?

Par défaut dans `~/Music/Moonjor` (modifiable dans **Réglages**). Les réglages et l'historique sont dans `~/.moonjor/`.

Le modèle de nom de fichier utilise la [syntaxe yt-dlp](https://github.com/yt-dlp/yt-dlp#output-template). Exemples :
- `%(artist,uploader)s - %(track,title)s` → `Daft Punk - One More Time.mp3`
- `%(artist,uploader)s/%(track,title)s` → un dossier par artiste

## 🛠️ Structure

```
run.py                 Lanceur (fenêtre native ou navigateur)
moonjor/core.py        Moteur : yt-dlp, file d'attente, réglages, bibliothèque
moonjor/server.py      API locale Flask (127.0.0.1 uniquement) + flux temps réel (SSE)
moonjor/static/        Interface (HTML/CSS/JS sans framework)
```

## 🧪 Tests

```bash
pip install pytest
pytest                     # 49 tests : moteur, API, vraie recherche YouTube et SponsorBlock
pytest -m "not network"    # sans Internet
```

Les tests lancent le vrai pipeline yt-dlp + FFmpeg sur des médias générés et servis localement : formats, débit, tags, pochette carrée, découpe, normalisation, chapitres, annulation, téléchargements simultanés, absence d'écrasement des fichiers, sécurité des chemins.

Test de l'interface dans un vrai navigateur (Playwright) :

```bash
python tests/e2e/server.py &      # Moonjor avec des vidéos de test
node tests/e2e/ui.test.js         # NETWORK=0 pour sauter les étapes YouTube réelles
```

## ❓ Dépannage

- **« Vérification anti-robot » / vidéo restreinte** : active *Cookies du navigateur* dans Réglages (en étant connecté à YouTube dans ce navigateur).
- **Erreur de format / téléchargement qui échoue** : mets yt-dlp à jour (`pip install -U yt-dlp`, ou relance `start.bat` / `start.sh`).
- **Pas de pochette ou pas de MP3** : vérifie que FFmpeg est installé (pastille verte en bas à gauche).

## ⚖️ Usage responsable

Moonjor est destiné à un usage personnel : télécharge uniquement du contenu dont tu as les droits ou que l'auteur autorise (licences libres, tes propres vidéos, etc.). Respecte les conditions d'utilisation de YouTube et le droit d'auteur de ton pays.
