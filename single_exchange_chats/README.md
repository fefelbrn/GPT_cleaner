# cleanGPT – single_exchange_chats

Script qui liste les conversations ChatGPT avec **un seul prompt utilisateur et une seule réponse**.

## Installation

Dans ce dossier :

```powershell
py -m pip install -r requirements.txt
py -m playwright install chrome
```

## Utilisation

```powershell
py .\main.py
```

Comportement :

1. Ouvre un navigateur contrôlé (Chrome/Edge).
2. Tu passes Cloudflare et te connectes à ChatGPT.
3. Quand la **sidebar Historique** est visible, tu appuies sur **Entrée**.
4. Le script scrolle tout l'historique.
5. Pour chaque conversation :
   - Ouvre le chat.
   - Compte les messages utilisateur (`data-message-author='user'`) et assistant (`data-message-author='assistant'`).
   - Si exactement 1 user + 1 assistant :
     - Récupère le **titre**.
     - Essaie d'extraire une **date** (best effort, si l'UI l'affiche).
     - Affiche les **100 premiers caractères du prompt** (pour contexte).

En sortie, tu obtiens la liste :

- Nom
- Date (si trouvée)
- Début du prompt utilisateur

> Remarque : c'est une heuristique basée sur la structure DOM actuelle de ChatGPT. Si l'UI change, il faudra peut-être ajuster les sélecteurs.

