"""Configuration for DPT Dashboard"""

import os

# DPT-CP1 screen dimensions (portrait)
SCREEN_WIDTH = 1404
SCREEN_HEIGHT = 1872
MARGIN = 50

# Home Assistant
HA_URL = os.getenv("HA_URL", "http://homeassistant.local:8123")
HA_TOKEN = os.getenv("HA_TOKEN")

# ADB paths
REMOTE_DIR = "/sdcard/koreader"
REMOTE_IMAGE = f"{REMOTE_DIR}/dashboard.png"

# Refresh interval in seconds (default 5 minutes)
REFRESH_INTERVAL = int(os.getenv("DPT_REFRESH_INTERVAL", "300"))

# Dashboard sections - customize these for your Home Assistant setup
# Replace entity IDs with your own
DASHBOARD_SECTIONS = [
    {
        "title": "Climate",
        "entities": [
            ("weather.home", "Weather"),
            ("sensor.indoor_temperature", "Inside"),
            ("sensor.indoor_humidity", "Humidity"),
        ]
    },
    {
        "title": "Lights",
        "entities": [
            ("light.living_room", "Living Room"),
            ("light.kitchen", "Kitchen"),
            ("light.bedroom", "Bedroom"),
        ]
    },
    {
        "title": "Low Battery",
        "entities": [
            ("sensor.motion_sensor_battery", "Motion Sensor"),
            ("sensor.remote_battery", "Remote"),
            ("sensor.door_sensor_battery", "Door Sensor"),
        ]
    },
]
