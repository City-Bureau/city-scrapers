from datetime import datetime
from os.path import dirname, join

import pytest
from city_scrapers_core.constants import BOARD, COMMITTEE, PASSED, TENTATIVE
from city_scrapers_core.items import Meeting
from city_scrapers_core.utils import file_response
from freezegun import freeze_time

from city_scrapers.spiders.il_regional_transit import IlRegionalTransitSpider

past_response = file_response(
    join(dirname(__file__), "files", "il_regional_transit_past.html"),
    url="https://nita.illinois.gov/about-nita/boards-and-committees/meeting-materials?year=2026",  # noqa
)


@pytest.fixture
def spider():
    return IlRegionalTransitSpider()


@pytest.fixture
def parsed_items(spider):
    with freeze_time("2026-12-08"):
        return [item for item in spider.parse(past_response)]


def test_title(parsed_items):
    assert parsed_items[0]["title"] == "Safety Committee"


def test_description(parsed_items):
    assert parsed_items[0]["description"] == ""


def test_start(parsed_items):
    assert parsed_items[0]["start"] == datetime(2026, 12, 2, 0, 0)


def test_board_meeting_start(parsed_items):
    board_meeting = next(
        item for item in parsed_items if item["title"] == "Board Meeting"
    )
    assert board_meeting["start"] == datetime(2026, 11, 12, 9, 0)


def test_end_time(parsed_items):
    assert parsed_items[0]["end"] is None


def test_time_notes(parsed_items):
    assert (
        parsed_items[0]["time_notes"]
        == "Check the source page to confirm details on meeting time and location."
    )


def test_id(parsed_items):
    assert (
        parsed_items[0]["id"] == "il_regional_transit/202612020000/x/safety_committee"
    )


def test_status(parsed_items):
    assert parsed_items[0]["status"] == PASSED


def test_links(parsed_items):
    assert parsed_items[0]["links"] == [
        {
            "href": "https://nita.illinois.gov/uploads/files/meeting-materials/Safety-Committee/12.02.26-Meeting/120226-Safety-Agenda.pdf",  # noqa
            "title": "Agenda",
        },
        {
            "href": "https://www.youtube.com/live/vv43wH8F8-o",
            "title": "Watch",
        },
        {
            "href": "https://nita.illinois.gov/uploads/files/meeting-materials/Safety-Committee/12.02.26-Meeting/NITA-Safety-12-02-26-Slide-Deck.pdf",  # noqa
            "title": "Slides",
        },
    ]


def test_classification(parsed_items):
    assert parsed_items[0]["classification"] == COMMITTEE


def test_all_day(parsed_items):
    assert parsed_items[0]["all_day"] is False


def test_location(parsed_items):
    assert parsed_items[0]["location"] == {
        "name": "RTA Headquarters",
        "address": "175 W. Jackson Blvd., Chicago, IL 60604",
    }


def test_sources(parsed_items):
    assert (
        parsed_items[0]["source"]
        == "https://nita.illinois.gov/about-nita/boards-and-committees/meeting-materials"  # noqa
    )


# Upcoming meetings

upcoming_response = file_response(
    join(dirname(__file__), "files", "il_regional_transit_upcoming.html"),
    url="https://nita.illinois.gov/about-nita/boards-and-committees/meeting-materials",  # noqa
)


@pytest.fixture
def upcoming_items(spider):
    with freeze_time("2026-12-08"):
        return [
            item
            for item in spider._get_all_meetings(upcoming_response)
            if isinstance(item, Meeting)
        ]


def test_upcoming_count(upcoming_items):
    assert len(upcoming_items) == 1


def test_upcoming_title(upcoming_items):
    assert upcoming_items[0]["title"] == "Board Meeting"


def test_upcoming_description(upcoming_items):
    assert upcoming_items[0]["description"] == ""


def test_upcoming_start(upcoming_items):
    assert upcoming_items[0]["start"] == datetime(2026, 12, 10, 9, 0)


def test_upcoming_end(upcoming_items):
    assert upcoming_items[0]["end"] is None


def test_upcoming_time_notes(upcoming_items):
    assert (
        upcoming_items[0]["time_notes"]
        == "Check the source page to confirm details on meeting time and location."
    )


def test_upcoming_id(upcoming_items):
    assert upcoming_items[0]["id"] == "il_regional_transit/202612100900/x/board_meeting"


def test_upcoming_status(upcoming_items):
    assert upcoming_items[0]["status"] == TENTATIVE


def test_upcoming_location(upcoming_items):
    assert upcoming_items[0]["location"] == {
        "name": "Board Room, 16th Floor",
        "address": "175 W. Jackson Blvd., Chicago, IL 60604",
    }


def test_upcoming_source(upcoming_items):
    assert (
        upcoming_items[0]["source"]
        == "https://nita.illinois.gov/about-nita/boards-and-committees/meeting-materials"  # noqa
    )


def test_upcoming_links(upcoming_items):
    assert upcoming_items[0]["links"] == [
        {
            "href": "https://nita.illinois.gov/uploads/files/meeting-materials/Board-Meetings/2026/December/1a_121026_Agenda.pdf",  # noqa
            "title": "Agenda",
        },
        {
            "href": "https://www.youtube.com/watch?v=rO9Fceto4Lk",
            "title": "Watch",
        },
    ]


def test_upcoming_classification(upcoming_items):
    assert upcoming_items[0]["classification"] == BOARD


def test_upcoming_all_day(upcoming_items):
    assert upcoming_items[0]["all_day"] is False
