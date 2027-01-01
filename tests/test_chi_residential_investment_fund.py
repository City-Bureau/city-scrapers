from datetime import datetime
from os.path import dirname, join

import pytest
from city_scrapers_core.constants import BOARD, CANCELLED, PASSED, TENTATIVE
from city_scrapers_core.utils import file_response
from freezegun import freeze_time

from city_scrapers.spiders.chi_residential_investment_fund import (
    ChiResidentialInvestmentFundSpider,
)

UPCOMING_URL = "https://www.chicagorif.com/copy-of-about"
PREVIOUS_URL = "https://www.chicagorif.com/copy-of-board-meetings"


def parse_file(name, url):
    response = file_response(join(dirname(__file__), "files", name), url=url)
    with freeze_time("2026-12-30"):
        return list(ChiResidentialInvestmentFundSpider().parse(response))


@pytest.fixture(scope="module")
def upcoming():
    return parse_file("chi_residential_investment_fund_upcoming.html", UPCOMING_URL)


@pytest.fixture(scope="module")
def previous():
    return parse_file("chi_residential_investment_fund_previous.html", PREVIOUS_URL)


def test_upcoming_start(upcoming):
    assert [item["start"] for item in upcoming] == [
        datetime(2026, 12, 8),
        datetime(2027, 1, 12),
        datetime(2027, 2, 9),
        datetime(2027, 3, 16),
        datetime(2027, 4, 13),
        datetime(2027, 5, 11),
        datetime(2027, 6, 8),
        datetime(2027, 7, 13),
        datetime(2027, 8, 10),
        datetime(2027, 9, 14),
        datetime(2027, 10, 19),
        datetime(2027, 11, 9),
        datetime(2027, 12, 14),
    ]


def test_previous_count(previous):
    assert len(previous) == 15


def test_no_duplicate_ids(upcoming, previous):
    ids = [item["id"] for item in upcoming + previous]
    assert len(ids) == len(set(ids))


def test_status(upcoming, previous):
    assert upcoming[0]["status"] == CANCELLED
    assert {item["status"] for item in upcoming[1:]} == {TENTATIVE}
    cancelled = [item["start"] for item in previous if item["status"] == CANCELLED]
    assert cancelled == [datetime(2026, 7, 14)]
    assert previous[0]["status"] == PASSED


def test_location(upcoming, previous):
    for item in upcoming:
        assert item["location"] == {"name": "TBD", "address": ""}
    assert previous[0]["location"] == {
        "name": "City Hall",
        "address": "121 N. LaSalle St., Room 1003-A, Chicago, IL",
    }
    assert previous[10]["start"] == datetime(2026, 11, 10)
    assert previous[10]["location"] == {
        "name": "",
        "address": "140 S. Dearborn St., Ste. 1400, Chicago, IL",
    }


def test_links(upcoming, previous):
    assert previous[0]["links"] == [
        {
            "href": "https://www.chicagorif.com/_files/ugd/"
            "b6ef1a_c1fa809c87b649309a93a5ae8d3f25be.pdf",
            "title": "Agenda",
        },
        {
            "href": "https://www.chicagorif.com/_files/ugd/"
            "b6ef1a_169be7ab4a834cbeb759bf7caae37136.pdf",
            "title": "Minutes",
        },
    ]
    assert upcoming[1]["links"] == []


def test_link_without_href_is_skipped(previous):
    assert previous[4]["start"] == datetime(2026, 5, 12)
    assert [link["title"] for link in previous[4]["links"]] == ["Agenda", "Minutes"]


def test_id(upcoming):
    assert (
        upcoming[1]["id"]
        == "chi_residential_investment_fund/202701120000/x/board_meeting"
    )


def test_source(upcoming, previous):
    assert upcoming[0]["source"] == UPCOMING_URL
    assert previous[0]["source"] == PREVIOUS_URL


def test_shared_fields(upcoming, previous):
    for item in upcoming + previous:
        assert item["title"] == "Board Meeting"
        assert item["description"] == ""
        assert item["classification"] == BOARD
        assert item["end"] is None
        assert item["all_day"] is False
        assert item["time_notes"] == "Time is not listed, check the agenda"
