import unittest

from app.parsers.base import (
    ArtaSportParser,
    CityTrailParser,
    CyclingRaceParser,
    SourceConfig,
    SourceFieldMap,
)


def make_parser(cls, name: str, parser_type: str):
    return cls(
        SourceConfig(
            name=name,
            base_url="https://example.com",
            listing_urls=["https://example.com"],
            parser_type=parser_type,
            selectors=SourceFieldMap(item="article", title="h3", link="a"),
        )
    )


ARTA_HTML = """
<article class="event-card" data-event-href="/event1367.html">
  <img class="event-image" src="/assets/images/event.jpg" />
  <div class="event-body">
    <span class="event-badge">Легкая атлетика</span>
    <h3><a href="/event1367.html">Турнир по легкой атлетике</a></h3>
    <div class="event-meta">
      <span class="event-date">Дата: 13 декабря 2026 г.</span>
      <span class="event-place">Место: Москва, ул. Инженерная, дом 5А</span>
    </div>
  </div>
</article>
"""

CYCLING_HTML = """
<article class="race-card">
  <div class="race-card__media"><img src="/media/race.jpg" /></div>
  <div class="race-card__body">
    <p class="race-card__date">
      <time datetime="2026-12-05">5 декабря 2026</time>
      · Москва, Крылатская, 10
    </p>
    <h3 class="race-card__title"><a href="/races/sputnik-track-ii">Sputnik Track II этап</a></h3>
    <p class="race-card__kind">Трек · II этап</p>
  </div>
</article>
"""

CITY_TRAIL_JS = """
<script>
  window.cfg = {
      js_city_1_click_reg:      "https://myrace.info/events/2234",
      "js_city_2_click_reg":    "https://myrace.info/events/2236",
  };
</script>
"""


class ArtaSportParserTest(unittest.TestCase):
    def test_parses_event_card_markup(self) -> None:
        parser = make_parser(ArtaSportParser, "Arta Sport", "arta_sport")

        events = parser.parse(ARTA_HTML, "https://arta-sport.ru/predstoyaschie-meropriyatiya/")

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.title, "Турнир по легкой атлетике")
        self.assertEqual(event.starts_at, "2026-12-13T00:00:00")
        self.assertEqual(
            event.source_url, "https://arta-sport.ru/event1367.html"
        )
        self.assertEqual(event.city, "Москва")
        self.assertEqual(
            event.image_url,
            "https://arta-sport.ru/assets/images/event.jpg",
        )


class CyclingRaceParserTest(unittest.TestCase):
    def test_parses_race_card_markup(self) -> None:
        parser = make_parser(CyclingRaceParser, "CyclingRace", "cyclingrace")

        events = parser.parse(CYCLING_HTML, "https://cyclingrace.ru/")

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.title, "Sputnik Track II этап")
        self.assertEqual(event.starts_at, "2026-12-05T00:00:00")
        self.assertEqual(event.city, "Москва")
        self.assertEqual(event.venue, "Крылатская, 10")
        self.assertEqual(event.category, "Велоспорт")
        self.assertEqual(
            event.source_url, "https://cyclingrace.ru/races/sputnik-track-ii"
        )


class CityTrailParserTest(unittest.TestCase):
    def test_reads_myrace_links_with_or_without_quoted_keys(self) -> None:
        parser = make_parser(CityTrailParser, "City Trail", "city_trail")

        links = parser._extract_citytrail_myrace_links(CITY_TRAIL_JS)

        self.assertEqual(
            links,
            {
                1: "https://myrace.info/events/2234",
                2: "https://myrace.info/events/2236",
            },
        )


if __name__ == "__main__":
    unittest.main()
