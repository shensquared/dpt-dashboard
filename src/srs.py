"""Spaced Repetition System (SRS) for flashcards - SM-2 algorithm simplified"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

FLASHCARDS_DIR = Path(__file__).parent.parent / "flashcards"


def load_deck(language: str) -> dict:
    """Load a flashcard deck from JSON"""
    path = FLASHCARDS_DIR / f"{language}.json"
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"language": language, "cards": []}


def save_deck(deck: dict) -> None:
    """Save a flashcard deck to JSON"""
    language = deck.get("language", "unknown")
    path = FLASHCARDS_DIR / f"{language}.json"
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(deck, f, ensure_ascii=False, indent=2)


def get_due_cards(deck: dict) -> list[dict]:
    """Get all cards that are due for review today or earlier"""
    today = datetime.now().strftime("%Y-%m-%d")
    return [card for card in deck.get("cards", []) if card.get("due", "2000-01-01") <= today]


def get_next_card(deck: dict) -> Optional[dict]:
    """Get the next card to review (due cards first, then random)"""
    due_cards = get_due_cards(deck)
    if due_cards:
        # Sort by due date (oldest first) then by reviews (least reviewed first)
        due_cards.sort(key=lambda c: (c.get("due", ""), c.get("reviews", 0)))
        return due_cards[0]
    # No due cards, return random card for practice
    cards = deck.get("cards", [])
    return random.choice(cards) if cards else None


def get_word_of_the_day(deck: dict) -> Optional[dict]:
    """Get a card for word of the day display (deterministic based on date)"""
    cards = deck.get("cards", [])
    if not cards:
        return None

    # Use date as seed for reproducible daily selection
    today = datetime.now().strftime("%Y%m%d")
    seed = int(today) % len(cards)

    # Prefer due cards if any
    due_cards = get_due_cards(deck)
    if due_cards:
        return due_cards[seed % len(due_cards)]

    return cards[seed]


def review_card(deck: dict, card_id: int, rating: int) -> dict:
    """
    Review a card and update its SRS data.

    Rating scale:
        1 = Again (forgot completely)
        2 = Hard (struggled but got it)
        3 = Good (correct with effort)
        4 = Easy (correct immediately)

    Returns the updated card.
    """
    card = None
    for c in deck.get("cards", []):
        if c.get("id") == card_id:
            card = c
            break

    if not card:
        return None

    interval = card.get("interval", 1)
    ease = card.get("ease", 2.5)
    reviews = card.get("reviews", 0)

    if rating == 1:  # Again
        interval = 1
        ease = max(1.3, ease - 0.2)
    elif rating == 2:  # Hard
        interval = max(1, int(interval * 1.2))
        ease = max(1.3, ease - 0.15)
    elif rating == 3:  # Good
        interval = max(1, int(interval * ease))
        ease = ease + 0.1
    elif rating == 4:  # Easy
        interval = max(1, int(interval * ease * 1.3))
        ease = ease + 0.15

    # Cap ease factor
    ease = min(3.0, ease)

    # Calculate next due date
    next_due = datetime.now() + timedelta(days=interval)

    card["interval"] = interval
    card["ease"] = round(ease, 2)
    card["due"] = next_due.strftime("%Y-%m-%d")
    card["reviews"] = reviews + 1

    return card


def get_deck_stats(deck: dict) -> dict:
    """Get statistics about a deck"""
    cards = deck.get("cards", [])
    due_cards = get_due_cards(deck)

    total_reviews = sum(c.get("reviews", 0) for c in cards)
    avg_ease = sum(c.get("ease", 2.5) for c in cards) / len(cards) if cards else 2.5

    return {
        "total_cards": len(cards),
        "due_today": len(due_cards),
        "total_reviews": total_reviews,
        "average_ease": round(avg_ease, 2)
    }
