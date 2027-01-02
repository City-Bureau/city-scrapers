import re
from datetime import datetime

from city_scrapers_core.constants import BOARD
from city_scrapers_core.items import Meeting
from city_scrapers_core.spiders import CityScrapersSpider


class IlBoardOfExaminersSpider(CityScrapersSpider):
    name = "il_board_of_examiners"
    agency = "Illinois Board of Examiners"
    timezone = "America/Chicago"
    start_urls = ["https://www.ilboe.org/board-information/board-meetings/"]

    def parse(self, response):
        """
        `parse` should always `yield` Meeting items.

        Change the `_parse_title`, `_parse_start`, etc methods to fit your scraping
        needs.
        """
        last_year = datetime.today().replace(year=datetime.today().year - 1)
        for item in response.css(".minutes"):
            start = self._parse_start(item)
            if not start:
                continue
            if start < last_year and not self.settings.getbool("CITY_SCRAPERS_ARCHIVE"):
                continue
            meeting = Meeting(
                title="Illinois Board of Examiners",
                description=self._parse_description(item),
                classification=self._parse_classification(item),
                start=start,
                end=None,
                all_day=False,
                time_notes="",
                location=self._parse_location(item),
                links=self._parse_links(item),
                source=response.url,
            )

            meeting["status"] = self._get_status(meeting)
            meeting["id"] = self._get_id(meeting)

            yield meeting

    def _parse_description(self, item):
        """Parse or generate meeting description."""
        return ""

    def _parse_classification(self, item):
        """Parse or generate classification from allowed options."""
        return BOARD

    def _parse_start(self, item):
        """Parse start datetime as a naive datetime object."""
        raw_date = (item.css(".minuteDate::text").get() or "").strip()
        time_str = (item.css(".minuteTime::text").get() or "").strip()
        if not raw_date or not time_str:
            return None
        date_str = re.sub(r"(?<=\d)[a-z]+", "", raw_date)
        return datetime.strptime(date_str + ":" + time_str, "%B %d, %Y:%I:%M %p")

    def _parse_end(self, item):
        """Parse end datetime as a naive datetime object. Added by pipeline if None"""
        return None

    def _parse_time_notes(self, item):
        """Parse any additional notes on the timing of the meeting"""
        return ""

    def _parse_all_day(self, item):
        """Parse or generate all-day status. Defaults to False."""
        return False

    def _parse_location(self, item):
        """Parse or generate location."""
        addr_list = item.css(".minuteLocation p::text").extract()
        addr_str = " ".join(addr_list).strip()
        lines = [
            self.remove_special_chars(line.strip())
            for line in addr_list
            if line.strip()
        ]
        [name, address] = ["", ""]
        if lines:
            if addr_str[0].isdigit():
                name = ""
                address = re.sub(r"\s(?=,)", "", self.remove_special_chars(addr_str))
            elif "virtual" in addr_str.lower() or "zoom" in addr_str.lower():
                return {"name": "Virtual meeting via Zoom", "address": ""}
            elif len(lines) == 1:
                return {"name": "See meeting details", "address": ""}
            else:
                name = lines[0]
                address = ", ".join(lines[1:])
        return {
            "name": name,
            "address": address,
        }

    def _parse_links(self, item):
        """Parse or generate links."""
        agenda_link = item.css(".minuteAgenda").css("a::attr(href)").get()
        mom_link = item.css(".minuteMinutes").css("a::attr(href)").get()
        links = []
        if agenda_link:
            links.append({"href": agenda_link, "title": "Agenda"})
        if mom_link:
            links.append({"href": mom_link, "title": "Minutes"})
        return links

    def _parse_source(self, response):
        """Parse or generate source."""
        return response.url

    def remove_special_chars(self, string_val):
        """Remove all special chars from string"""
        return re.sub(r"\s+", " ", string_val.replace("\n", ", ")).strip()
