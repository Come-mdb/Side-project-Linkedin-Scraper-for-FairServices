# 📡 CessionRadar — Setup Guide (100% Gratuit)

## Stack utilisé (tout gratuit)
| Outil | Rôle | Coût |
|---|---|---|
| **GitHub Actions** | Lancer le script chaque jour à 08h | Gratuit |
| **Playwright** | Scraper LinkedIn (navigateur headless) | Gratuit |
| **Groq API** | IA pour scorer les posts (Llama 3) | Gratuit |
| **Google Sheets** | Base de données des leads | Gratuit |
| **GitHub Pages** | Dashboard en ligne | Gratuit |

---

## ÉTAPE 1 — Créer le repo GitHub

1. Va sur **github.com** → New repository
2. Nom : `cession-radar` · Visibilité : **Public** (requis pour GitHub Pages gratuit)
3. Clone le repo et copie tous ces fichiers dedans

---

## ÉTAPE 2 — Compte Groq (IA gratuite)

1. Va sur **console.groq.com** → Sign up (gratuit)
2. API Keys → Create API Key
3. Copie la clé (ex: `gsk_abc123...`)

> Groq donne accès **gratuit** à Llama 3 8B — largement suffisant pour scorer des posts.

---

## ÉTAPE 3 — Google Sheets + Service Account

### 3a. Créer le Google Sheet
1. Ouvre **sheets.google.com** → Nouveau classique
2. Renomme l'onglet : **leads**
3. Copie l'ID dans l'URL : `docs.google.com/spreadsheets/d/**TON_ID**/edit`

### 3b. Créer un Service Account Google
1. Va sur **console.cloud.google.com**
2. Crée un projet (ou utilise un existant)
3. APIs & Services → Enable APIs → active **Google Sheets API**
4. Credentials → Create Credentials → **Service Account**
5. Nom : `cession-radar-bot` → Create
6. Dans le service account → Keys → Add Key → JSON → télécharge le fichier
7. **Ouvre le fichier JSON** et copie tout son contenu

### 3c. Partager le Sheet avec le bot
1. Dans ton Google Sheet → Partager
2. Colle l'email du service account (ex: `cession-radar-bot@ton-projet.iam.gserviceaccount.com`)
3. Accès : **Éditeur**

---

## ÉTAPE 4 — GitHub Secrets

Dans ton repo GitHub → Settings → Secrets and variables → Actions → New repository secret :

| Nom du secret | Valeur |
|---|---|
| `LINKEDIN_EMAIL` | ton email LinkedIn |
| `LINKEDIN_PASSWORD` | ton mot de passe LinkedIn |
| `GROQ_API_KEY` | ta clé Groq (gsk_...) |
| `GOOGLE_CREDS_JSON` | tout le contenu du fichier JSON téléchargé à l'étape 3b |
| `SHEET_ID` | l'ID de ton Google Sheet |

---

## ÉTAPE 5 — Activer GitHub Pages

1. Repo → Settings → Pages
2. Source : **Deploy from a branch**
3. Branch : **main** · Folder : **/docs**
4. Save

Ton dashboard sera live sur : `https://TON_PSEUDO.github.io/cession-radar`

---

## ÉTAPE 6 — Premier test manuel

1. Dans ton repo → Actions → "CessionRadar — Scan Quotidien LinkedIn"
2. Run workflow → Run workflow
3. Regarde les logs en direct
4. Vérifie ton Google Sheet : les leads doivent apparaître
5. Recharge ton dashboard GitHub Pages

---

## ⚠️ Notes importantes

- **LinkedIn peut bloquer** les connexions automatiques. Solution : utilise un compte LinkedIn dédié (crée-en un nouveau).
- Si LinkedIn demande une vérification par email lors du premier run, connecte-toi manuellement une première fois depuis la même IP (ta machine locale d'abord).
- Le script attend des **délais aléatoires** entre les actions pour imiter un humain.
- **Limite Groq gratuite** : ~14 400 requêtes/jour · Le script fait ~50-100 requêtes/jour max, donc aucun problème.

---

## Flux quotidien automatique

```
08h00 UTC  →  GitHub Actions démarre
08h02      →  Connexion LinkedIn (Playwright headless)  
08h05      →  Scan de 10 mots-clés × 15 posts = ~150 posts analysés
08h15      →  Groq IA score chaque post (score 0-100)
08h18      →  Leads score ≥ 65 sauvegardés dans Google Sheets
08h20      →  Export JSON vers docs/leads.json
08h21      →  Git commit + push → GitHub Pages se met à jour
```
