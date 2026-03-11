"""
CessionRadar — Scraper LinkedIn 100% gratuit
Stack: Playwright + Groq (gratuit) + Google Sheets
"""

import os
import json
import time
import re
import random
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import gspread
from google.oauth2.service_account import Credentials
from groq import Groq

# ──────────────────────────────────────────
#  CONFIG — à remplir via GitHub Secrets
# ──────────────────────────────────────────
LINKEDIN_EMAIL    = os.environ["LINKEDIN_EMAIL"]
LINKEDIN_PASSWORD = os.environ["LINKEDIN_PASSWORD"]
GROQ_API_KEY      = os.environ["GROQ_API_KEY"]
GOOGLE_CREDS_JSON = os.environ["GOOGLE_CREDS_JSON"]   # JSON stringifié
SHEET_ID          = os.environ["SHEET_ID"]

# Mots-clés de recherche
KEYWORDS = [
    "cession entreprise",
    "cherche repreneur",
    "vendre mon entreprise",
    "transmission PME",
    "à céder",
    "départ retraite cession",
    "rachat entreprise",
    "prise de participation",
    "je cède mon",
    "entreprise à vendre",
]

# ──────────────────────────────────────────
#  SCORER IA (Groq — 100% gratuit)
# ──────────────────────────────────────────
def score_post_with_ai(post_text: str, author_name: str) -> dict:
    """Utilise Groq (Llama gratuit) pour scorer le lead."""
    client = Groq(api_key=GROQ_API_KEY)
    
    prompt = f"""Tu es un expert en fusions-acquisitions. Analyse ce post LinkedIn.
    
Auteur: {author_name}
Post: {post_text[:800]}

Réponds UNIQUEMENT en JSON valide, sans markdown, sans explication :
{{
  "score": <0-100, probabilité que ce soit une vraie opportunité de cession>,
  "est_cession": <true/false>,
  "type": <"cession_totale"|"repreneur"|"participation"|"retraite"|"autre">,
  "secteur": <secteur d'activité estimé>,
  "pays": <pays estimé depuis le profil ou le texte>,
  "resume": <1 phrase résumant l'opportunité>,
  "urgence": <"haute"|"moyenne"|"faible">
}}"""

    try:
        response = client.chat.completions.create(
            model="llama3-8b-8192",  # Gratuit sur Groq
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.1,
        )
        raw = response.choices[0].message.content.strip()
        # Nettoyer si entouré de ```json
        raw = re.sub(r"```json|```", "", raw).strip()
        return json.loads(raw)
    except Exception as e:
        print(f"  ⚠ Groq error: {e}")
        return {"score": 0, "est_cession": False, "type": "autre", "secteur": "?", "pays": "?", "resume": "", "urgence": "faible"}


