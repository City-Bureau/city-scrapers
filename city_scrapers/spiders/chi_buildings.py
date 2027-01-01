import json
import re
from datetime import datetime, timedelta

import pytz
import scrapy
from city_scrapers_core.constants import BOARD, COMMITTEE, NOT_CLASSIFIED
from city_scrapers_core.items import Meeting
from city_scrapers_core.spiders import CityScrapersSpider
from icalendar import Calendar


class ChiBuildingsSpider(CityScrapersSpider):
    name = "chi_buildings"
    agency = "Public Building Commission of Chicago"
    timezone = "America/Chicago"
    # Event Organiser's iCal feed, limited to the meeting categories. The
    # admin-ajax.php calendar endpoint this spider used to read now 301s to a
    # URL without its query string (and then 400s) for every request.
    meeting_categories = {
        "Administrative Operations Committee Meeting": "admin-opp-committee-meeting",
        "Audit Committee Meeting": "audit-committee",
        "Board Meeting": "board-meeting",
    }
    start_urls = [
        "https://pbcchicago.com/?feed=eo-events&event-category="
        + ",".join(meeting_categories.values())
    ]
    custom_settings = {"ROBOTSTXT_OBEY": False}
    # Same window the calendar request used to cover
    lookback_days = 60
    lookahead_days = 60

    def parse(self, response):
        """
        Parse meetings from the iCal feed, then request each event page for its
        location and documents.
        """
        # Compare calendar days, like the old request's date-only bounds, so the
        # whole first and last day of the window count
        today = datetime.now().date()
        min_date = today - timedelta(days=self.lookback_days)
        max_date = today + timedelta(days=self.lookahead_days)

        cal = Calendar.from_ical(response.text)
        for event in cal.walk("VEVENT"):
            category = self._parse_category(event)
            if category is None:
                continue
            start = self._parse_dt(event.decoded("DTSTART"))
            if start is None or not (min_date <= start.date() <= max_date):
                continue
            end = self._parse_dt(event.decoded("DTEND")) if "DTEND" in event else None
            if end is not None and (end <= start or end.date() != start.date()):
                end = None
            summary = re.sub(r"\s+", " ", str(event.get("SUMMARY", ""))).strip()
            source = str(event.get("URL", "")).strip() or response.url

            meeting = Meeting(
                title=self._parse_title(summary),
                description="",
                classification=self._parse_classification(category),
                start=start,
                end=end,
                time_notes="",
                all_day=False,
                source=source,
            )
            meeting["status"] = self._get_status(meeting, text=summary)
            meeting["id"] = self._get_id(meeting)

            # Request each relevant event page, including current data in meta attr
            req = scrapy.Request(source, callback=self._parse_event, dont_filter=True)
            req.meta["meeting"] = meeting
            req.meta["category"] = [category]
            yield req

    def _parse_category(self, event):
        """Return the category slug of the first meeting category on the event"""
        categories = event.get("CATEGORIES")
        if categories is None:
            return None
        if not isinstance(categories, list):
            categories = [categories]
        for cat_prop in categories:
            for cat in cat_prop.cats:
                slug = self.meeting_categories.get(str(cat).strip())
                if slug:
                    return slug
        return None

    def _parse_title(self, summary):
        """Drop the cancellation suffix so the title (and ID) stay stable"""
        return re.sub(r"\s*[-–]?\s*Cancell?ation Notice\s*$", "", summary).strip()

    def _parse_dt(self, value):
        """Convert an iCal date-time to a naive datetime in Chicago time.
        All-day (date-only) entries aren't meetings, so return None for them."""
        if not isinstance(value, datetime):
            return None
        if value.tzinfo is not None:
            value = value.astimezone(pytz.timezone(self.timezone)).replace(tzinfo=None)
        return value

    def _parse_event(self, response):
        """
        Parse event detail page if additional information
        """
        meeting = response.meta.get("meeting", {})
        category = response.meta.get("category", ["board-meeting"])
        board_meeting = category[0] in ["board-meeting", "admin-opp-committee-meeting"]
        meeting["location"] = self._parse_location(
            response, board_meeting=board_meeting
        )
        meeting["links"] = self._parse_links(response)
        return meeting

    def _parse_classification(self, meeting_type):
        """
        Parse or generate classification (e.g. town hall).
        """
        if "committee" in meeting_type:
            return COMMITTEE
        elif "board" in meeting_type:
            return BOARD
        return NOT_CLASSIFIED

    def _parse_location(self, item, board_meeting=False):
        """
        Parse or generate location. Url, latitutde and longitude are all
        optional and may be more trouble than they're worth to collect.
        """
        if board_meeting:
            return {
                "name": "Second Floor Board Room, Richard J. Daley Center",
                "address": "50 W. Washington Street Chicago, IL 60602",
            }
        if len(item.css(".eo-event-venue-map")) == 0:
            return {
                "name": "",
                "address": "",
            }

        event_script = item.css("script:not([src])")[-1].extract()
        event_search = re.search("var eventorganiser = (.*);", event_script)
        event_details = json.loads(event_search.group(1))
        location = event_details["map"][0]["locations"][0]
        split_tooltip = location["tooltipContent"].split("<br />")
        if "<strong>" in split_tooltip[0]:
            location_name = split_tooltip[0][8:-9]
        else:
            location_name = split_tooltip[0]

        return {
            "name": location_name,
            "address": split_tooltip[1],
        }

    def _parse_links(self, response):
        """Parse documents if available on previous board meeting pages"""
        links = []
        for doc_link in response.css(
            'a.vc_btn3-shape-rounded, .entry-content a[href*=".pdf"]'
        ):
            links.append(
                {
                    "href": doc_link.attrib["href"],
                    "title": doc_link.xpath("./text()").extract_first().strip(),
                }
            )
        return links
