"""Inhalte für die Projektseite: Anwendungsbeispiele und Ideen."""

# (Ikone, Titel, Beschreibung, YAML)
BEISPIELE = [
    (
        "glocke",
        "Neue Umfrage aufs Handy",
        "Jede neue Umfrage zum Bundestag mit Institut und den Werten aller Parteien in fester Reihenfolge.",
        """alias: Umfragen – neue Umfrage aufs Handy
triggers:
  - trigger: event
    event_type: dawum_neue_umfrage
    event_data:
      parlament_id: bundestag
actions:
  - action: notify.mobile_app_dein_handy
    data:
      title: "Neue Umfrage: {{ trigger.event.data.institut }}"
      message: "{{ trigger.event.data.text }}"
      data:
        url: https://dawum.de/""",
    ),
    (
        "schwelle",
        "Fünf-Prozent-Hürde im Blick",
        "Meldet, wenn eine Partei im Bundestags-Trend die Fünf-Prozent-Marke über- oder unterschreitet – für alle Parteien gleich.",
        """alias: Umfragen – Fünf-Prozent-Hürde
triggers:
  - trigger: state
    entity_id:
      - sensor.trend_bundestag_cdu_csu
      - sensor.trend_bundestag_spd
      - sensor.trend_bundestag_grune
      - sensor.trend_bundestag_fdp
      - sensor.trend_bundestag_afd
      - sensor.trend_bundestag_linke
      - sensor.trend_bundestag_bsw
    not_from: [unavailable, unknown]
    not_to: [unavailable, unknown]
conditions:
  - "{{ trigger.from_state.state | is_number and trigger.to_state.state | is_number
        and (trigger.from_state.state | float < 5) != (trigger.to_state.state | float < 5) }}"
actions:
  - action: notify.mobile_app_dein_handy
    data:
      title: Fünf-Prozent-Hürde
      message: >-
        {{ trigger.to_state.attributes.partei }} liegt im Trend jetzt
        {{ 'unter' if trigger.to_state.state | float < 5 else 'über' }} fünf Prozent
        ({{ trigger.to_state.state | replace('.', ',') }} %).""",
    ),
    (
        "lautsprecher",
        "Sonntagsfrage zum Frühstück",
        "Sonntags um halb acht liest ein Lautsprecher den Bundestags-Trend aller Parteien vor.",
        """alias: Umfragen – Sonntagsfrage zum Frühstück
triggers:
  - trigger: time
    at: "07:30:00"
conditions:
  - condition: time
    weekday: [sun]
actions:
  - action: tts.speak
    target:
      entity_id: tts.home_assistant_cloud   # oder eine andere TTS-Engine
    data:
      media_player_entity_id: media_player.kueche
      message: >
        Sonntagsfrage Bundestag im 14-Tage-Trend:
        {% for p in ['cdu_csu', 'spd', 'grune', 'fdp', 'afd', 'linke', 'bsw'] %}
        {%- set s = states['sensor.trend_bundestag_' ~ p] %}
        {%- if s and s.state | is_number %}
        {{ s.attributes.partei }} {{ s.state | replace('.', ',') }} Prozent.
        {%- endif %}
        {%- endfor %}""",
    ),
    (
        "sprung",
        "Sprung-Alarm",
        "Meldet, wenn sich ein Wert gegenüber der vorigen Umfrage um mehr als zwei Punkte bewegt.",
        """alias: Umfragen – Sprung um mehr als zwei Punkte
triggers:
  - trigger: state
    entity_id:
      - sensor.umfrage_bundestag_cdu_csu
      - sensor.umfrage_bundestag_spd
      - sensor.umfrage_bundestag_grune
      - sensor.umfrage_bundestag_fdp
      - sensor.umfrage_bundestag_afd
      - sensor.umfrage_bundestag_linke
      - sensor.umfrage_bundestag_bsw
conditions:
  # nur echte Wertänderungen, nicht der Wechsel von oder zu „nicht verfügbar“
  - "{{ trigger.from_state.state | is_number and trigger.to_state.state | is_number
        and (trigger.to_state.state | float - trigger.from_state.state | float) | abs > 2 }}"
actions:
  - action: notify.mobile_app_dein_handy
    data:
      title: Deutliche Veränderung
      message: >-
        {{ trigger.to_state.attributes.partei }}: {{ trigger.from_state.state }} → {{ trigger.to_state.state }} %
        ({{ trigger.to_state.attributes.institut }})""",
    ),
]

# (Ikone, Titel, Text)
IDEEN = [
    (
        "karte",
        "Widget und Kachel",
        "Die Companion-App zeigt einzelne Werte als Widget auf dem Startbildschirm, als Kachel unter Wear OS oder als Komplikation auf der Apple Watch.",
    ),
    (
        "bildschirm",
        "E-Ink-Anzeige",
        "Ein E-Ink-Display mit ESPHome zeigt den Trend dauerhaft an der Wand; ein Abruf am Tag genügt, die Anzeige bleibt ohne Strom erhalten.",
    ),
    (
        "kalender",
        "Wahltag-Modus",
        "Am Wahltag erinnert das Smart-Home-Briefing an den Schluss der Wahllokale, und das Dashboard wechselt in eine eigene Ansicht.",
    ),
]
