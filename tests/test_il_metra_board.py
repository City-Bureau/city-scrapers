from datetime import datetime
from os.path import dirname, join

import pytest
from city_scrapers_core.constants import (
    ADVISORY_COMMITTEE,
    BOARD,
    COMMITTEE,
    NOT_CLASSIFIED,
    PASSED,
    TENTATIVE,
)
from city_scrapers_core.utils import file_response
from freezegun import freeze_time
from scrapy.http import HtmlResponse
from scrapy.settings import Settings

from city_scrapers.spiders.il_metra_board import IlMetraBoardSpider

test_response = file_response(
    join(dirname(__file__), "files", "il_metra_board.html"),
    url="https://metrarr.granicus.com/ViewPublisher.php?view_id=5",
)
spider = IlMetraBoardSpider()
spider.settings = Settings(values={"CITY_SCRAPERS_ARCHIVE": False})

freezer = freeze_time("2026-12-10")
freezer.start()

parsed_items = [item for item in spider.parse(test_response)]

freezer.stop()


def test_count():
    assert len(parsed_items) == 27


def test_title():
    # Cells now start with a screen-reader-only <span class="visuallyHidden">
    # label, which must not end up in (or blank out) the title
    assert parsed_items[0]["title"] == (
        "Board Meetings: NIRCRC at 9:00 AM l CRD at 9:10 AM"
    )
    assert parsed_items[2]["title"] == (
        "Metra Board, Committee on Finance and Budget Meeting"
    )


def test_classification():
    assert parsed_items[0]["classification"] == BOARD
    assert parsed_items[1]["classification"] == NOT_CLASSIFIED
    assert parsed_items[2]["classification"] == COMMITTEE
    assert parsed_items[-1]["classification"] == ADVISORY_COMMITTEE
    crd = [item for item in parsed_items if item["title"] == "CRD Board Meeting"]
    assert crd and all(item["classification"] == BOARD for item in crd)


def test_start():
    assert parsed_items[0]["start"] == datetime(2026, 12, 16, 9, 0)
    assert parsed_items[2]["start"] == datetime(2026, 2, 19, 6, 30)


def test_location():
    assert parsed_items[0]["location"] == spider.location


def test_sources():
    assert (
        parsed_items[0]["source"]
        == "https://metrarr.granicus.com/ViewPublisher.php?view_id=5"
    )


def test_id():
    assert parsed_items[0]["id"] == (
        "il_metra_board/202612160900/x/"
        "board_meetings_nircrc_at_9_00_am_l_crd_at_9_10_am"
    )


def test_status():
    assert parsed_items[0]["status"] == TENTATIVE
    assert parsed_items[2]["status"] == PASSED


def test_links():
    assert parsed_items[0]["links"] == []
    assert parsed_items[2]["links"] == [
        {
            "href": (
                "https://metrarr.granicus.com/AgendaViewer.php"
                "?view_id=5&clip_id=1339"
            ),
            "title": "Agenda",
        },
        {
            "href": (
                "https://metrarr.granicus.com/MinutesViewer.php"
                "?view_id=5&clip_id=1339&doc_id="
                "15206034-246c-11f1-bb28-005056a89546"
            ),
            "title": "Minutes",
        },
        {
            "href": (
                "https://metrarr.granicus.com/MediaPlayer.php" "?view_id=5&clip_id=1339"
            ),
            "title": "Video",
        },
    ]


@pytest.mark.parametrize("item", parsed_items)
def test_description(item):
    assert item["description"] == ""


@pytest.mark.parametrize("item", parsed_items)
def test_all_day(item):
    assert item["all_day"] is False


@pytest.mark.parametrize("item", parsed_items)
def test_end(item):
    assert item["end"] is None


def test_skips_unparseable_date():
    # A row with an unparseable date is skipped, and later rows still parse
    body = """
    <table class="listingTable">
      <tr class="listingRow">
        <td headers="Name">Board Meeting</td>
        <td headers="Date Board"><span class="visuallyHidden">Date, </span>TBD</td>
      </tr>
      <tr class="listingRow">
        <td headers="Name">Board Meeting</td>
        <td headers="Date Board">
          <span class="visuallyHidden">Date, </span>Dec 16, 2026 - 09:00 AM
        </td>
      </tr>
    </table>
    """
    response = HtmlResponse(
        url="https://metrarr.granicus.com/ViewPublisher.php?view_id=5",
        body=body,
        encoding="utf-8",
    )
    with freeze_time("2026-12-10"):
        items = list(spider.parse(response))
    assert [item["start"] for item in items] == [datetime(2026, 12, 16, 9, 0)]
