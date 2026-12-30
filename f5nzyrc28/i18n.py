# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
"""Français (texte d'origine) et anglais britannique."""
LANGUAGES = (("fr", "Français"), ("en", "English"))
_lang = "fr"

EN = {
    "RC-28 pour Thetis": "RC-28 for Thetis",
    "TS Fonction": "TS Function",
    "Bande suivante": "Band up",
    "Bande précédente": "Band down",
    "Filtre + étroit": "Narrower filter",
    "Filtre + large": "Wider filter",
    "RIT à zéro": "RIT to zero",
    "Verrouillage du VFO": "VFO lock",
    "Bande +": "Band +",
    "Bande −": "Band −",
    "Filtre −": "Filter −",
    "Filtre +": "Filter +",
    "Verrou": "Lock",
    "Pas de TS Fonction": "TS Function step",
    "Pas à utiliser": "Steps to use",
    "Inverser le sens du VFO": "Reverse VFO direction",
    "Adresse": "Address",
    "Port CAT TCP": "TCP CAT port",
    "Fenêtre": "Window",
    "Toujours au premier plan": "Always on top",
    "Annuler": "Cancel",
    "VFO %s · pas %s%s": "VFO %s · step %s%s",
    "● RC-28 %s": "● RC-28 %s",
    "connecté": "connected",
    "absent": "not found",
}


def default_language(system_name):
    """D'après la langue de Windows (« fr_FR », « en_GB »…)."""
    return "fr" if system_name.lower().startswith("fr") else "en"


def set_language(code):
    global _lang
    _lang = code if code in dict(LANGUAGES) else "en"


def language():
    return _lang


def tr(text):
    return EN.get(text, text) if _lang == "en" else text
