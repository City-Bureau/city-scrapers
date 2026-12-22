from datetime import datetime
from os.path import dirname, join

import pytest
from city_scrapers_core.constants import BOARD, CANCELLED, COMMITTEE, PASSED, TENTATIVE
from city_scrapers_core.utils import file_response
from freezegun import freeze_time

from city_scrapers.spiders.chi_buildings import ChiBuildingsSpider

test_ics_response = file_response(
    join(dirname(__file__), "files", "chi_buildings.ics"),
    url=ChiBuildingsSpider.start_urls[0],
)
test_event_response = file_response(
    join(dirname(__file__), "files", "chi_buildings.html"),
    url="https://pbcchicago.com/events/event/pbc-board-meeting-83/",
)

spider = ChiBuildingsSpider()


@pytest.fixture(scope="module")
def requests():
    with freeze_time("2026-12-10"):
        return list(spider.parse(test_ics_response))


@pytest.fixture(scope="module")
def parsed_items(requests):
    return [req.meta["meeting"] for req in requests]


@pytest.fixture()
def parsed_event(requests):
    test_event_response.meta["meeting"] = requests[1].meta["meeting"].copy()
    test_event_response.meta["category"] = requests[1].meta["category"]
    return spider._parse_event(test_event_response)


def test_start_url():
    assert spider.start_urls == [
        "https://pbcchicago.com/?feed=eo-events&event-category="
        "admin-opp-committee-meeting,audit-committee,board-meeting"
    ]


def test_count(parsed_items):
    # Meetings from 60 days back to 60 days ahead of the frozen date
    assert len(parsed_items) == 7


def test_requests(requests):
    assert requests[0].url == (
        "https://pbcchicago.com/events/event/pbc-administrative-operations-committee-46/"  # noqa
    )
    assert (
        requests[1].url == "https://pbcchicago.com/events/event/pbc-board-meeting-83/"
    )


def test_title(parsed_items):
    assert parsed_items[0]["title"] == "PBC Administrative Operations Committee"
    assert parsed_items[1]["title"] == "PBC Board Meeting"
    # "Cancellation Notice" suffix is dropped from the title
    assert parsed_items[3]["title"] == "PBC Board Meeting"


def test_classification(parsed_items):
    assert parsed_items[0]["classification"] == COMMITTEE
    assert parsed_items[1]["classification"] == BOARD


def test_start(parsed_items):
    assert parsed_items[0]["start"] == datetime(2026, 11, 4, 13, 0)
    assert parsed_items[1]["start"] == datetime(2026, 11, 10, 14, 30)


def test_end(parsed_items):
    assert parsed_items[1]["end"] == datetime(2026, 11, 10, 15, 30)


def test_id(parsed_items):
    assert parsed_items[1]["id"] == "chi_buildings/202611101430/x/pbc_board_meeting"


def test_description(parsed_items):
    assert parsed_items[0]["description"] == ""


def test_status(parsed_items):
    assert parsed_items[1]["status"] == PASSED
    assert parsed_items[2]["status"] == CANCELLED
    assert parsed_items[3]["status"] == CANCELLED
    assert parsed_items[4]["status"] == TENTATIVE


def test_source(parsed_items):
    assert parsed_items[1]["source"] == (
        "https://pbcchicago.com/events/event/pbc-board-meeting-83/"
    )


def test_location(parsed_event):
    assert parsed_event["location"] == {
        "name": "Second Floor Board Room, Richard J. Daley Center",
        "address": "50 W. Washington Street Chicago, IL 60602",
    }


def test_links(parsed_event):
    assert parsed_event["links"] == [
        {
            "title": "Agenda",
            "href": "https://pbcchicago.com/wp-content/uploads/2026/11/MA_PBC_MPW_genl20261110.pdf",  # noqa
        },
        {
            "title": "Presentation",
            "href": "https://pbcchicago.com/wp-content/uploads/2026/11/PPT_PBC_BDP_FINALBoardPres_-20261105.web_.pdf",  # noqa
        },
        {
            "title": "Summary",
            "href": "https://pbcchicago.com/wp-content/uploads/2026/11/summary-combined.pdf",  # noqa
        },
        {
            "title": "View here",
            "href": "https://pbcchicago.com/wp-content/uploads/2026/11/A4a.-RP_PBC_November2026ProposedAmendmentReportDRAFT_20261102.pdf",  # noqa
        },
    ]


def test_window_includes_whole_first_day():
    # 2026-11-04 is the first day of the 60-day lookback from 2027-01-03. Its 13:00
    # meeting is earlier in the day than the crawl, but is still in the window.
    with freeze_time("2027-01-03 14:00"):
        items = [req.meta["meeting"] for req in spider.parse(test_ics_response)]
    assert datetime(2026, 11, 4, 13, 0) in [item["start"] for item in items]
