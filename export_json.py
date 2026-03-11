"""
Exporte les leads depuis Google Sheets → docs/leads.json
Ce fichier est lu par le dashboard GitHub Pages.
"""

import os
import json
from datetime import datetime, timezone
import gspread
from google.oauth2.service_account import Credentials

GOOGLE_CREDS_JSON = os.environ["GOOGLE_CREDS_JSON"]
SHEET_ID          = os.environ["SHEET_ID"]

def main():
    creds_dict = json.loads(GOOGLE_CREDS_JSON)
    creds = Credentials.from_service_account_info(
        creds_dict,
        scopes=["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    )
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(SHEET_ID)
    ws = sh.worksheet("leads")
    
    rows = ws.get_all_records()
    
    # Trier par score décroissant
    rows.sort(key=lambda r: int(r.get("score", 0)), reverse=True)
    
    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(rows),
        "leads": rows[:100],  # Max 100 leads affichés
    }
    
    os.makedirs("docs", exist_ok=True)
    with open("docs/leads.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"✅ {len(rows)} leads exportés → docs/leads.json")

if __name__ == "__main__":
    main()