# ──────────────────────────────────────────
#  GOOGLE SHEETS
# ──────────────────────────────────────────
def get_sheet():
    creds_dict = json.loads(GOOGLE_CREDS_JSON)
    creds = Credentials.from_service_account_info(
        creds_dict,
        scopes=["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    )
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)
    
    # Crée l'onglet si besoin
    try:
        ws = sh.worksheet("leads")
    except:
        ws = sh.add_worksheet(title="leads", rows=1000, cols=12)
        ws.append_row(["nom", "titre", "entreprise", "pays", "secteur", "score",
                        "type", "urgence", "resume", "post", "url_profil", "date_detect"])
    return ws

def already_exists(ws, profile_url: str) -> bool:
    """Évite les doublons."""
    try:
        col = ws.col_values(11)  # colonne url_profil
        return profile_url in col
    except:
        return False

def save_lead(ws, lead: dict):
    ws.append_row([
        lead["nom"],
        lead["titre"],
        lead.get("entreprise", ""),
        lead["pays"],
        lead["secteur"],
        lead["score"],
        lead["type"],
        lead["urgence"],
        lead["resume"],
        lead["post"][:500],
        lead["url_profil"],
        datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
    ])


# ──────────────────────────────────────────
#  SCRAPER LINKEDIN
# ──────────────────────────────────────────
def scrape_linkedin(keyword: str, page) -> list:
    """Scrape les posts LinkedIn pour un mot-clé donné."""
    leads = []
    
    # Encode l'URL de recherche LinkedIn
    encoded = keyword.replace(" ", "%20")
    url = f"https://www.linkedin.com/search/results/content/?keywords={encoded}&datePosted=past-24h&sortBy=date"
    
    print(f"\n🔍 Recherche : '{keyword}'")
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    time.sleep(random.uniform(3, 5))  # Délai humain
    
    # Scroll pour charger plus de posts
    for _ in range(3):
        page.keyboard.press("End")
        time.sleep(random.uniform(1.5, 2.5))
    
    # Extraire les posts
    posts = page.query_selector_all(".search-results__list > li, .entity-result, [data-urn]")
    
    # Fallback : chercher les conteneurs de posts
    if not posts:
        posts = page.query_selector_all("div.feed-shared-update-v2, li.reusable-search__result-container")
    
    print(f"  → {len(posts)} éléments trouvés")
    
    for post_el in posts[:15]:  # Max 15 par keyword
        try:
            # Texte du post
            text_el = post_el.query_selector(".feed-shared-update-v2__description, .search-results__result-item, span.break-words")
            if not text_el:
                continue
            post_text = text_el.inner_text().strip()
            if len(post_text) < 50:
                continue
            
            # Nom de l'auteur
            name_el = post_el.query_selector(".app-aware-link span[aria-hidden='true'], .entity-result__title-text a")
            author_name = name_el.inner_text().strip() if name_el else "Inconnu"
            
            # Titre
            title_el = post_el.query_selector(".entity-result__primary-subtitle, .update-components-actor__description")
            author_title = title_el.inner_text().strip() if title_el else ""
            
            # URL profil
            link_el = post_el.query_selector("a.app-aware-link[href*='/in/'], a[href*='linkedin.com/in/']")
            profile_url = link_el.get_attribute("href").split("?")[0] if link_el else ""
            
            leads.append({
                "nom": author_name,
                "titre": author_title,
                "entreprise": "",
                "post": post_text,
                "url_profil": profile_url,
            })
        except Exception as e:
            continue
    
    return leads


def login_linkedin(page):
    """Se connecte à LinkedIn."""
    print("🔐 Connexion à LinkedIn...")
    page.goto("https://www.linkedin.com/login", wait_until="networkidle")
    time.sleep(2)
    
    page.fill("#username", LINKEDIN_EMAIL)
    time.sleep(random.uniform(0.5, 1.2))
    page.fill("#password", LINKEDIN_PASSWORD)
    time.sleep(random.uniform(0.5, 1.0))
    page.click("[type='submit']")
    
    page.wait_for_url("**/feed/**", timeout=15000)
    print("✅ Connecté !")
    time.sleep(random.uniform(2, 4))


# ──────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────
def main():
    print("=" * 50)
    print("🚀 CessionRadar — Démarrage du scan quotidien")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 50)
    
    ws = get_sheet()
    total_saved = 0
    seen_urls = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="fr-FR",
        )
        page = context.new_page()
        
        login_linkedin(page)
        
        for keyword in KEYWORDS:
            raw_leads = scrape_linkedin(keyword, page)
            
            for lead in raw_leads:
                url = lead["url_profil"]
                
                # Éviter les doublons
                if url in seen_urls or (url and already_exists(ws, url)):
                    continue
                if url:
                    seen_urls.add(url)
                
                # Score IA
                print(f"  🤖 Scoring: {lead['nom'][:30]}...")
                analysis = score_post_with_ai(lead["post"], lead["nom"])
                
                # Filtre : score > 65 et est_cession = true
                if analysis["score"] >= 65 and analysis["est_cession"]:
                    lead.update(analysis)
                    save_lead(ws, lead)
                    total_saved += 1
                    print(f"  ✅ Lead sauvegardé ! Score: {analysis['score']} | {lead['nom']}")
                else:
                    print(f"  ✗ Ignoré (score: {analysis['score']})")
                
                time.sleep(random.uniform(1, 2))  # Respecter les limites Groq
            
            time.sleep(random.uniform(4, 8))  # Pause entre les recherches
        
        browser.close()
    
    print(f"\n✅ Scan terminé — {total_saved} nouveaux leads sauvegardés")
    return total_saved


if __name__ == "__main__":
    main()
