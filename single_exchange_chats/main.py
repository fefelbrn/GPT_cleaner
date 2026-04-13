import re
import time
from datetime import datetime, timezone
from typing import Optional, List, Tuple
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

# Assure que la racine du projet (où se trouve config.py) est dans le sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CHATGPT_URL,
    USER_DATA_DIR,
    DEFAULT_TIMEOUT_MS,
    LOGIN_WAIT_MS,
    SCROLL_IDLE_ROUNDS,
    pick_browser_executable,
    CHATGPT_EMAIL,
    CHATGPT_PASSWORD,
)

FRENCH_MONTHS = {
    "janvier": 1,
    "février": 2,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
    "decembre": 12,
}


def parse_date_from_text(s: str) -> Optional[datetime]:
    s = s.strip()

    m = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", s)
    if m:
        y, mo, d = map(int, m.groups())
        return datetime(y, mo, d, tzinfo=timezone.utc)

    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b", s)
    if m:
        d, mo, y = map(int, m.groups())
        return datetime(y, mo, d, tzinfo=timezone.utc)

    m = re.search(r"\b(\d{1,2})\s+([A-Za-zéèêëàâîïôöùûüç]+)\s+(20\d{2})\b", s, re.IGNORECASE)
    if m:
        d = int(m.group(1))
        mon = m.group(2).lower()
        y = int(m.group(3))
        mo = FRENCH_MONTHS.get(mon)
        if mo:
            return datetime(y, mo, d, tzinfo=timezone.utc)

    m = re.search(r"\b([A-Za-zéèêëàâîïôöùûüç]+)\s+(20\d{2})\b", s, re.IGNORECASE)
    if m:
        mon = m.group(1).lower()
        y = int(m.group(2))
        mo = FRENCH_MONTHS.get(mon)
        if mo:
            return datetime(y, mo, 1, tzinfo=timezone.utc)

    return None


def wait_for_sidebar(page, timeout_ms: int) -> bool:
    deadline = time.time() + (timeout_ms / 1000)
    while time.time() < deadline:
        try:
            if page.locator("nav a[href^='/c/'], nav a[href*='/c/']").count() > 0:
                return True
            if page.locator("a[href^='/c/'], a[href*='/c/']").count() > 0:
                return True
        except Exception:
            pass
        page.wait_for_timeout(500)
    return False


def try_auto_login(page) -> None:
    """
    Si des identifiants sont présents dans config, tente une connexion automatique.
    En cas d'échec, laisse simplement l'utilisateur se connecter manuellement.
    """
    if not CHATGPT_EMAIL or not CHATGPT_PASSWORD:
        return

    try:
        # Cliquer sur un bouton / lien "Log in" / "Se connecter"
        for sel in [
            "text=Log in",
            "text=Se connecter",
            "text=Connexion",
            "a[href*='login']",
            "a[href*='auth']",
        ]:
            try:
                page.locator(sel).first.click(timeout=5000)
                break
            except Exception:
                continue

        page.wait_for_timeout(1500)

        # Remplir l'email
        for sel in [
            "input[type='email']",
            "input[name='email']",
            "input[id*='email']",
            "input[autocomplete='username']",
        ]:
            try:
                email_input = page.locator(sel).first
                if email_input.count() > 0:
                    email_input.fill(CHATGPT_EMAIL, timeout=5000)
                    break
            except Exception:
                continue

        # Bouton "Continue" après l'email (si présent)
        for sel in [
            "button:has-text('Continue')",
            "button:has-text('Suivant')",
            "button:has-text('Next')",
        ]:
            try:
                page.locator(sel).first.click(timeout=3000)
                break
            except Exception:
                continue

        page.wait_for_timeout(1500)

        # Remplir le mot de passe
        for sel in [
            "input[type='password']",
            "input[name='password']",
            "input[id*='password']",
            "input[autocomplete='current-password']",
        ]:
            try:
                pwd_input = page.locator(sel).first
                if pwd_input.count() > 0:
                    pwd_input.fill(CHATGPT_PASSWORD, timeout=5000)
                    break
            except Exception:
                continue

        # Bouton de connexion final
        for sel in [
            "button:has-text('Log in')",
            "button:has-text('Se connecter')",
            "button:has-text('Connexion')",
            "button:has-text('Continue')",
        ]:
            try:
                page.locator(sel).first.click(timeout=5000)
                break
            except Exception:
                continue
    except Exception:
        # Si tout échoue, on repassera en mode login manuel.
        return


