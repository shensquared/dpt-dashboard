#!/usr/bin/env python3
"""
Flashcard Manager - Manages SRS flashcards and syncs with Home Assistant

This script:
1. Loads the French flashcard deck
2. Gets the next due card
3. Updates Home Assistant input_text entities
4. Provides a simple HTTP server for review callbacks

Usage:
  python flashcard_manager.py          # Start server (runs continuously)
  python flashcard_manager.py --load   # Just load next card to HA
  python flashcard_manager.py --clear  # Clear flashcard display
"""

import argparse
import json
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from src.srs import load_deck, save_deck, get_next_card, review_card, get_deck_stats

# Home Assistant configuration (optional - only needed if syncing to HA)
HA_URL = os.getenv("HA_URL", "http://homeassistant.local:8123")
HA_TOKEN = os.getenv("HA_TOKEN")

# Server configuration
SERVER_PORT = 5050

# Current card state
current_card = None
french_deck = None


def ha_set_state(entity_id: str, state: str) -> bool:
    """Set an input_text entity state in Home Assistant"""
    url = f"{HA_URL}/api/states/{entity_id}"
    headers = {
        "Authorization": f"Bearer {HA_TOKEN}",
        "Content-Type": "application/json"
    }
    data = json.dumps({"state": state}).encode('utf-8')

    try:
        req = Request(url, data=data, headers=headers, method='POST')
        with urlopen(req, timeout=5) as response:
            return response.status == 200 or response.status == 201
    except URLError as e:
        print(f"Error setting {entity_id}: {e}")
        return False


def load_next_card_to_ha() -> bool:
    """Load the next due card and update Home Assistant"""
    global current_card, french_deck

    french_deck = load_deck("french")
    current_card = get_next_card(french_deck)
    stats = get_deck_stats(french_deck)

    if current_card:
        front = current_card.get("front", "")
        back = current_card.get("back", "")
        pronunciation = current_card.get("pronunciation", "")
        stats_text = f"Card {current_card.get('id', '?')} | {stats['due_today']} due | {stats['total_cards']} total"

        print(f"Loading card: {front} -> {back} [{pronunciation}]")

        success = all([
            ha_set_state("input_text.flashcard_french_front", front),
            ha_set_state("input_text.flashcard_french_back", back),
            ha_set_state("input_text.flashcard_pronunciation", pronunciation),
            ha_set_state("input_text.flashcard_stats", stats_text),
        ])

        if success:
            print(f"Card loaded to HA: {front}")
        return success
    else:
        print("No cards due!")
        clear_flashcard_display()
        return False


def clear_flashcard_display() -> bool:
    """Clear the flashcard display (return to normal mode)"""
    print("Clearing flashcard display")
    return all([
        ha_set_state("input_text.flashcard_french_front", ""),
        ha_set_state("input_text.flashcard_french_back", ""),
        ha_set_state("input_text.flashcard_pronunciation", ""),
        ha_set_state("input_text.flashcard_stats", ""),
    ])


def handle_review(rating: int) -> bool:
    """Handle a review rating and load the next card"""
    global current_card, french_deck

    if not current_card or not french_deck:
        print("No current card to review")
        return False

    card_id = current_card.get("id")
    rating_names = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}
    print(f"Reviewing card {card_id}: {rating_names.get(rating, rating)}")

    # Update the card with the review
    updated_card = review_card(french_deck, card_id, rating)

    if updated_card:
        # Save the deck
        save_deck(french_deck)
        print(f"Card {card_id} updated: interval={updated_card['interval']} days, ease={updated_card['ease']}")

        # Load the next card
        return load_next_card_to_ha()

    return False


class FlashcardHandler(BaseHTTPRequestHandler):
    """HTTP handler for flashcard review callbacks"""

    def do_POST(self):
        if self.path == "/review":
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')

            try:
                data = json.loads(body) if body else {}
                rating = int(data.get("rating", 3))

                if handle_review(rating):
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(b'{"status": "ok"}')
                else:
                    self.send_response(500)
                    self.end_headers()
            except Exception as e:
                print(f"Error handling review: {e}")
                self.send_response(400)
                self.end_headers()

        elif self.path == "/load":
            if load_next_card_to_ha():
                self.send_response(200)
                self.end_headers()
            else:
                self.send_response(500)
                self.end_headers()

        elif self.path == "/clear":
            if clear_flashcard_display():
                self.send_response(200)
                self.end_headers()
            else:
                self.send_response(500)
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path == "/status":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()

            stats = get_deck_stats(french_deck) if french_deck else {}
            response = {
                "current_card": current_card.get("front") if current_card else None,
                "stats": stats
            }
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        print(f"[HTTP] {args[0]}")


def run_server():
    """Run the flashcard manager HTTP server"""
    print(f"Starting Flashcard Manager on port {SERVER_PORT}")
    print(f"Home Assistant: {HA_URL}")

    # Load initial card
    load_next_card_to_ha()

    # Start server
    server = HTTPServer(('0.0.0.0', SERVER_PORT), FlashcardHandler)
    print(f"Server running at http://localhost:{SERVER_PORT}")
    print("Endpoints:")
    print("  POST /review  - Submit review (body: {\"rating\": 1-4})")
    print("  POST /load    - Load next card")
    print("  POST /clear   - Clear display")
    print("  GET  /status  - Get current status")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


def main():
    parser = argparse.ArgumentParser(description="Flashcard Manager for Home Assistant")
    parser.add_argument("--load", action="store_true", help="Load next card to HA and exit")
    parser.add_argument("--clear", action="store_true", help="Clear flashcard display and exit")
    parser.add_argument("--server", action="store_true", help="Run HTTP server (default)")
    args = parser.parse_args()

    if args.load:
        success = load_next_card_to_ha()
        sys.exit(0 if success else 1)
    elif args.clear:
        success = clear_flashcard_display()
        sys.exit(0 if success else 1)
    else:
        run_server()


if __name__ == "__main__":
    main()
