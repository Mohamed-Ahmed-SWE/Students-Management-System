"""Colours, fonts and icons in one place. Each colour is (light mode, dark mode)."""
import os
import sys

import customtkinter as ctk
from PIL import Image

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets")
WINDOW_ICON = os.path.join(ASSETS, "logo.ico")

PAGE = ("#F3F6F4", "#0F1613")
CARD = ("#FFFFFF", "#18211D")
BORDER = ("#DFE7E2", "#2B3731")
TEXT = ("#17251E", "#E9F0EC")
MUTED = ("#5C6B63", "#9FB0A7")
ACCENT = ("#16794C", "#3FBF82")
ACCENT_HOVER = ("#0F5F3B", "#5BD099")
ON_ACCENT = ("#FFFFFF", "#0C1A13")
SOFT = ("#E2F1E9", "#1D3A2C")
CHOSEN = ("#BFE3CF", "#2A5A42")
DANGER = ("#B3372F", "#F08A80")
STRIPE = ("#F8FAF9", "#1C2622")

# Charts. A program keeps its colour everywhere.
SERIES = (("#257DE0", "#338CED"), ("#F47230", "#E76624"), ("#00B894", "#00A888"), ("#F2A600", "#D28E05"),
          ("#EE7FAC", "#E24D8B"))
SPRING = ("#008A17", "#0AAC23")
SUMMER = ("#6A4CE2", "#9887EF")

FAMILY = "Segoe UI" if sys.platform == "win32" else None


def pick(colour):
    """The colour for the mode that is on now. Tables and charts need one plain colour."""
    return colour[ctk.get_appearance_mode() == "Dark"]


def font(size=14, bold=False):
    return ctk.CTkFont(family=FAMILY, size=size, weight="bold" if bold else "normal")


def icon(name, colour=MUTED, size=18):
    """Load an icon and paint it in one colour for each mode."""
    shape = Image.open(os.path.join(ASSETS, f"{name}.png")).getchannel("A")
    images = []
    for shade in colour:
        image = Image.new("RGBA", shape.size, shade)
        image.putalpha(shape)
        images.append(image)
    return ctk.CTkImage(images[0], images[1], size=(size, size))


def logo(size=40):
    return ctk.CTkImage(Image.open(os.path.join(ASSETS, "logo.png")), size=(size, size))