def get_chat_items(page):
    items = page.locator("nav a[href^='/c/'], nav a[href*='/c/']").all()
    if not items:
        items = page.locator("a[href^='/c/'], a[href*='/c/']").all()
    return items


def scroll_history_to_bottom(page) -> None:
    last_count = -1
    idle = 0
    nav = page.locator("nav").first
    use_nav = False
    try:
        use_nav = nav.count() > 0
    except Exception:
        use_nav = False

    while idle < SCROLL_IDLE_ROUNDS:
        items = get_chat_items(page)
        count = len(items)

        if count == last_count:
            idle += 1
        else:
            idle = 0
            last_count = count

        if use_nav:
            try:
                nav.evaluate("el => { el.scrollTop = el.scrollHeight; }")
            except Exception:
                page.mouse.wheel(0, 1200)
        else:
            page.mouse.wheel(0, 1200)

        page.wait_for_timeout(800)


def extract_date_from_open_chat(page) -> Optional[datetime]:
    try:
        body_text = page.locator("main").inner_text(timeout=5000)
    except Exception:
        body_text = ""

    for line in body_text.splitlines()[:300]:
        dt = parse_date_from_text(line)
        if dt:
            return dt
    return None


def extract_single_exchange_info(page) -> Optional[Tuple[str, Optional[datetime], str]]:
    user_msgs = page.locator("[data-message-author='user']").all()
    assistant_msgs = page.locator("[data-message-author='assistant']").all()

    if len(user_msgs) != 1 or len(assistant_msgs) != 1:
        return None

    try:
        prompt_text = user_msgs[0].inner_text(timeout=3000).strip()
    except Exception:
        return None

    context = prompt_text[:100].replace("\n", " ")

    try:
        title = page.locator("header").inner_text(timeout=2000).strip()
    except Exception:
        title = "(sans titre)"

    dt = extract_date_from_open_chat(page)
    return title, dt, context


def main():
    with sync_playwright() as p:
        exe = pick_browser_executable()
        launch_kwargs = dict(headless=False, viewport={"width": 1280, "height": 900})

        def launch(profile_dir: str, executable: Optional[str]):
            if executable:
                return p.chromium.launch_persistent_context(
                    profile_dir,
                    executable_path=executable,
                    **launch_kwargs,
                )
            return p.chromium.launch_persistent_context(profile_dir, **launch_kwargs)

        try:
            context = launch(USER_DATA_DIR, exe)
        except Exception as e:
            msg = str(e)
            if ("TargetClosedError" in msg) or ("Settings version is not 1" in msg):
                fresh = f"{USER_DATA_DIR}_fresh"
                print(f"Retry avec un profil propre: {fresh}")
                context = launch(fresh, exe)
            else:
                raise

        page = context.new_page()
        page.set_default_timeout(DEFAULT_TIMEOUT_MS)
        page.set_default_navigation_timeout(DEFAULT_TIMEOUT_MS)
        page.goto(CHATGPT_URL, wait_until="domcontentloaded")

        # Tentative de connexion automatique si credentials présents
        try_auto_login(page)

        print("Connecte-toi si besoin, ouvre la sidebar Historique.")
        input("Appuie sur Entrée quand la liste des conversations est visible... ")

        if not wait_for_sidebar(page, LOGIN_WAIT_MS):
            print("Je ne trouve pas la liste des conversations (sidebar).")
            context.close()
            return

        print("Je scrolle tout l'historique...")
        scroll_history_to_bottom(page)

        items = get_chat_items(page)
        if not items:
            print("Impossible de récupérer les conversations.")
            context.close()
            return

        results: List[Tuple[str, Optional[datetime], str]] = []

        for item in items:
            try:
                item.click(timeout=5000)
            except Exception:
                continue

            page.wait_for_timeout(1200)

            info = extract_single_exchange_info(page)
            if info:
                results.append(info)

        print("\n=== Conversations avec 1 prompt + 1 réponse ===")
        for title, dt, ctx in results:
            date_str = dt.date().isoformat() if dt else "inconnue"
            print(f"- Nom : {title}")
            print(f"  Date : {date_str}")
            print(f"  Prompt (100 chars) : {ctx}")
            print()

        print(f"Total : {len(results)} conversations détectées.")
        context.close()


if __name__ == "__main__":
    main()

