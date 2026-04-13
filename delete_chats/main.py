import re
import time
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeoutError

# Assure que la racine du projet (où se trouve config.py) est dans le sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CHATGPT_URL,
    USER_DATA_DIR,
    DEFAULT_TIMEOUT_MS,
    LOGIN_WAIT_MS,
    pick_browser_executable,
)

DEFAULT_CUTOFF = datetime(2025, 1, 1, tzinfo=timezone.utc)  # 01/01/2025 (valeur par défaut)

def wait_for_chatgpt_app(page, timeout_ms: int) -> bool:
    """
    Attends que l'app ChatGPT soit réellement chargée.
    Retourne True si on voit soit la liste de conversations, soit la zone principale.
    """
    deadline = time.time() + (timeout_ms / 1000)

    # Selecteurs "large" (UI susceptible de changer)
    sidebar_sel = "nav a[href^='/c/'], nav a[href*='/c/']"
    sidebar_alt_sel = "a[href^='/c/'], a[href*='/c/']"
    main_sel = "main"

    while time.time() < deadline:
        try:
            # Si la sidebar est visible, c'est bon signe
            if page.locator(sidebar_sel).count() > 0 or page.locator(sidebar_alt_sel).count() > 0:
                return True
            # Sinon, si le main existe et contient du texte/éléments, on considère chargé
            if page.locator(main_sel).count() > 0:
                return True
        except Exception:
            pass
        page.wait_for_timeout(500)

    return False

def parse_date_from_text(s: str) -> Optional[datetime]:
    """
    Essaie d'extraire une date à partir de textes courants.
    Supporte: YYYY-MM-DD, DD/MM/YYYY, MM/DD/YYYY (approx), etc.
    Retourne en UTC.
    """
    s = s.strip()

    # YYYY-MM-DD
    m = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", s)
    if m:
        y, mo, d = map(int, m.groups())
        return datetime(y, mo, d, tzinfo=timezone.utc)

    # DD/MM/YYYY ou MM/DD/YYYY -> on suppose DD/MM/YYYY (fr) si ambigu
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b", s)
    if m:
        a, b, y = map(int, m.groups())
        # Heuristique FR: si a>12 => forcément DD/MM
        if a > 12:
            d, mo = a, b
        elif b > 12:
            mo, d = a, b
        else:
            d, mo = a, b
        return datetime(y, mo, d, tzinfo=timezone.utc)

    return None


def parse_user_date(date_str: str) -> datetime:
    """
    Date entrée par l'utilisateur.
    Format recommandé: DD/MM/YYYY (ex: 01/01/2025).
    Accepté aussi: YYYY-MM-DD (ex: 2025-01-01).
    """
    s = date_str.strip()
    try:
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s):
            return datetime.strptime(s, "%d/%m/%Y").replace(tzinfo=timezone.utc)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except Exception:
        pass
    raise ValueError("Format de date invalide")


def ask_yes_no(prompt: str, default: bool = True) -> bool:
    default_hint = "O/n" if default else "o/N"
    while True:
        ans = input(f"{prompt} [{default_hint}] ").strip().lower()
        if not ans:
            return default
        if ans in {"o", "oui", "y", "yes"}:
            return True
        if ans in {"n", "non", "no"}:
            return False
        print("Réponse invalide. Tape 'o' ou 'n'.")


