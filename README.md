# cleanGPT – Outillage ChatGPT via Playwright

Projet **cleanGPT** : ensemble de petits scripts Python pour **inspecter et nettoyer l'historique ChatGPT** à partir d'un navigateur automatisé (Playwright).

> Attention : ChatGPT / Cloudflare peuvent refuser les navigateurs automatisés (`/api/auth/error`, captcha, etc.).  
> Dans ce cas, les scripts ne pourront pas se connecter ni lire/supprimer l'historique.

## Structure du projet

- `delete_chats/`
  - `main.py` : script de **suppression** de conversations selon la date.
  - `requirements.txt`
  - `README.md`

- `oldest_chat_info/`
  - `main.py` : script qui remonte le **chat le plus ancien** (nom + date estimée).
  - `requirements.txt`
  - `README.md`

- `single_exchange_chats/`
  - `main.py` : script qui liste les chats avec **1 prompt utilisateur + 1 réponse assistant** (nom, date, début du prompt).
  - `requirements.txt`
  - `README.md`

## Prérequis globaux

- Python 3.11+ installé (commande `py` ou `python` disponible).
- Connexion à Internet vers `https://chatgpt.com/`.
- Playwright + navigateurs installés (au moins Chrome/Chromium).
 - Un fichier local de configuration d'identifiants (voir ci-dessous).

Installation de base (une fois pour tout le projet, à la racine de `cleanGPT` ou `A supp`) :

```powershell
py -m pip install --upgrade pip
py -m pip install playwright
py -m playwright install chrome
```

Selon la configuration, `playwright install chrome` peut nécessiter un PowerShell lancé **en tant qu'administrateur**.

## Identifiants / logs de connexion ChatGPT

Les scripts peuvent, si tu le souhaites, s'appuyer sur un petit fichier texte local pour stocker les identifiants de ton compte (email + mot de passe), en suivant la convention de nommage du projet.

- À la **racine** du projet, copie `chatgpt_credentials.example.txt` vers :
  - `chatgpt_credentials.txt`
- Format attendu :

```txt
email=ton_email@example.com
password=ton_mot_de_passe
```

- Ce fichier est **ignoré par git** (voir `.gitignore`) : il ne sera pas versionné.
- Si le fichier n'existe pas ou est vide, les scripts continuent de fonctionner en mode "login manuel" dans le navigateur (aucun identifiant n'est lu).

## Utilisation type

Pour un script donné (ex: `delete_chats`) :

```powershell
cd delete_chats
py -m pip install -r requirements.txt
py .\main.py --dry-run
```

Pour **forcer la simulation** sans question : `py .\main.py --dry-run`.  
Pour **forcer les suppressions réelles** (dangereux) : `py .\main.py --live`.  
Sans flag, le script demande confirmation avant toute suppression.

Puis :

1. Une fenêtre de navigateur contrôlé s'ouvre.
2. Tu passes **Cloudflare** et te **connectes** à ChatGPT.
3. Tu ouvres la **sidebar Historique**.
4. Tu reviens au terminal et appuies sur **Entrée** quand le script le demande.

Les scripts partagent un profil Playwright persistant : dossier `chatgpt_profile` à la **racine** du dépôt (`GPT_cleaner/chatgpt_profile`).  
En cas de problème (navigateur qui refuse de se lancer), supprime ce dossier à la racine et relance.

## Publier sur GitHub

Initialise git **dans ce dossier** (`GPT_cleaner`), pas dans tout ton profil utilisateur :

```powershell
cd "C:\Users\Feliz\Desktop\GPT_cleaner"
git init
git add .
git status
git commit -m "Initial import cleanGPT"
```

Crée un dépôt vide sur ton compte GitHub, puis :

```powershell
git remote add origin https://github.com/fefelbrn/NOM_DU_REPO.git
git branch -M main
git push -u origin main
```

Vérifie avant le premier `push` que `git status` ne liste pas `chatgpt_credentials.txt` ni `chatgpt_profile/`.


