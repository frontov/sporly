import unittest

from bs4 import BeautifulSoup

from app.parsers.base import (
    RussialoppetParser,
    SourceConfig,
    SourceFieldMap,
)


CALENDAR_HTML = """
<html><body>
  <article class="event-row calendar-row">
    <time class="event-date" datetime="2027-01-23" title="23.01.2027">
      <span class="day">23</span><span class="month">янв</span>
    </time>
    <div class="event-identity">
      <div class="event-copy">
        <a class="event-name" href="/events/ecopark-ski2027.html">
          Экопарк-Алмаз-Ski
        </a>
        <div class="event-location location-mobile">
          <div class="location-copy">
            <span class="location-region">Рязанская обл.</span>
            <span class="location-city">Рязань</span>
          </div>
        </div>
      </div>
    </div>
    <div class="event-distances">
      <span class="distance-value">50 / 25 <span class="unit">км</span></span>
    </div>
  </article>

  <article class="event-row calendar-row">
    <time class="event-date" datetime="2027-02-21" title="21.02.2027 11:00:00">
      <span class="day">21</span><span class="month">фев</span>
    </time>
    <div class="event-identity">
      <div class="event-copy">
        <a class="event-name" href="/events/moscow-2027.html">
          Московский марафон
        </a>
        <div class="event-location location-mobile">
          <div class="location-copy">
            <span class="location-region">Москва</span>
            <span class="location-city">Москва, Лужники БСА</span>
          </div>
        </div>
      </div>
    </div>
    <div class="event-distances">—</div>
  </article>
</body></html>
"""

LEGACY_HTML = """
<html><body>
  <table>
    <tr class="item" id="event-1">
      <td class="item-name-cell"><a href="/events/old.html">Старый старт</a></td>
      <td class="but-cell">
        <span>ЦФО</span>
        <span>Московская обл.</span>
        <span>Дмитров</span>
        <span class="date">05.02.2027</span>
      </td>
    </tr>
  </table>
</body></html>
"""

DETAIL_HTML = """
<html><body>
  <div class="start_info_date">21.02.2027</div>
  <p>Регистрация открыта до 03.02.2027 23:59 MSK</p>
</body></html>
"""

DETAIL_WITH_TIME_HTML = """
<html><body>
  <p>Регистрация участников будет открыта до 18:00 12.02.2027.</p>
</body></html>
"""

DETAIL_WITH_DOTTED_TIME_HTML = """
<html><body>
  <p>Регистрация открыта. Пройти регистрацию на мероприятие до 23.59
     29.03.2027 на платформе Russialoppet.ru.</p>
</body></html>
"""

DETAIL_WITH_WORD_TIME_HTML = """
<html><body>
  <p>Регистрация участников будет открыта до 23 часов 59 минут 29.03.2027 года.</p>
</body></html>
"""


def make_parser() -> RussialoppetParser:
    return RussialoppetParser(
        SourceConfig(
            name="Russialoppet",
            base_url="https://russialoppet.ru",
            listing_urls=["https://russialoppet.ru/events/2027/"],
            parser_type="russialoppet",
            selectors=SourceFieldMap(
                item="article.event-row",
                title="a.event-name",
                link="a.event-name",
                date="time.event-date",
            ),
        )
    )


class RussialoppetCalendarTest(unittest.TestCase):
    def test_parses_current_calendar_markup(self) -> None:
        events = make_parser().parse(
            CALENDAR_HTML, "https://russialoppet.ru/events/2027/"
        )

        self.assertEqual(len(events), 2)
        first = events[0]
        self.assertEqual(first.title, "Экопарк-Алмаз-Ski")
        self.assertEqual(
            first.source_url,
            "https://russialoppet.ru/events/ecopark-ski2027.html",
        )
        self.assertEqual(first.date_text, "23.01.2027")
        self.assertEqual(first.starts_at, "2027-01-23T00:00:00")
        self.assertEqual(first.region, "Рязанская обл.")
        self.assertEqual(first.city, "Рязань")
        self.assertEqual(first.distance_summary, "50 км • 25 км")
        self.assertTrue(first.id.startswith("russialoppet-"))

    def test_separates_city_from_venue(self) -> None:
        events = make_parser().parse(
            CALENDAR_HTML, "https://russialoppet.ru/events/2027/"
        )

        second = events[1]
        self.assertEqual(second.city, "Москва")
        self.assertEqual(second.venue, "Лужники БСА")
        self.assertEqual(second.starts_at, "2027-02-21T00:00:00")
        self.assertIsNone(second.distance_summary)

    def test_parses_legacy_markup_as_fallback(self) -> None:
        events = make_parser().parse(
            LEGACY_HTML, "https://russialoppet.ru/events/2027/"
        )

        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.title, "Старый старт")
        self.assertEqual(event.date_text, "05.02.2027")
        self.assertEqual(event.starts_at, "2027-02-05T00:00:00")
        self.assertEqual(event.federal_district, "ЦФО")
        self.assertEqual(event.region, "Московская обл.")
        self.assertEqual(event.city, "Дмитров")


class RussialoppetRegistrationTest(unittest.TestCase):
    def test_reads_open_registration_and_deadline_from_detail_page(self) -> None:
        status, deadline = make_parser()._extract_registration_from_page(
            BeautifulSoup(DETAIL_HTML, "html.parser")
        )

        self.assertEqual(status, "open")
        self.assertEqual(deadline, "до 03.02.2027")

    def test_reads_deadline_when_time_precedes_the_date(self) -> None:
        status, deadline = make_parser()._extract_registration_from_page(
            BeautifulSoup(DETAIL_WITH_TIME_HTML, "html.parser")
        )

        self.assertEqual(status, "open")
        self.assertEqual(deadline, "до 12.02.2027")

    def test_reads_deadline_with_dotted_time(self) -> None:
        status, deadline = make_parser()._extract_registration_from_page(
            BeautifulSoup(DETAIL_WITH_DOTTED_TIME_HTML, "html.parser")
        )

        self.assertEqual(status, "open")
        self.assertEqual(deadline, "до 29.03.2027")

    def test_reads_deadline_with_time_in_words(self) -> None:
        status, deadline = make_parser()._extract_registration_from_page(
            BeautifulSoup(DETAIL_WITH_WORD_TIME_HTML, "html.parser")
        )

        self.assertEqual(status, "open")
        self.assertEqual(deadline, "до 29.03.2027")


if __name__ == "__main__":
    unittest.main()