def prompt_user_choices(force_dry_run: Optional[bool] = None) -> tuple[str, Optional[datetime], bool]:
    print("Que veux-tu supprimer ?")
    print("  1) Tout l'historique")
    print("  2) Tout l'historique AVANT une date (incluse)")
    print("  3) Tout l'historique APRÈS une date (incluse)")
    print()

    mode = ""
    while mode not in {"1", "2", "3"}:
        mode = input("Choix (1/2/3): ").strip()

    cutoff: Optional[datetime] = None
    if mode in {"2", "3"}:
        print("Entre une date au format DD/MM/YYYY (ex: 01/01/2025).")
        print("Tu peux aussi utiliser YYYY-MM-DD (ex: 2025-01-01).")
        while True:
            s = input("Date: ").strip()
            try:
                cutoff = parse_user_date(s)
                break
            except ValueError:
                print("Date invalide. Exemple: 01/01/2025")

    if force_dry_run is None:
        dry_run = not ask_yes_no("Confirme-tu la suppression réelle ? (sinon simulation)", default=False)
    else:
        dry_run = force_dry_run
        if dry_run:
            print("Mode simulation : aucune conversation ne sera supprimée.")
        else:
            print("Mode réel : les suppressions seront appliquées dans ChatGPT.")
    return mode, cutoff, dry_run


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Supprime des conversations ChatGPT via Playwright.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Forcer la simulation (aucune suppression, pas de question).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Forcer les suppressions réelles (pas de question ; attention).",
    )
    args = parser.parse_args()
    if args.dry_run and args.live:
        parser.error("Choisis soit --dry-run soit --live, pas les deux.")

    force: Optional[bool] = None
    if args.dry_run:
        force = True
    elif args.live:
        force = False

    mode, cutoff, dry_run = prompt_user_choices(force_dry_run=force)

    with sync_playwright() as p:
        launch_kwargs = dict(
            headless=False,
            viewport={"width": 1280, "height": 900},
        )

        def launch_with(profile_dir: str, executable_path: Optional[str] = None):
            # On préfère executable_path (navigateur système) pour éviter les crashes du Chromium Playwright.
            if executable_path:
                return p.chromium.launch_persistent_context(
                    profile_dir,
                    executable_path=executable_path,
                    **launch_kwargs,
                )
            return p.chromium.launch_persistent_context(profile_dir, **launch_kwargs)

        preferred_exe: Optional[str] = pick_browser_executable()

        try:
            context = launch_with(USER_DATA_DIR, preferred_exe)
        except Exception as e:
            # Si le profil est corrompu/incompatible, on retente avec un profil vierge.
            msg = str(e)
            needs_fresh_profile = ("Settings version is not 1" in msg) or ("TargetClosedError" in msg)
            if needs_fresh_profile:
                fresh_profile = f"{USER_DATA_DIR}_fresh"
                print(f"Le navigateur a crash au démarrage (profil). Retry avec un profil propre: {fresh_profile}")
                context = launch_with(fresh_profile, preferred_exe)
            else:
                # Fallback: Chromium Playwright sans channel
                context = launch_with(USER_DATA_DIR, None)
        page = context.new_page()
        page.set_default_timeout(DEFAULT_TIMEOUT_MS)
        page.set_default_navigation_timeout(DEFAULT_TIMEOUT_MS)
        page.goto(CHATGPT_URL, wait_until="domcontentloaded")

        print("Connecte-toi si besoin, puis reviens ici. (Ctrl+C pour arrêter)")
        input("Appuie sur Entrée quand tu es connecté et que la liste des conversations est visible... ")

        # Attendre que Cloudflare/login/UI soit terminé et que l'app soit chargée
        if not wait_for_chatgpt_app(page, LOGIN_WAIT_MS):
            try:
                page.screenshot(path="chatgpt_load_issue.png", full_page=True)
                print("Capture enregistrée: chatgpt_load_issue.png")
            except Exception:
                pass

            print("Je ne vois pas l'app ChatGPT chargée après l'attente.")
            print("Solutions (dans l'ordre):")
            print(" - Recharge la page (F5) et attends 1-2 minutes.")
            print(" - Ferme le script, puis supprime le dossier 'chatgpt_profile' à la racine du projet GPT_cleaner, et relance.")
            print(" - Teste d'ouvrir chatgpt.com dans Chrome normal, connecte-toi, puis relance le script.")
            context.close()
            return

        # Astuce: s'assurer que la sidebar est visible
        try:
            page.wait_for_timeout(800)
        except Exception:
            pass

        deleted = 0
        scanned = 0

        # Boucle: on essaie de prendre la 1ère conversation (la plus récente),
        # on ouvre, on lit une date (si trouvable), sinon on passe.
        # Puis on supprime si < cutoff.
        #
        # Note: l'ordre et les sélecteurs peuvent changer.
        while True:
            # Rafraîchir la liste des items de la sidebar
            # Sélecteurs volontairement larges
            items = page.locator("nav a[href^='/c/'], nav a[href*='/c/']").all()
            if not items:
                # Essai alternatif (certaines UI mettent la liste ailleurs)
                items = page.locator("a[href^='/c/'], a[href*='/c/']").all()

            if not items:
                print("Je ne trouve pas la liste des conversations. Vérifie que la sidebar Historique est ouverte.")
                break

            # Prendre un item en haut de la liste
            item = items[0]
            title = ""
            try:
                title = item.inner_text(timeout=1000).strip()
            except Exception:
                title = "(sans titre)"

            # Ouvrir la conversation
            try:
                item.click(timeout=2000)
            except PWTimeoutError:
                print("Click timeout, retry...")
                page.wait_for_timeout(800)
                continue

            page.wait_for_timeout(1000)

            scanned += 1

            # Trouver une date visible dans la page (UI dépendante).
            # On tente d'extraire une date de plusieurs endroits possibles.
            date_found = None

            # 1) Certains écrans affichent une date dans des sections type "January 2025" etc.
            # On scanne un peu de texte global (limité).
            try:
                body_text = page.locator("main").inner_text(timeout=2000)
            except Exception:
                body_text = ""

            # Cherche d'abord une date explicite
            # (ça peut échouer si la conversation n'affiche pas de date)
            for line in body_text.splitlines()[:200]:
                dt = parse_date_from_text(line)
                if dt:
                    date_found = dt
                    break

            # Si aucune date détectable, on ne supprime pas (safe)
            if not date_found:
                print(f"[{scanned}] '{title}': date introuvable -> skip (sécurité)")
                # Pour éviter de tourner sur le même item, on tente de le "marquer" en le poussant vers le bas:
                # on revient à l'accueil (souvent recharge la liste)
                page.goto(CHATGPT_URL, wait_until="domcontentloaded")
                page.wait_for_timeout(800)
                # Retire l’item courant en scrolant la liste un peu
                page.mouse.wheel(0, 800)
                page.wait_for_timeout(300)
                continue

            # Décision de suppression selon le mode
            should_delete = False
            should_stop = False

            if mode == "1":
                should_delete = True
            elif mode == "2":
                # AVANT (incluse)
                assert cutoff is not None
                should_delete = date_found <= cutoff
                # La liste est en général du plus récent au plus ancien:
                # dès qu'on atteint une date > cutoff, on continue (pas stop);
                # dès qu'on atteint une date <= cutoff, on est dans la zone à supprimer (et on continue à descendre).
                # Si on rencontre ensuite une date > cutoff, c'est probablement un tri non strict -> on ne stop pas.
            elif mode == "3":
                # APRÈS (incluse)
                assert cutoff is not None
                should_delete = date_found >= cutoff
                # Si on est en ordre décroissant, dès qu'on tombe en dessous du cutoff,
                # le reste sera plus ancien => on peut stop.
                if date_found < cutoff:
                    should_stop = True

            action = "DRY_RUN" if dry_run else ("DELETE" if should_delete else "KEEP")
            print(f"[{scanned}] '{title}': {date_found.date()} -> {action}")

            if should_stop:
                break

            if should_delete and (not dry_run):
                # Ouvrir le menu "..." (varie selon UI)
                # On tente plusieurs patterns
                clicked_menu = False
                for sel in [
                    # FR (priorité)
                    "button[aria-label*='Options']",
                    "button[aria-label*='Plus d’options']",
                    "button[aria-label*=\"Plus d'options\"]",
                    "button[aria-label*='Plus']",
                    "button[title*='Options']",
                    "button[title*='Plus']",
                    "role=button[name*='Options']",
                    "role=button[name*='Plus']",
                    # EN (fallback)
                    "button[aria-label*='More']",
                    "button:has-text('...')",
                    "button[title*='More']",
                ]:
                    try:
                        page.locator(sel).first.click(timeout=1500)
                        clicked_menu = True
                        break
                    except Exception:
                        pass

                if not clicked_menu:
                    print("  Menu 'More/Plus' introuvable -> skip")
                    page.goto(CHATGPT_URL, wait_until="domcontentloaded")
                    page.wait_for_timeout(800)
                    page.mouse.wheel(0, 800)
                    continue

                # Cliquer "Delete/Supprimer"
                deleted_clicked = False
                for sel in [
                    # FR (priorité)
                    "text=Supprimer la conversation",
                    "text=Supprimer",
                    "role=menuitem[name*='Supprimer']",
                    "role=button[name*='Supprimer']",
                    "button:has-text('Supprimer')",
                    # EN (fallback)
                    "text=Delete",
                    "text=Supprimer",
                    "role=menuitem[name*='Delete']",
                    "button:has-text('Delete')",
                ]:
                    try:
                        page.locator(sel).first.click(timeout=2000)
                        deleted_clicked = True
                        break
                    except Exception:
                        pass

                if not deleted_clicked:
                    print("  Action 'Delete/Supprimer' introuvable -> skip")
                    page.goto(CHATGPT_URL, wait_until="domcontentloaded")
                    page.wait_for_timeout(800)
                    page.mouse.wheel(0, 800)
                    continue

                # Confirmer (souvent une modale)
                confirmed = False
                for sel in [
                    # FR
                    "role=button[name='Supprimer']",
                    "button:has-text('Supprimer')",
                    # EN
                    "role=button[name='Delete']",
                    "button:has-text('Delete')",
                ]:
                    try:
                        page.locator(sel).last.click(timeout=3000)
                        confirmed = True
                        break
                    except Exception:
                        pass

                if not confirmed:
                    print("  Confirmation introuvable -> skip")
                else:
                    deleted += 1
                    page.wait_for_timeout(1200)

            # Retour à l'accueil pour recharger la liste, puis scroll un peu
            page.goto(CHATGPT_URL, wait_until="domcontentloaded")
            page.wait_for_timeout(800)
            page.mouse.wheel(0, 600)
            page.wait_for_timeout(300)

            # Petite pause anti-détection / anti-rate-limit
            time.sleep(0.5)

        print(f"Terminé. Conversations scannées: {scanned}. Supprimées: {deleted}. dry_run={dry_run}")
        context.close()


if __name__ == "__main__":
    main()