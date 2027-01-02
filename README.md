# Gestion d'inventaire du laboratoire

Petite application basique pour gérer l'inventaire d'un laboratoire.  
Elle utilise **Python** et **SQLite** (inclus avec Python, sans installation supplémentaire).

Deux modes d'utilisation sont possibles :

- **Application web (recommandée pour plusieurs personnes)** : un ordinateur lance l'application, les autres l'ouvrent depuis un navigateur (téléphone ou ordinateur).
- **Application en ligne de commande** : utilisation locale dans un terminal.

## Fichiers

- `app.py` — application web (recommandée pour un usage partagé)
- `main.py` — application en ligne de commande
- `database.py` — fonctions de base de données (création, ajout, recherche, modification, suppression)
- `inventory.db` — base de données SQLite (créée automatiquement au premier lancement)
- `serveur.log` — journal des requêtes et des erreurs de `app.py`
- `lancer_partage.ps1` — lance le serveur en arrière-plan puis le tunnel ngrok
- `arreter_serveur.ps1` — arrête le serveur et ngrok

## Prérequis

- Python 3.x

Aucune bibliothèque externe n'est nécessaire.

## Utilisation partagée (même réseau local, même base de données)

1. Placez ce dossier sur **un ordinateur** (l'hôte/serveur).
2. Sur cet ordinateur, ouvrez un terminal dans le dossier puis lancez :

   ```bash
   python app.py
   ```

3. L'application affichera deux adresses, par exemple :

   - `http://localhost:5000` (sur l'ordinateur hôte)
   - `http://192.168.1.25:5000` (pour les autres appareils sur le même réseau)

4. Sur les autres téléphones/ordinateurs connectés au **même Wi-Fi/réseau**, ouvrez l'adresse réseau dans un navigateur.

Toutes les personnes qui utilisent cette adresse voient et modifient la **même** base de données `inventory.db`.

### Remarques importantes

- L'ordinateur hôte doit rester allumé pendant l'utilisation.
- Tous les appareils doivent être sur le même réseau local.
- Le pare-feu Windows peut demander d'autoriser Python/l'accès réseau la première fois (à autoriser sur un réseau privé).
- SQLite convient bien à un petit usage d'équipe.

## Accès pour des personnes qui ne sont pas sur le même réseau

Par défaut, une adresse locale (`192.168.x.x`) ne fonctionne pas depuis l'extérieur du réseau.  
Pour donner accès à des personnes hors du réseau, utilisez un **tunnel ngrok** vers votre application.

### Installation / configuration de ngrok (à faire une seule fois)

`ngrok` est déjà installé sur cet ordinateur. Il reste à ajouter votre authtoken :

1. Créez un compte gratuit : https://dashboard.ngrok.com/signup
2. Copiez votre authtoken : https://dashboard.ngrok.com/get-started/your-authtoken
3. Dans un terminal, lancez :

   ```powershell
   ngrok config add-authtoken VOTRE_TOKEN
   ```

### Partage avec ngrok

Un script est fourni : `lancer_partage.ps1`.

1. Ouvrez PowerShell dans le dossier du projet
2. Lancez :

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\lancer_partage.ps1
   ```

3. Le script démarre l'application **en arrière-plan** (elle continue de tourner même si vous fermez la fenêtre) puis affiche un lien public du type `https://....ngrok-free.dev`
4. Partagez ce lien aux personnes hors du réseau (elles accèdent à la même base `inventory.db`)

Le script vous demandera un mot de passe (laisser vide pour aucun ; un mot de passe est recommandé sur Internet).  
Pour arrêter le serveur et ngrok :

```powershell
powershell -ExecutionPolicy Bypass -File .\arreter_serveur.ps1
```

En cas de problème, les erreurs et l'historique des requêtes sont écrits dans `serveur.log`.

### Option manuelle (ngrok)

1. Si le serveur local n'est pas déjà lancé :

   ```powershell
   $env:APP_PASSWORD="votre-mot-de-passe"
   python app.py
   ```

2. Dans un autre terminal :

   ```powershell
   ngrok http 127.0.0.1:5000
   ```

3. Partagez l'URL `https://....ngrok-free.dev` affichée par ngrok.

### Sécurité (important)

- Mettez un mot de passe (`APP_PASSWORD`) si l'application est accessible depuis Internet.
- Ne partagez le lien qu'aux personnes concernées.
- L'ordinateur hôte doit rester allumé (l'app + le tunnel doivent tourner).
- Le lien ngrok gratuit change à chaque lancement.
- Cette solution est pratique pour un petit usage. Pour un accès permanent, il vaut mieux héberger l'app sur un serveur ou utiliser un plan ngrok avec domaine fixe.

## Utilisation locale en ligne de commande

```bash
python main.py
```

## Fonctionnalités

- Ajouter un objet
- Voir tous les objets
- Rechercher un objet (nom, catégorie, salle, statut ou problème)
- Modifier un objet
- Emprunter un objet (reste dans la liste, marqué comme emprunté, avec la salle d'utilisation)
- Rendre un objet (redevient disponible)
- Voir les objets empruntés et la salle où ils se trouvent
- Signaler du matériel cassé (l'objet reste dans la liste, marqué comme cassé, avec un détail optionnel)
- Marquer un objet comme réparé (redevient disponible)
- Voir les objets cassés
- Supprimer un objet
- (La version CLI permet aussi de modifier uniquement la quantité)

## Données enregistrées pour chaque objet

- Nom
- Catégorie (ex. Produits chimiques, Verrerie)
- Quantité
- Unité (ex. mL, g, pièces)
- Salle de stockage / emplacement (ex. Salle B204)
- Statut (`Disponible`, `Emprunté` ou `Cassé`)
- Salle d'emprunt (si emprunté)
- Détail du problème (si cassé)
- Notes
- Date/heure de dernière mise à jour

## Notes

- La base de données est stockée dans `inventory.db`, dans le même dossier que l'application.
- Les objets empruntés restent dans la liste : ils sont simplement marqués comme **Emprunté** avec la salle où ils se trouvent.
- Les objets cassés restent aussi dans la liste : ils sont marqués comme **Cassé** avec un détail du problème (optionnel).
- Les bases `inventory.db` existantes sont mises à jour automatiquement (ajout des nouvelles colonnes) au lancement.
- Pour réinitialiser l'inventaire, arrêtez l'application puis supprimez le fichier `inventory.db` (cela supprime toutes les données).
