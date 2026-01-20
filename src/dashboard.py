"""Dashboard generation for DPT with graphical elements"""

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, MARGIN,
    HA_URL, HA_TOKEN, DASHBOARD_SECTIONS
)

# Card styling
CARD_PADDING = 25
CARD_RADIUS = 20
CARD_BORDER = 3
ICON_SIZE = 36


def draw_rounded_rect(draw, xy, radius, fill=None, outline=None, width=1):
    """Draw a rounded rectangle"""
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_icon_calendar(draw, x, y, size=ICON_SIZE):
    """Draw a calendar icon"""
    # Outer rectangle
    draw.rectangle([x, y + 4, x + size, y + size], outline=0, width=2)
    # Top bar
    draw.rectangle([x, y + 4, x + size, y + 10], fill=0)
    # Hooks
    draw.line([x + 6, y, x + 6, y + 6], fill=0, width=2)
    draw.line([x + size - 6, y, x + size - 6, y + 6], fill=0, width=2)
    # Grid dots
    for row in range(2):
        for col in range(3):
            dx = x + 6 + col * 7
            dy = y + 14 + row * 6
            draw.rectangle([dx, dy, dx + 3, dy + 3], fill=0)


def draw_icon_reminder(draw, x, y, size=ICON_SIZE):
    """Draw a checkbox/reminder icon"""
    draw.rounded_rectangle([x, y, x + size, y + size], radius=4, outline=0, width=2)
    # Checkmark
    draw.line([x + 6, y + size//2, x + size//3, y + size - 8], fill=0, width=2)
    draw.line([x + size//3, y + size - 8, x + size - 6, y + 8], fill=0, width=2)


def get_weather_icon_char(condition: str) -> str:
    """Map weather condition to Weather Icons font character"""
    condition = condition.lower() if condition else "cloudy"

    # Weather Icons Unicode mappings
    icons = {
        # Clear/Sunny
        "clear": "\uf00d",  # wi-day-sunny
        "sunny": "\uf00d",
        "clear-night": "\uf02e",  # wi-night-clear

        # Cloudy
        "cloudy": "\uf013",  # wi-cloudy
        "partlycloudy": "\uf002",  # wi-day-cloudy
        "partly": "\uf002",
        "overcast": "\uf013",

        # Rain
        "rain": "\uf019",  # wi-rain
        "rainy": "\uf019",
        "showers": "\uf01a",  # wi-showers
        "pouring": "\uf01a",
        "drizzle": "\uf01a",

        # Snow
        "snow": "\uf01b",  # wi-snow
        "snowy": "\uf01b",
        "snowy-rainy": "\uf017",  # wi-rain-mix
        "sleet": "\uf017",

        # Storm
        "lightning": "\uf016",  # wi-thunderstorm
        "lightning-rainy": "\uf016",
        "thunderstorm": "\uf016",
        "storm": "\uf016",

        # Other
        "fog": "\uf014",  # wi-fog
        "hail": "\uf015",  # wi-hail
        "windy": "\uf021",  # wi-windy
        "wind": "\uf021",
        "exceptional": "\uf075",  # wi-na
    }

    # Check for partial matches
    for key, icon in icons.items():
        if key in condition:
            return icon

    return "\uf013"  # Default to cloudy


# Global weather font (loaded once)
_weather_font = None
_weather_font_path = Path(__file__).parent.parent / "weathericons-regular-webfont.ttf"


def get_weather_font(size: int):
    """Load weather icons font"""
    global _weather_font
    try:
        return ImageFont.truetype(str(_weather_font_path), size)
    except:
        return None


def draw_icon_weather(draw, x, y, condition="cloudy", size=ICON_SIZE):
    """Draw weather icon using Weather Icons font"""
    weather_font = get_weather_font(size)

    if weather_font:
        icon_char = get_weather_icon_char(condition)
        draw.text((x, y), icon_char, font=weather_font, fill=0)
    else:
        # Fallback to simple drawn icon
        condition = condition.lower() if condition else "cloudy"
        if "sun" in condition or "clear" in condition:
            cx, cy = x + size//2, y + size//2
            r = size//3
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)
        elif "rain" in condition:
            draw.ellipse([x + 4, y + 4, x + 18, y + 16], fill=0)
            draw.ellipse([x + 10, y + 2, x + size - 2, y + 14], fill=0)
            for i in range(3):
                dx = x + 6 + i * 8
                draw.line([dx, y + 18, dx - 2, y + size], fill=0, width=2)
        else:
            draw.ellipse([x + 2, y + 8, x + 16, y + size - 2], fill=0)
            draw.ellipse([x + 8, y + 4, x + size - 2, y + size - 6], fill=0)


def draw_icon_thermometer(draw, x, y, size=ICON_SIZE):
    """Draw a thermometer icon"""
    # Bulb at bottom
    cx = x + size//2
    draw.ellipse([cx - 6, y + size - 12, cx + 6, y + size], fill=0)
    # Stem
    draw.rounded_rectangle([cx - 3, y, cx + 3, y + size - 8], radius=3, fill=0)
    # Inner white
    draw.rounded_rectangle([cx - 1, y + 4, cx + 1, y + size - 12], radius=1, fill=255)


def draw_icon_humidity(draw, x, y, size=ICON_SIZE):
    """Draw a water drop icon"""
    cx = x + size//2
    # Draw drop shape using polygon
    points = [
        (cx, y + 2),  # Top point
        (cx + 10, y + size - 8),
        (cx + 8, y + size - 2),
        (cx, y + size),
        (cx - 8, y + size - 2),
        (cx - 10, y + size - 8),
    ]
    draw.polygon(points, fill=0)


def draw_icon_light(draw, x, y, is_on=False, size=ICON_SIZE):
    """Draw a light bulb icon"""
    cx = x + size//2
    # Bulb
    r = size//3
    draw.ellipse([cx - r, y + 2, cx + r, y + 2 + r*2],
                 fill=0 if is_on else None, outline=0, width=2)
    # Base
    draw.rectangle([cx - 4, y + size - 10, cx + 4, y + size - 4], fill=0)
    draw.line([cx - 4, y + size - 8, cx + 4, y + size - 8], fill=255, width=1)
    draw.line([cx - 4, y + size - 6, cx + 4, y + size - 6], fill=255, width=1)
    # Filament lines if off
    if not is_on:
        draw.arc([cx - r + 4, y + 6, cx + r - 4, y + 2 + r*2 - 6], 0, 180, fill=0, width=1)


def draw_icon_battery(draw, x, y, percent=100, size=ICON_SIZE):
    """Draw a battery icon with level"""
    # Battery outline
    draw.rectangle([x, y + 6, x + size - 4, y + size - 6], outline=0, width=2)
    # Battery tip
    draw.rectangle([x + size - 4, y + 10, x + size, y + size - 10], fill=0)
    # Fill level
    fill_width = int((size - 10) * percent / 100)
    if fill_width > 0:
        draw.rectangle([x + 3, y + 9, x + 3 + fill_width, y + size - 9], fill=0)


def get_reminders(limit: int = 5) -> list[str]:
    """Get incomplete reminders from macOS Reminders app"""
    try:
        script = f'''
tell application "Reminders"
    set output to ""
    set cnt to 0
    repeat with r in (reminders whose completed is false)
        if cnt < {limit} then
            set output to output & name of r & linefeed
            set cnt to cnt + 1
        end if
    end repeat
    return output
end tell
'''
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return [r.strip() for r in result.stdout.strip().split('\n') if r.strip()]
    except Exception as e:
        print(f"Reminders error: {e}")
    return []


def get_calendar_events(days: int = 2) -> list[str]:
    """Get upcoming calendar events from macOS Calendar using icalBuddy"""
    try:
        result = subprocess.run([
            "icalBuddy", "-n", "-ea", "-nc", "-nrd", "-npn",
            "-df", "%a %m/%d",
            "-tf", "%H:%M",
            "-iep", "title,datetime",
            "-po", "datetime,title",
            "-b", "",
            f"eventsToday+{days}"
        ], capture_output=True, text=True, env={**os.environ, "TERM": "dumb"})
        if result.returncode == 0 and result.stdout.strip():
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
            clean_output = ansi_escape.sub('', result.stdout)
            events = []
            for line in clean_output.strip().split('\n'):
                line = line.strip()
                if line:
                    events.append(line)
            return events[:8]
    except Exception as e:
        print(f"Calendar error: {e}")
    return []


def get_ha_state(entity_id: str, token: str = None) -> dict | None:
    """Fetch entity state from Home Assistant"""
    token = token or HA_TOKEN
    if not token:
        return None
    try:
        result = subprocess.run([
            "curl", "-s", "-m", "5",
            "-H", f"Authorization: Bearer {token}",
            f"{HA_URL}/api/states/{entity_id}"
        ], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout:
            return json.loads(result.stdout)
    except Exception as e:
        print(f"HA error for {entity_id}: {e}")
    return None


def draw_flip_clock(draw, x, y, time_str, font):
    """Draw a flip clock style time display"""
    # Draw each digit in a box
    digit_width = 120
    digit_height = 160
    gap = 15
    colon_width = 30

    cx = x
    for i, char in enumerate(time_str):
        if char == ':':
            # Draw colon
            dot_size = 12
            draw.ellipse([cx + 8, y + 50, cx + 8 + dot_size, y + 50 + dot_size], fill=0)
            draw.ellipse([cx + 8, y + 100, cx + 8 + dot_size, y + 100 + dot_size], fill=0)
            cx += colon_width
        else:
            # Draw digit box
            draw.rounded_rectangle([cx, y, cx + digit_width, y + digit_height],
                                   radius=10, fill=0)
            # Draw digit in white
            char_bbox = draw.textbbox((0, 0), char, font=font)
            char_w = char_bbox[2] - char_bbox[0]
            char_h = char_bbox[3] - char_bbox[1]
            draw.text((cx + (digit_width - char_w) // 2, y + (digit_height - char_h) // 2 - 10),
                      char, font=font, fill=255)
            # Draw horizontal line in middle (flip effect)
            draw.line([cx + 5, y + digit_height // 2, cx + digit_width - 5, y + digit_height // 2],
                      fill=80, width=2)
            cx += digit_width + gap

    return cx - x  # Return total width


def draw_calendar_grid(draw, x, y, width, height, events, fonts):
    """Draw a calendar grid for the current month"""
    import calendar
    from datetime import datetime

    now = datetime.now()
    cal = calendar.Calendar(firstweekday=6)  # Start on Sunday
    month_days = cal.monthdayscalendar(now.year, now.month)

    font_month = fonts['large']
    font_day_header = fonts['small']
    font_day = fonts['medium']

    # Month/Year header
    month_name = now.strftime("%B %Y")
    draw.text((x, y), month_name, font=font_month, fill=0)
    y += 50

    # Day headers
    days = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa']
    cell_width = width // 7
    cell_height = (height - 80) // len(month_days)

    for i, day in enumerate(days):
        dx = x + i * cell_width + (cell_width - 25) // 2
        draw.text((dx, y), day, font=font_day_header, fill=100)
    y += 35

    # Draw grid
    for week in month_days:
        for i, day in enumerate(week):
            if day == 0:
                continue
            dx = x + i * cell_width
            dy = y

            # Get day text dimensions for centering
            day_str = str(day)
            day_bbox = draw.textbbox((0, 0), day_str, font=font_day)
            day_w = day_bbox[2] - day_bbox[0]
            day_h = day_bbox[3] - day_bbox[1]

            # Highlight today with square
            if day == now.day:
                square_size = min(cell_width, cell_height) - 10
                sq_x = dx + (cell_width - square_size) // 2
                sq_y = dy + (cell_height - square_size) // 2
                draw.rectangle([sq_x, sq_y, sq_x + square_size, sq_y + square_size], fill=0)
                fill_color = 255
            else:
                fill_color = 0

            # Draw day number centered
            text_x = dx + (cell_width - day_w) // 2
            text_y = dy + (cell_height - day_h) // 2 - 5
            draw.text((text_x, text_y), day_str, font=font_day, fill=fill_color)

        y += cell_height


def get_todays_events() -> list[str]:
    """Get today's calendar events only"""
    try:
        result = subprocess.run([
            "icalBuddy", "-n", "-ea", "-nc", "-nrd", "-npn",
            "-tf", "%H:%M",
            "-iep", "title,datetime",
            "-po", "datetime,title",
            "-b", "",
            "eventsToday"
        ], capture_output=True, text=True, env={**os.environ, "TERM": "dumb"})
        if result.returncode == 0 and result.stdout.strip():
            import re
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
            clean_output = ansi_escape.sub('', result.stdout)
            events = [line.strip() for line in clean_output.strip().split('\n') if line.strip()]
            return events[:10]
    except Exception as e:
        print(f"Today's events error: {e}")
    return []


def create_dashboard_image(output_path: Path, token: str = None) -> None:
    """Create dashboard - 3 slices: agenda/weather, reminders/health, calendar"""
    img = Image.new('L', (SCREEN_WIDTH, SCREEN_HEIGHT), color=255)
    draw = ImageDraw.Draw(img)

    # Load fonts - larger sizes
    try:
        font_huge = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 72)
        font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 48)
        font_medium = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
        font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
        font_tiny = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
    except:
        font_huge = font_large = font_medium = font_small = font_tiny = ImageFont.load_default()

    fonts = {'huge': font_huge, 'large': font_large, 'medium': font_medium,
             'small': font_small, 'tiny': font_tiny}

    now = datetime.now()

    margin = 40
    gap = 20
    col_width = (SCREEN_WIDTH - 2*margin - gap) // 2
    slice_height = (SCREEN_HEIGHT - 2*margin - 2*gap) // 3

    y = margin

    # ========== SLICE 1: Today's Agenda (left) | Weather (right) ==========

    # Today's Agenda - Col A
    draw_rounded_rect(draw, [margin, y, margin + col_width, y + slice_height],
                      CARD_RADIUS, outline=0, width=CARD_BORDER)

    # Header with date
    date_str = now.strftime("%a, %b %d")
    draw.text((margin + 20, y + 15), "Today", font=font_large, fill=0)
    draw.text((margin + 20, y + 55), date_str, font=font_medium, fill=100)

    # Today's events
    todays_events = get_todays_events()
    ey = y + 100
    if todays_events:
        for event in todays_events[:8]:
            if len(event) > 30:
                event = event[:27] + "..."
            draw.text((margin + 20, ey), event, font=font_small, fill=0)
            ey += 42
    else:
        draw.text((margin + 20, ey), "No events today", font=font_small, fill=128)

    # Weather - Col B
    col_b_x = margin + col_width + gap
    draw_rounded_rect(draw, [col_b_x, y, SCREEN_WIDTH - margin, y + slice_height],
                      CARD_RADIUS, outline=0, width=CARD_BORDER)

    draw.text((col_b_x + 20, y + 15), "Weather", font=font_large, fill=0)

    weather_state = get_ha_state("weather.forecast_home", token)
    condition = weather_state.get("state", "cloudy") if weather_state else "cloudy"
    temp = weather_state.get("attributes", {}).get("temperature", "?") if weather_state else "?"

    # Weather icon (large, centered)
    draw_icon_weather(draw, col_b_x + 20, y + 70, condition, size=100)

    # Big temperature next to icon
    draw.text((col_b_x + 140, y + 90), f"{temp}°", font=font_huge, fill=0)

    # Condition below icon
    draw.text((col_b_x + 20, y + 200), condition.replace("-", " ").title(), font=font_medium, fill=0)

    # Indoor stats (customize these entity IDs for your setup)
    indoor_temp = get_ha_state("sensor.indoor_temperature", token)
    indoor_hum = get_ha_state("sensor.indoor_humidity", token)
    wy = y + 250
    if indoor_temp:
        draw.text((col_b_x + 20, wy), f"Inside: {indoor_temp.get('state', '?')}°C", font=font_small, fill=0)
        wy += 40
    if indoor_hum:
        draw.text((col_b_x + 20, wy), f"Humidity: {indoor_hum.get('state', '?')}%", font=font_small, fill=0)

    y += slice_height + gap

    # ========== SLICE 2: Reminders (left) | Health (right) ==========

    # Reminders - Col A
    draw_rounded_rect(draw, [margin, y, margin + col_width, y + slice_height],
                      CARD_RADIUS, outline=0, width=CARD_BORDER)

    draw_icon_reminder(draw, margin + 20, y + 18)
    draw.text((margin + 60, y + 15), "Reminders", font=font_large, fill=0)

    reminders = get_reminders(12)
    ry = y + 60
    for reminder in (reminders or ["No reminders"])[:10]:
        if len(reminder) > 28:
            reminder = reminder[:25] + "..."
        draw.text((margin + 20, ry), f"• {reminder}", font=font_small, fill=0 if reminders else 128)
        ry += 40
        if ry > y + slice_height - 20:
            break

    # Health - Col B
    draw_rounded_rect(draw, [col_b_x, y, SCREEN_WIDTH - margin, y + slice_height],
                      CARD_RADIUS, outline=0, width=CARD_BORDER)

    draw.text((col_b_x + 20, y + 15), "Health", font=font_large, fill=0)

    # Health data from HA (customize these entity IDs as needed)
    health_y = y + 65

    # Example health entities - adjust these to your actual HA entities
    health_items = [
        ("sensor.steps_today", "Steps"),
        ("sensor.heart_rate", "Heart Rate"),
        ("sensor.sleep_hours", "Sleep"),
        ("sensor.weight", "Weight"),
    ]

    for entity_id, label in health_items:
        state = get_ha_state(entity_id, token)
        if state:
            value = state.get("state", "?")
            unit = state.get("attributes", {}).get("unit_of_measurement", "")
            draw.text((col_b_x + 20, health_y), f"{label}: {value} {unit}".strip(), font=font_small, fill=0)
        else:
            draw.text((col_b_x + 20, health_y), f"{label}: --", font=font_small, fill=128)
        health_y += 45

    y += slice_height + gap

    # ========== SLICE 3: Month Calendar (full width) ==========

    draw_rounded_rect(draw, [margin, y, SCREEN_WIDTH - margin, y + slice_height],
                      CARD_RADIUS, outline=0, width=CARD_BORDER)

    calendar_events = get_calendar_events(7)
    draw_calendar_grid(draw, margin + 30, y + 15, SCREEN_WIDTH - 2*margin - 60, slice_height - 30,
                       calendar_events, fonts)

    # Footer
    footer = f"Updated: {now.strftime('%H:%M:%S')}"
    draw.text((margin, SCREEN_HEIGHT - 25), footer, font=font_tiny, fill=160)

    img.save(output_path, 'PNG')
