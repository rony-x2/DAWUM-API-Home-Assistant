"""Rechnung wie im früheren YAML-Paket."""

from datetime import date
import json

from custom_components.dawum.auswertung import auswerten, ergebnis_text

from .conftest import fixture


def test_umfrage_und_trend() -> None:
    stand = auswerten(json.loads(fixture("umfragen.json")), date(2026, 11, 21), 14)
    bund = stand["0"]
    assert bund.neueste.id == "100" and bund.neueste.institut == "Institut A" and bund.neueste.befragte == 1200
    assert bund.werte["cdu_csu"] == 30 and bund.werte["spd"] == 16
    # Trend: Umfragen 100 und 101 (102 ist älter als 14 Tage); in 101 werden CDU und CSU addiert
    assert bund.trends["cdu_csu"].wert == 30.0 and bund.trends["cdu_csu"].umfragen == 2
    assert bund.trends["spd"].wert == 15.0
    assert bund.seit == "2026-11-07"
    # Bayern: CSU allein; BSW nicht abgefragt -> kein Wert
    bayern = stand["2"]
    assert bayern.werte["cdu_csu"] == 38
    assert bayern.werte["bsw"] is None and bayern.trends["bsw"].wert is None
    # Parlament ohne Umfragen
    assert stand["5"].neueste is None and stand["5"].werte["spd"] is None
    assert ergebnis_text(bund.neueste).startswith("CDU/CSU 30 · SPD 16 · Grüne 12")
