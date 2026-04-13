# cleanGPT – oldest_chat_info

Script qui remonte le **chat le plus ancien** de ton historique ChatGPT.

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
2. Te laisse passer Cloudflare et te connecter à ChatGPT.
3. Quand la **sidebar Historique** est visible, tu appuies sur **Entrée** dans le terminal.
4. Le script scrolle tout en bas de l'historique.
5. Ouvre la conversation la plus ancienne trouvée.
6. Affiche :
   - **Nom** de la conversation
   - **Date estimée** (si une date est repérable dans l'UI)

> Limite : ChatGPT n'affiche pas toujours clairement la date de création d'un chat. La date affichée est donc un **best effort** basé sur le texte visible (dates, mois/années, etc.).

