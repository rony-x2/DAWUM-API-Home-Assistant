# DAWUM Wahlumfragen für Home Assistant

<img src="custom_components/dawum/brand/icon.png" alt="" width="96" align="right">

Aktuelle Wahlumfragen aus der freien [DAWUM](https://dawum.de)-Datenbank
in Home Assistant – für den Bundestag und alle 16 Landtage, mit jeweils
einem Sensor pro Partei und einem 14-Tage-Trend als Mittelwert über
alle Institute.

Projektseite mit Vorführung und Beispielen: [poc.deutschkaemer.info/dawum-home-assistant](https://poc.deutschkaemer.info/dawum-home-assistant/)

> **Ab Version 6.0.0 eine eigene Integration** statt eines YAML-Pakets:
> Einrichtung über die Oberfläche, installierbar über den Marketplace, mit
> Dashboard-Karte und Ereignis bei neuen Umfragen. Die Entitäts-IDs bleiben
> gleich, Verläufe und Langzeitstatistiken laufen weiter. Wer das Paket bisher
> nutzt, findet unten den [Umstieg](#umstieg-vom-yaml-paket). Das alte Paket
> liegt weiter in [Version 5.0.0](https://github.com/rony-x2/DAWUM-API-Home-Assistant/releases/tag/5.0.0).


## Vorschau

![Trend-Übersicht zum Bundestag](docs/screenshot-bundestag-trend.png)

*Trend-Werte für den Bundestag als einfache Entity-Karte – jeder
Eintrag ist ein eigener Sensor mit eigenem Verlauf in den Long-Term
Statistics.*

![Eigene Auswahl aus mehreren Parlamenten](docs/screenshot-eigene-auswahl.png)

*Sensoren aus verschiedenen Parlamenten lassen sich beliebig
kombinieren – hier eine kleine Mischung aus Baden-Württemberg,
Berlin und Hessen.*


## Was du bekommst

Bis zu 238 Sensoren aus einem einzigen Abruf pro Stunde – welche Parlamente und Parteien, wählst du bei der Einrichtung:

| Schema | Bedeutung |
|:--|:--|
| `sensor.umfrage_<land>_<partei>` | Wert der jüngsten Einzelumfrage |
| `sensor.trend_<land>_<partei>` | 14-Tage-Mittelwert über alle Institute |

Beispiele:

- `sensor.umfrage_bundestag_afd` – aktuelle AfD-Umfrage zum Bundestag
- `sensor.trend_bayern_cdu_csu` – CSU-Trend in Bayern (14 Tage)
- `sensor.umfrage_thuringen_grune` – aktuelle Grünen-Umfrage in Thüringen
- `sensor.trend_nordrhein_westfalen_spd` – SPD-Trend in NRW

Alle Sensoren haben `unit_of_measurement: %` und
`state_class: measurement` und werden damit automatisch in den
Long-Term Statistics von Home Assistant aufgezeichnet. Verlaufsgraphen
und Statistik-Karten funktionieren ohne Zusatzkonfiguration.


Dazu je Parlament ein Ereignis `event.dawum_<parlament>_neue_umfrage` und auf dem
Bus `dawum_neue_umfrage`, sobald eine neue Umfrage in der Datenbank steht – mit
Institut, Auftraggeber, Datum, Befragten und den Werten aller Parteien.


## Installation

**Über den Marketplace:** Einstellungen → Marketplace → ⋮ → Benutzerdefinierte
Repositories → `https://github.com/rony-x2/DAWUM-API-Home-Assistant`, Typ
„Integration“. Danach „DAWUM Wahlumfragen“ installieren und Home Assistant neu
starten.

**Im Terminal:**

```bash
cd /config && mkdir -p custom_components && \
  curl -fsSL https://github.com/rony-x2/DAWUM-API-Home-Assistant/archive/refs/heads/main.tar.gz | \
  tar xz --strip-components=2 -C custom_components DAWUM-API-Home-Assistant-main/custom_components/dawum && \
  ha core restart
```

Dann Einstellungen → Geräte & Dienste → Integration hinzufügen → „DAWUM
Wahlumfragen“: Parlamente, Parteien, Trend-Zeitraum (14 Tage) und Abrufabstand
(60 Minuten) wählen. Alles lässt sich später über „Konfigurieren“ ändern.


## Umstieg vom YAML-Paket

1. `packages/dawum_umfragen.yaml` löschen und Home Assistant neu starten.
2. Die Integration wie oben installieren und einrichten.
3. Fertig: Die Integration übernimmt die Entitäts-IDs des Pakets
   (`sensor.umfrage_…`, `sensor.trend_…`). Karten, Automationen und
   Langzeitstatistiken laufen weiter, weil Home Assistant sie an der
   Entitäts-ID festmacht.

Läuft das Paket beim Einrichten noch, meldet eine Reparatur unter
Einstellungen → System → Reparaturen, dass es entfernt werden sollte.


## Dashboard-Karte

Die Integration bringt die Karte `custom:dawum-card` mit: für ein Parlament
alle Parteien als Balken, mit Umschalter zwischen Trend und jüngster Umfrage.

```yaml
type: custom:dawum-card
parlament: bundestag   # Slug wie unten
art: trend             # oder: umfrage
umschalter: true       # Trend/Umfrage in der Karte umschalten
auswahl: false         # Parlament in der Karte wählbar
```


## Weitere Lovelace-Karten

In der Datei `lovelace/examples.yaml` liegen mehrere fertige Karten zum
Kopieren – sie funktionieren mit der Integration genauso wie mit dem früheren Paket – jeweils zwischen den Trennlinien (`---`):

- Einfache Liste aller Parteien zum Bundestag (ohne HACS)
- Balkendiagramm mit `bar-card` (HACS)
- Donut-Diagramm mit `apexcharts-card` (HACS)
- Gauge mit Verlaufsgraph für eine einzelne Partei
- Vergleich derselben Partei über mehrere Bundesländer
- Glance-Karte für eine Bundeslandübersicht
- `vertical-stack` mit allem zusammen auf einer Seite

Pro manueller Karte immer **einen** Block einfügen
(*Karte hinzufügen → Manuell* im UI-Editor).


## Anwendungsbeispiele

Die Sensoren sind ganz normale numerische Sensoren – damit lassen sich
beliebige Home-Assistant-Automationen darauf aufbauen. Ein paar Ideen
zur Inspiration:

(Die YAML-Beispiele nutzen die Schreibweise `triggers:`/`actions:` ab
Home Assistant 2024.10.)

### Schwellenwert-Benachrichtigung

Push aufs Handy, sobald eine Partei bundesweit über einen bestimmten
Wert klettert:

```yaml
automation:
  - alias: "Umfragewert über 30 Prozent"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.umfrage_bundestag_afd
        above: 30
    actions:
      - action: notify.mobile_app_dein_geraet
        data:
          title: "Neue Umfrage"
          message: >
            AfD im Bund jetzt bei
            {{ states('sensor.umfrage_bundestag_afd') }} %.
```

### Morgenbriefing per Sprachausgabe

Bei der Morgenroutine die aktuellen Werte auf einem Smart Speaker
vorlesen lassen:

```yaml
- action: tts.speak
  target:
    entity_id: tts.home_assistant_cloud   # oder eine andere TTS-Engine
  data:
    media_player_entity_id: media_player.kuechen_lautsprecher
    message: >
      Sonntagsfrage Bundestag im 14-Tage-Trend: Union bei
      {{ states('sensor.trend_bundestag_cdu_csu') }} Prozent,
      AfD bei {{ states('sensor.trend_bundestag_afd') }} Prozent,
      SPD bei {{ states('sensor.trend_bundestag_spd') }} Prozent.
```

### Sprung-Alarm bei großen Veränderungen

Sofort-Benachrichtigung, wenn sich ein Wert gegenüber der vorherigen
Umfrage um mehr als zwei Prozentpunkte verschiebt:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.umfrage_bundestag_spd
conditions:
  # nur echte Wertänderungen, nicht den Wechsel von/zu "nicht verfügbar"
  - condition: template
    value_template: >
      {{ trigger.from_state.state | is_number
         and trigger.to_state.state | is_number
         and (trigger.to_state.state | float
              - trigger.from_state.state | float) | abs > 2 }}
```

### Neue Umfrage aufs Handy

Ab Version 6.0.0 meldet die Integration jede neue Umfrage als Ereignis.
Die mitgelieferte Vorlage „DAWUM: Neue Umfrage – Benachrichtigung“ macht
daraus mit wenigen Klicks eine Automation; von Hand:

```yaml
triggers:
  - trigger: event
    event_type: dawum_neue_umfrage
    event_data:
      parlament_id: bundestag
actions:
  - action: notify.mobile_app_dein_geraet
    data:
      title: "Neue Umfrage: {{ trigger.event.data.institut }}"
      message: "{{ trigger.event.data.text }}"
```

### Ambient-Anzeige in Parteifarben

Eine smarte Lampe (Hue, Lifx, ESPHome-LED-Strip) leuchtet in der
Markenfarbe der jeweils führenden Partei – z.B. schwarz für die Union,
rot für SPD, grün für Grüne, blau für AfD. Hübsches Statusobjekt für
den Flur oder den Schreibtisch.

### Smartphone-Widget per Companion App

Die [Home Assistant Companion App](https://companion.home-assistant.io)
bringt Homescreen-Widgets mit, die einen einzelnen Sensorwert direkt
anzeigen – ideal für den eigenen Lieblings-Trend, ohne erst die App
öffnen zu müssen. Auf Wear OS und der Apple Watch funktioniert das
analog als Tile beziehungsweise Komplikation.

### E-Ink-Statusdisplay

Ein ESPHome-betriebenes E-Ink-Modul (MagTag, M5Paper, Inkplate) lässt
sich als dauerhaftes Wahltrend-Display an die Wand hängen. Werte
werden über die Home-Assistant-API abgefragt, ein Update einmal pro
Tag genügt – die E-Ink-Anzeige bleibt auch ohne Strom erhalten.

### Telegram- oder Discord-Bot

Per Slash-Kommando oder zeitgesteuert schickt Home Assistant einen
formatierten Schnappschuss aller Bundestagswerte in eine
Telegram-Gruppe oder einen Discord-Channel. Macht sich gut als
wöchentliches Update für Polit-interessierte Freunde.

### Wahltag-Modus

Am Tag einer Bundestags- oder Landtagswahl schaltet der Fernseher
automatisch auf den Tagesschau-Stream, das Smart-Home-Briefing
erinnert an den Wahllokal-Schluss, und das Lovelace-Dashboard
wechselt für 24 Stunden in eine spezielle Wahlabend-Ansicht mit
Live-Umfragen und Hochrechnungen.


## Sensor-Schema im Detail

### Parlament-Slugs

Die Entitäts-IDs stammen aus der Zeit des YAML-Pakets: Home Assistant entfernte damals Umlaute **komplett**
statt zu transliterieren („Grüne" → `grune`, nicht `gruene`). Die
finalen Slugs sind:

| Parlament | Slug |
|:--|:--|
| Bundestag | `bundestag` |
| Baden-Württemberg | `baden_wurttemberg` |
| Bayern | `bayern` |
| Berlin | `berlin` |
| Brandenburg | `brandenburg` |
| Bremen | `bremen` |
| Hamburg | `hamburg` |
| Hessen | `hessen` |
| Mecklenburg-Vorpommern | `mecklenburg_vorpommern` |
| Niedersachsen | `niedersachsen` |
| Nordrhein-Westfalen | `nordrhein_westfalen` |
| Rheinland-Pfalz | `rheinland_pfalz` |
| Saarland | `saarland` |
| Sachsen | `sachsen` |
| Sachsen-Anhalt | `sachsen_anhalt` |
| Schleswig-Holstein | `schleswig_holstein` |
| Thüringen | `thuringen` |

### Partei-Slugs

| Partei | Slug |
|:--|:--|
| CDU/CSU | `cdu_csu` |
| SPD | `spd` |
| Grüne | `grune` |
| FDP | `fdp` |
| AfD | `afd` |
| Linke | `linke` |
| BSW | `bsw` |

In Bayern wird der `cdu_csu`-Sensor automatisch auf den CSU-Wert
gemappt; im Bundestag auf CDU/CSU; in den übrigen Bundesländern auf CDU.

### Verhalten bei fehlenden Daten

Sensoren von Parteien, die in der jeweiligen Umfrage nicht abgefragt
wurden (z.B. BSW in einigen Stadtstaaten), sind `unavailable`
(„nicht verfügbar“).
Das ist gewollt und zeigt direkt an, wo Daten dünn sind.

Trend-Sensoren ohne Umfragen in den letzten 14 Tagen sind ebenfalls
`unavailable` – betrifft vor allem kleinere Bundesländer wie Bremen oder
das Saarland, die selten umfragt werden.


## Architektur

Ein einzelner Abruf pro Stunde lädt
`https://api.dawum.de/newest_surveys.json` – die kompakte API-Variante
mit jeweils der neuesten Umfrage pro Institut und Parlament. Die
Integration rechnet daraus wie das frühere Paket: „Umfrage“ ist der Wert
der jüngsten Umfrage je Parlament, „Trend“ der einfache arithmetische
Mittelwert über alle Umfragen aller Institute der letzten 14 Tage.
Weist ein Institut CDU und CSU getrennt aus, werden die Werte je Umfrage
addiert. Sensoren ohne Wert sind „nicht verfügbar“.

Der DAWUM-Wahltrend auf der Website verwendet eine zusätzliche Gewichtung
nach Aktualität (jüngere Umfragen stärker); die Werte unterscheiden sich
daher typischerweise um wenige Zehntelprozentpunkte.

Neue Umfragen erkennt die Integration an ihrer Kennung in der Datenbank.
Beim ersten Abruf merkt sie sich nur, was schon da ist; nach einem
Neustart meldet sie nur Umfragen vom selben Tag.


## Anpassen

Parlamente, Parteien, Trend-Zeitraum und Abrufabstand stehen unter
Einstellungen → Geräte & Dienste → DAWUM Wahlumfragen → Konfigurieren.
Weitere Parteien (etwa Freie Wähler oder SSW) lassen sich in
`custom_components/dawum/const.py` in der Liste `PARTEIEN` ergänzen.


## Datenherkunft und Lizenz

### Daten

Die Wahlumfragen stammen aus der freien Datenbank von
[DAWUM](https://dawum.de) und werden unter der
**[Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/)**
bereitgestellt.

Bei Verwendung der Daten – etwa in Screenshots, Berichten oder eigenen
Anwendungen, die auf diese Sensoren aufbauen – sind die
Lizenzbedingungen zu beachten. Insbesondere ist DAWUM als Quelle zu
nennen und zu verlinken; bei abgeleiteten Datenbanken oder
Datensammlungen muss die ODbL ebenfalls angewendet werden. Details
und Hinweise zur Benennung unter
[dawum.de/Urheberrecht](https://dawum.de/Urheberrecht/).

### Konfigurationscode

Der Quelltext dieses Repositorys steht unter der MIT-Lizenz
(siehe [LICENSE](LICENSE)). Er verarbeitet DAWUM-Daten zur Laufzeit,
stellt aber selbst keine abgeleitete Datenbank dar.


## Beitragen

Issues und Pull Requests sind willkommen – besonders hilfreich:

- Fehlerberichte mit konkreten Sensor-Werten und Logauszügen
- weitere Lovelace-Beispiele
- Anpassungen für regionale Besonderheiten (SSW, Freie Wähler etc.)


## Danksagung

Diese Lösung wäre ohne die freie DAWUM-Datenbank von Philipp Guttmann
nicht möglich. Vielen Dank für das Bereitstellen der API und für die
freundliche Erlaubnis zur Nutzung im Rahmen dieses Projekts.
