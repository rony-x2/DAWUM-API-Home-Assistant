"""Auswertung der DAWUM-Daten (ohne Home-Assistant-Abhängigkeiten, damit leicht testbar).

Rechnet wie das frühere YAML-Paket: „Umfrage“ ist der Wert der jüngsten Umfrage je Parlament, „Trend“ der
einfache Mittelwert über alle Umfragen der letzten Tage (eine je Institut, wie newest_surveys.json sie liefert).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from .const import PARLAMENTE, PARTEIEN, Partei


class DatenFehler(Exception):
    """Die Antwort der API ist unbrauchbar."""


@dataclass(slots=True)
class Umfrage:
    id: str
    datum: str
    institut: str | None
    auftraggeber: str | None
    methode: str | None
    befragte: int | None
    zeitraum: tuple[str, str] | None
    ergebnisse: dict[str, float]  # Parteikürzel -> Prozent

    def als_dict(self) -> dict[str, Any]:
        return {
            "umfrage_id": self.id,
            "datum": self.datum,
            "institut": self.institut,
            "auftraggeber": self.auftraggeber,
            "methode": self.methode,
            "befragte": self.befragte,
            "zeitraum_von": self.zeitraum[0] if self.zeitraum else None,
            "zeitraum_bis": self.zeitraum[1] if self.zeitraum else None,
        }


@dataclass(slots=True)
class Trend:
    wert: float | None
    umfragen: int


@dataclass(slots=True)
class ParlamentStand:
    neueste: Umfrage | None
    umfragen: list[Umfrage] = field(default_factory=list)  # neueste zuerst
    werte: dict[str, float | None] = field(default_factory=dict)  # Partei-uid -> Wert der neuesten Umfrage
    trends: dict[str, Trend] = field(default_factory=dict)  # Partei-uid -> Trend
    seit: str = ""


def _name(tabelle: dict, schluessel: Any) -> str | None:
    eintrag = tabelle.get(str(schluessel)) if isinstance(tabelle, dict) else None
    return eintrag.get("Name") if isinstance(eintrag, dict) else None


def _summe(ergebnisse: dict[str, Any], ids: set[str]) -> float | None:
    werte = [float(v) for k, v in ergebnisse.items() if k in ids and isinstance(v, int | float)]
    return sum(werte) if werte else None


def auswerten(daten: Any, heute: date, trend_tage: int) -> dict[str, ParlamentStand]:
    """Stand je Parlament (Schlüssel: Parliament_ID)."""
    if not isinstance(daten, dict) or not isinstance(daten.get("Surveys"), dict):
        raise DatenFehler("Antwort ohne Umfragen")
    parteien_api = daten.get("Parties") or {}
    ids_je_partei: dict[str, set[str]] = {
        p.uid: {
            pid for pid, info in parteien_api.items() if isinstance(info, dict) and info.get("Shortcut") in p.kuerzel
        }
        for p in PARTEIEN
    }
    kuerzel = {pid: info.get("Shortcut", pid) for pid, info in parteien_api.items() if isinstance(info, dict)}
    seit = (heute - timedelta(days=trend_tage)).isoformat()

    roh_je_parlament: dict[str, list[tuple[str, dict]]] = {}
    for sid, s in daten["Surveys"].items():
        if isinstance(s, dict) and isinstance(s.get("Results"), dict) and s.get("Date"):
            roh_je_parlament.setdefault(str(s.get("Parliament_ID")), []).append((sid, s))

    stand: dict[str, ParlamentStand] = {}
    for parlament in PARLAMENTE:
        # nach Datum absteigend; bei gleichem Datum bleibt die Reihenfolge der API (wie sort im Template des Pakets)
        roh = sorted(roh_je_parlament.get(parlament.id, []), key=lambda e: e[1]["Date"], reverse=True)
        umfragen = [
            Umfrage(
                id=sid,
                datum=s["Date"],
                institut=_name(daten.get("Institutes", {}), s.get("Institute_ID")),
                auftraggeber=_name(daten.get("Taskers", {}), s.get("Tasker_ID")),
                methode=_name(daten.get("Methods", {}), s.get("Method_ID")),
                befragte=int(s["Surveyed_Persons"]) if str(s.get("Surveyed_Persons", "")).isdigit() else None,
                zeitraum=(s["Survey_Period"].get("Date_Start"), s["Survey_Period"].get("Date_End"))
                if isinstance(s.get("Survey_Period"), dict)
                else None,
                ergebnisse={kuerzel.get(k, k): float(v) for k, v in s["Results"].items() if isinstance(v, int | float)},
            )
            for sid, s in roh
        ]
        neueste = umfragen[0] if umfragen else None
        neueste_roh = roh[0][1]["Results"] if roh else {}
        im_zeitraum = [s for _, s in roh if s["Date"] >= seit]
        werte: dict[str, float | None] = {}
        trends: dict[str, Trend] = {}
        for partei in PARTEIEN:
            ids = ids_je_partei[partei.uid]
            werte[partei.uid] = _summe(neueste_roh, ids) if neueste else None
            summen = [w for s in im_zeitraum if (w := _summe(s["Results"], ids)) is not None]
            trends[partei.uid] = Trend(round(sum(summen) / len(summen), 1) if summen else None, len(summen))
        stand[parlament.id] = ParlamentStand(neueste=neueste, umfragen=umfragen, werte=werte, trends=trends, seit=seit)
    return stand


def ergebnis_text(umfrage: Umfrage, parteien: tuple[Partei, ...] = PARTEIEN) -> str:
    """Kurzer Text der Ergebnisse in fester Reihenfolge, etwa für Benachrichtigungen."""
    teile = []
    for partei in parteien:
        werte = [v for k, v in umfrage.ergebnisse.items() if k in partei.kuerzel]
        if werte:
            teile.append(f"{partei.name} {sum(werte):g}".replace(".", ","))
    return " · ".join(teile)
