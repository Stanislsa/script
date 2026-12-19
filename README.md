# Advent Calendar Daily Message Automation

Application Python complète qui génère un message quotidien personnalisé via l'API Google Gemini et l'envoie automatiquement dans une case libre du calendrier de l'Avent en ligne Advent with Friends.

## 🎯 Fonctionnalités

- Génération automatique de messages personnalisés avec Google Gemini
- Navigation automatisée avec Playwright (Chromium)
- Historique des messages pour éviter les répétitions
- Message du matin quotidien à 07 h 00 (heure de Madagascar) et message de motivation à 18 h 00 du 1er au 25 décembre
- Le message du matin annonce l'heure exacte du message du soir
- Mode dry-run pour tester sans envoyer de messages

## 📋 Prérequis

- Python 3.11+
- Une clé API Google Gemini
- Un compte GitHub

## 🚀 Installation locale

1. **Cloner le dépôt**
   ```bash
   git clone <votre-repo-url>
   cd automation
   ```

2. **Installer les dépendances**
   ```bash
   pip install -r requirements.txt
   ```

3. **Installer Playwright Chromium**
   ```bash
   python -m playwright install --with-deps chromium
   ```

4. **Configurer les variables d'environnement**
   
   **Option 1 : Fichier .env (recommandé)**
   
   Copiez le fichier d'exemple et remplissez les valeurs :
   ```bash
   cp .env.example .env
   # Éditez .env avec votre clé API et vos préférences
   ```
   
   **Option 2 : Variables d'environnement système**
   
   ```bash
   export GEMINI_API_KEY="votre_clé_api_gemini"
   export SENDER_NAME="Votre Prénom"
   export CALENDAR_URL="https://adventwithfriends.cool/c/68sbacek"
   export DRY_RUN="true"  # Mettre à "false" pour envoyer réellement
   export HEADLESS="true"  # Mettre à "false" pour voir le navigateur
   ```
   
   **Obtenir votre clé API Google Gemini :**
   - Allez sur https://aistudio.google.com/app/apikey
   - Créez une nouvelle clé API
   - Copiez-la dans le fichier `.env` ou la variable d'environnement

5. **Exécuter le script**
   ```bash
   python main.py
   ```

## 🔧 Configuration GitHub Actions

### Programmation des messages

GitHub Actions demande l'envoi du message du matin à 07 h 00 et du message de motivation à 18 h 00, heure de Madagascar (UTC+3). Le second envoi est programmé du 1er au 25 décembre inclus. GitHub peut toutefois retarder le démarrage d'un workflow en période de forte charge ; dans ce cas, l'envoi est tout de même effectué une fois pour le créneau du matin ou du soir, tandis que l'historique bloque les doublons.

Le workflow active l'ajout de plusieurs messages à une case déjà remplie afin que les deux envois quotidiens restent possibles lorsque les cases libres sont épuisées. Un lancement manuel permet de choisir `morning` ou `evening`.

### Ajouter les secrets sur GitHub

1. Allez dans votre dépôt GitHub.
2. Cliquez sur **Settings** > **Secrets and variables** > **Actions**.
3. Cliquez sur **New repository secret** et ajoutez les secrets suivants :

   | Secret | Description | Exemple |
   |--------|-------------|---------|
   | `GEMINI_API_KEY` | Clé API Google Gemini | `AIza...` |
   | `SENDER_NAME` | Prénom de l'expéditeur | `Marie` |
   | `CALENDAR_URL` | URL du calendrier (optionnel) | `https://adventwithfriends.cool/c/68sbacek` |
   | `DRY_RUN` | Mode test (`true` ou `false`) | `true` |

### Activer DRY_RUN pour les tests

Par défaut, configurez `DRY_RUN` à `true` pour tester sans envoyer de messages réels :

1. Ajoutez le secret `DRY_RUN` avec la valeur `true`
2. Lancez manuellement le workflow depuis l'onglet **Actions**
3. Vérifiez les logs et la capture d'écran `debug_preview.png` dans les artifacts

### Passer en mode production

Une fois les tests réussis :

1. Modifiez le secret `DRY_RUN` et passez-le à `false`
2. Le message du matin sera programmé à 07 h 00 chaque jour ; le message du soir à 18 h 00 du 1er au 25 décembre
3. Vous pouvez aussi le déclencher manuellement via **workflow_dispatch**

## 📁 Structure du projet

```
automation/
├── main.py                      # Script principal
├── requirements.txt             # Dépendances Python
├── messages_history.json        # Historique des messages (auto-généré)
├── .github/
│   └── workflows/
│       └── daily_advent.yml     # Workflow GitHub Actions
├── tests/
│   └── test_messages.py         # Tests du format et du calendrier des messages
└── README.md                    # Ce fichier
```

## 🔍 Sélecteurs DOM identifiés

L'inspection de la page a révélé les sélecteurs suivants :

- **Cases vides** : `.door.empty`
- **Zone de message** : `#f-text` (textarea)
- **Nom de l'expéditeur** : `#f-from` (input text)
- **Case anonyme** : `#f-anon` (checkbox)
- **Bouton d'envoi** : `.btn.big`

## ⚙️ Variables d'environnement

| Variable | Requis | Défaut | Description |
|----------|--------|--------|-------------|
| `GEMINI_API_KEY` | Oui | - | Clé API Google Gemini |
| `SENDER_NAME` | Non | `Ami secret` | Nom de l'expéditeur |
| `CALENDAR_URL` | Non | URL Khezia | URL du calendrier |
| `DRY_RUN` | Non | `true` | Mode test sans envoi |
| `HEADLESS` | Non | `true` | Navigateur sans affichage |
| `ALLOW_MULTI_MESSAGE` | Non | `false` | Permettre d'ajouter un message sur une case déjà remplie |
| `MESSAGE_SLOT` | Non | `morning` | Type de message à générer : `morning` ou `evening` |

## 📝 Notes importantes

- Les messages sont limités à 250 caractères (site limite à 280)
- L'historique des messages est sauvegardé dans `messages_history.json`
- Le workflow GitHub Actions commit automatiquement l'historique mis à jour
- En cas d'erreur, une capture d'écran `error_screenshot.png` est générée

## 🛠️ Dépannage

### Erreur "No module named playwright"
```bash
pip install playwright
python -m playwright install --with-deps chromium
```

### Erreur "GEMINI_API_KEY not set"
Vérifiez que le secret GitHub est correctement configuré.

### Aucune case disponible
Le calendrier peut être complet ou la limite de 3 participations atteinte. Le script se terminera proprement sans erreur.

## 📄 Licence

Ce projet est fourni tel quel pour un usage personnel.
