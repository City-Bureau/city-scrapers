import re
from datetime import datetime

from city_scrapers_core.constants import BOARD
from city_scrapers_core.items import Meeting
from city_scrapers_core.spiders import CityScrapersSpider


class ChiResidentialInvestmentFundSpider(CityScrapersSpider):
    name = "chi_residential_investment_fund"
    agency = "Chicago Residential Investment Fund (RIF)"
    timezone = "America/Chicago"
    start_urls = [
        # Upcoming meetings
        "https://www.chicagorif.com/copy-of-about",
        # Previous meetings
        "https://www.chicagorif.com/copy-of-board-meetings",
    ]

    def parse(self, response):
        items = self._parse_items(response)
        if not items:
            self.logger.warning("No meetings found on %s", response.url)
        for item in items:
            meeting = Meeting(
                title="Board Meeting",
                description="",
                classification=BOARD,
                start=item["start"],
                end=None,
                all_day=False,
                time_notes="Time is not listed, check the agenda",
                location=self._parse_location(item["address"]),
                links=item["links"],
                source=response.url,
            )
            meeting["status"] = self._get_status(meeting, text=item["text"])
            meeting["id"] = self._get_id(meeting)
            yield meeting

    def _parse_items(self, response):
        """
        Each meeting starts with a paragraph holding only its date. The address, links
        and any cancellation notice are in the paragraphs after it.
        """
        items = []
        for block in response.css("div.wixui-rich-text"):
            # Reset for each block so text like the footer address isn't picked up
            item = None
            for paragraph in block.css("p"):
                text = self._clean_text(" ".join(paragraph.css("::text").getall()))
                if not text:
                    continue
                start = self._parse_start(text)
                if start:
                    item = {"start": start, "address": "", "links": [], "text": ""}
                    items.append(item)
                elif item:
                    if text[0].isdigit():
                        item["address"] = text
                    else:
                        item["text"] = f"{item['text']} {text}".strip()
                    item["links"].extend(self._parse_links(paragraph, response))
        return items

    def _parse_links(self, paragraph, response):
        links = []
        for link in paragraph.css("a[href]"):
            title = self._clean_text(" ".join(link.css("::text").getall()))
            if title:
                links.append(
                    {"href": response.urljoin(link.attrib["href"]), "title": title}
                )
        return links

    def _parse_location(self, address):
        """The upcoming meetings page doesn't list a location"""
        if not address:
            return {"name": "TBD", "address": ""}
        return {
            "name": "City Hall" if "121 N. LaSalle" in address else "",
            "address": f"{address}, Chicago, IL",
        }

    def _parse_start(self, text):
        """Parse meeting date text into a naive datetime object."""
        for fmt in ("%B %d, %Y", "%b %d, %Y"):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None

    def _clean_text(self, text):
        """Normalize text by removing invisible characters and collapsing whitespace."""
        return re.sub(r"\s+", " ", text.replace("\u200b", "")).strip()
