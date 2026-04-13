# cleanGPT – delete_chats

Script de suppression de conversations ChatGPT via Playwright.

## Installation

Dans ce dossier :

```powershell
py -m pip install -r requirements.txt
py -m playwright install chrome
```

Selon la configuration, `playwright install chrome` peut nécessiter un PowerShell lancé **en tant qu'administrateur**.

## Utilisation

```powershell
py .\main.py
```

Le script :

1. Ouvre un navigateur contrôlé (Chrome/Edge).
2. Te demande en terminal :
   - 1) **Tout l'historique**
   - 2) Historique **avant** une date (incluse)
   - 3) Historique **après** une date (incluse)
3. Si tu choisis 2 ou 3, il te demande une date :
   - format recommandé **DD/MM/YYYY** (ex: `01/01/2025`)
   - ou **YYYY-MM-DD** (ex: `2025-01-01`)
4. Te propose de faire une **simulation** (DRY RUN) ou une suppression réelle.
5. Ouvre ChatGPT, tu finis Cloudflare + login, ouvres la sidebar Historique, puis tu reviens au terminal et appuies sur **Entrée**.

> Remarque : si ChatGPT / Cloudflare refuse les navigateurs automatisés, la connexion peut échouer (`/api/auth/error`). Dans ce cas, le script ne pourra pas supprimer l'historique.

