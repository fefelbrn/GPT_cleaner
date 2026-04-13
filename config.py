import os
from pathlib import Path

"""Configuration centrale pour tous les scripts cleanGPT."""

# URL principale de ChatGPT
CHATGPT_URL: str = "https://chatgpt.com/"

# Racine du projet (dossier qui contient ce fichier)
PROJECT_ROOT: Path = Path(__file__).resolve().parent

# Dossier de profil Playwright partagé par tous les scripts (toujours à la racine du projet)
USER_DATA_DIR: str = str(PROJECT_ROOT / "chatgpt_profile")

# Timeouts généraux (en millisecondes)
DEFAULT_TIMEOUT_MS: int = 120_000
LOGIN_WAIT_MS: int = 15 * 60_000

# Nombre de "tours à vide" lors du scroll complet de l'historique
SCROLL_IDLE_ROUNDS: int = 6

def _default_browser_candidates() -> list[Path]:
    """Chemins usuels Chrome / Edge sous Windows (sans nom d'utilisateur codé en dur)."""
    candidates: list[Path] = []
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        base = Path(local)
        candidates.extend(
            [
                base / "Google" / "Chrome" / "Application" / "chrome.exe",
                base / "Microsoft" / "Edge" / "Application" / "msedge.exe",
            ]
        )
    candidates.extend(
        [
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        ]
    )
    return candidates


BROWSER_CANDIDATES: list[Path] = _default_browser_candidates()


def pick_browser_executable() -> str | None:
    """
    Renvoie le premier exécutable de navigateur existant parmi BROWSER_CANDIDATES.
    """
    for p in BROWSER_CANDIDATES:
        if p.exists():
            return str(p)
    return None


#
# Identifiants ChatGPT (optionnel, généralement inutile car login manuel dans le navigateur)
# -------------------------------------------------------------------------------
# Par défaut, on les charge depuis un petit fichier texte local
# situé à côté de ce fichier : `chatgpt_credentials.txt`
# (non versionné, à ajouter au .gitignore).
#
# Format attendu de `chatgpt_credentials.txt` :
#   email=ton_email@example.com
#   password=ton_mot_de_passe
#

def _load_credentials_from_file() -> tuple[str, str]:
    creds_path = Path(__file__).with_name("chatgpt_credentials.txt")
    email = ""
    password = ""

    if not creds_path.exists():
        return email, password

    try:
        for line in creds_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.lower().startswith("email="):
                email = line.split("=", 1)[1].strip()
            elif line.lower().startswith("password="):
                password = line.split("=", 1)[1].strip()
    except Exception:
        # En cas de problème de lecture, on laisse les champs vides.
        return "", ""

    return email, password


CHATGPT_EMAIL, CHATGPT_PASSWORD = _load_credentials_from_file()

