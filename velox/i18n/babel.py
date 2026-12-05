"""Internationalization, Pluralization & RTL/LTR support (Flask-Babel parity)."""
from __future__ import annotations

from typing import Any

RTL_LOCALES = {"ar", "fa", "he", "ur", "ps", "sd", "yi"}


class I18n:
    def __init__(self, app: Any = None, *, default_locale: str = "en"):
        self.default_locale = default_locale
        self.catalogs: dict[str, dict[str, str]] = {}
        self.active_locale = default_locale
        if app is not None:
            app.extensions["i18n"] = self

    def add_translations(self, locale: str, mapping: dict[str, str]) -> None:
        self.catalogs.setdefault(locale.lower(), {}).update(mapping)

    def set_locale(self, locale: str) -> None:
        self.active_locale = locale.lower()

    def is_rtl(self, locale: str | None = None) -> bool:
        loc = (locale or self.active_locale).split("-")[0].split("_")[0].lower()
        return loc in RTL_LOCALES

    def gettext(self, key: str, locale: str | None = None, **fmt: Any) -> str:
        loc = (locale or self.active_locale).lower()
        text = self.catalogs.get(loc, {}).get(key) or self.catalogs.get(self.default_locale, {}).get(key) or key
        return text.format(**fmt) if fmt else text

    _ = gettext

    def format_currency(self, amount: float, currency: str = "USD") -> str:
        symbols = {"USD": "$", "EUR": "€", "GBP": "£", "IRR": "﷼"}
        sym = symbols.get(currency.upper(), f"{currency.upper()} ")
        return f"{sym}{amount:,.2f}"
