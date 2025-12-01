import requests
import json
import time
from config import VINTED_SEARCH_URL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, SCAN_INTERVAL_SECONDS

# Speichert die IDs der bereits gesehenen Artikel, damit sie nicht doppelt gesendet werden
seen_item_ids = set()

def send_telegram_message(message):
    """Sendet eine Nachricht über die Telegram Bot API."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'Markdown',
        'disable_web_page_preview': False
    }
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
    except Exception as e:
        # Im Free Tier von PythonAnywhere kann dies manchmal fehlschlagen,
        # daher ist eine Fehlermeldung hier wichtig.
        print(f"Fehler beim Senden der Telegram-Nachricht: {e}")

def fetch_vinted_items():
    """Holt die Artikel von der Vinted-API."""
    try:
        # Wir verwenden die Such-URL und formatieren sie leicht um, um die API abzufragen.
        # Wichtig: Dies ist eine Vereinfachung und funktioniert möglicherweise nicht ewig,
        # da Vinted die API ständig ändert.
        api_url = VINTED_SEARCH_URL.replace("/items?", "/api/v2/catalog/items?")
        headers = {
            'User-Agent': 'Vinted-Bot/1.0 (PythonAnywhere)',
            'Accept': 'application/json',
        }

        # Die Timeout-Einstellung verhindert, dass der Bot hängen bleibt
        response = requests.get(api_url, headers=headers, timeout=15)
        response.raise_for_status()

        data = response.json()
        return data.get('items', [])

    except requests.exceptions.RequestException as e:
        print(f"Fehler beim Abrufen der Vinted-Daten: {e}")
        return []
    except json.JSONDecodeError:
        print("Fehler beim Dekodieren der JSON-Antwort.")
        return []

def monitor():
    """Der Haupt-Monitoring-Loop."""
    print("Vinted Monitor gestartet...")
    
    # Initialer Durchlauf, um alle aktuellen Artikel zu sehen, aber keine Benachrichtigung zu senden
    initial_items = fetch_vinted_items()
    for item in initial_items:
        seen_item_ids.add(item.get('id'))
    print(f"Initial {len(seen_item_ids)} Artikel geladen. Starte Überwachung...")

    # Im PythonAnywhere Task läuft dieser Loop nur einmal durch,
    # da der Task nach der Ausführung beendet wird (siehe Schritt 7).
    new_items = fetch_vinted_items()
    
    newly_found = []
    
    for item in new_items:
        item_id = item.get('id')
        # Prüfen, ob der Artikel neu ist
        if item_id and item_id not in seen_item_ids:
            
            # Neuer Artikel gefunden!
            price = item.get('price', 'N/A')
            title = item.get('title', 'Unbekannter Titel')
            url = item.get('url', 'Keine URL verfügbar')
            
            message = (
                f"🚨 **SUPERANGEBOT GEFUNDEN!** 🚨\n"
                f"**Titel:** {title}\n"
                f"**Preis:** {price} €\n"
                f"**Größe:** {item.get('size_title', 'Unbekannt')}\n"
                f"**Link:** [Hier direkt zuschlagen!]({url})\n"
            )
            
            send_telegram_message(message)
            seen_item_ids.add(item_id)
            newly_found.append(item)

    if newly_found:
        print(f"[{time.strftime('%H:%M:%S')}] {len(newly_found)} neue(s) Angebot(e) gefunden und gesendet.")
    else:
        print(f"[{time.strftime('%H:%M:%S')}] Keine neuen Angebote.")
        
    # In einem echten 24/7-Bot wäre hier 'time.sleep(SCAN_INTERVAL_SECONDS)', 
    # aber das ist für PythonAnywhere Tasks nicht notwendig, da der Task endet.


if __name__ == '__main__':
    monitor()

