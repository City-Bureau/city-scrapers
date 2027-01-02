from datetime import datetime
from os.path import dirname, join

from city_scrapers_core.constants import BOARD
from city_scrapers_core.utils import file_response
from freezegun import freeze_time
from scrapy.http import HtmlResponse
from scrapy.settings import Settings

from city_scrapers.spiders.il_board_of_examiners import IlBoardOfExaminersSpider

test_response = file_response(
    join(dirname(__file__), "files", "il_board_of_examiners.html"),
    url="https://www.ilboe.org/board-information/board-meetings/",
)
spider = IlBoardOfExaminersSpider()
spider.settings = Settings(values={"CITY_SCRAPERS_ARCHIVE": False})

freezer = freeze_time("2019-09-13")
freezer.start()

parsed_items = [item for item in spider.parse(test_response)]

freezer.stop()


def test_count():
    assert len(parsed_items) == 4


def test_title():
    assert parsed_items[0]["title"] == "Illinois Board of Examiners"


def test_start():
    assert parsed_items[0]["start"] == datetime(2019, 7, 24, 10, 0)


def test_end():
    assert parsed_items[0]["end"] is None


def test_time_notes():
    assert parsed_items[0]["time_notes"] == ""


def test_id():
    assert (
        parsed_items[0]["id"]
        == "il_board_of_examiners/201907241000/x/illinois_board_of_examiners"
    )


def test_status():
    assert parsed_items[0]["status"] == "passed"


def test_location():
    assert parsed_items[0]["location"] == {
        "name": "",
        "address": "1120 E. Diehl Road, Suite 165, Naperville, IL 60563",
    }


def test_source():
    assert (
        parsed_items[0]["source"]
        == "https://www.ilboe.org/board-information/board-meetings/"
    )


def test_links():
    assert parsed_items[0]["links"] == [
        {
            "href": "https://www.ilboe.org/wp-content/uploads/2019/07/July-24-2019-Agenda.pdf",  # noqa
            "title": "Agenda",
        }
    ]


def test_classification():
    assert parsed_items[0]["classification"] == BOARD


def test_all_day():
    assert parsed_items[0]["all_day"] is False


def test_location_multi_paragraph_without_newlines():
    html = """
    <div class="minutes">
      <div class="minuteDate">October 22nd, 2026</div>
      <div class="minuteTime">3:00 PM</div>
      <div class="minuteLocation">
        <p>Location 1: 1120 E. Diehl Rd., Naperville, IL 60563</p>
        <p>Location 2: 1 University Circle, Macomb, IL 61455</p>
      </div>
    </div>
    <div class="minutes">
      <div class="minuteDate">March 20th, 2025</div>
      <div class="minuteTime">10:00 AM</div>
      <div class="minuteLocation">
        <p>DeBiase Board Room</p>
        <p>Barsema Alumni and Visitors Center</p>
        <p>231 N Annie Glidden Rd.</p>
        <p>DeKalb, IL 60115</p>
      </div>
    </div>
    <div class="minutes">
      <div class="minuteDate"></div>
      <div class="minuteTime"></div>
      <div class="minuteLocation"></div>
    </div>
    """
    resp = HtmlResponse(
        url="https://www.ilboe.org/board-information/board-meetings/",
        body=html.encode("utf-8"),
    )
    sp = IlBoardOfExaminersSpider()
    sp.settings = Settings(values={"CITY_SCRAPERS_ARCHIVE": True})
    items = list(sp.parse(resp))
    assert len(items) == 2
    assert items[0]["location"] == {
        "name": "Location 1: 1120 E. Diehl Rd., Naperville, IL 60563",
        "address": "Location 2: 1 University Circle, Macomb, IL 61455",
    }
    assert items[1]["location"] == {
        "name": "DeBiase Board Room",
        "address": (
            "Barsema Alumni and Visitors Center, "
            "231 N Annie Glidden Rd., DeKalb, IL 60115"
        ),
    }


def test_location_br_newlines_strip_leading_comma():
    html = """
    <div class="minutes">
      <div class="minuteDate">November 17th, 2026</div>
      <div class="minuteTime">10:00 AM</div>
      <div class="minuteLocation">
        <p>Location 1:<br>\nNIU - 1120 E. Diehl Rd., Naperville, IL 60563</p>
        <p>Location 2:<br>\nWIU - 1 University Cir., Macomb, IL 61455</p>
      </div>
    </div>
    """
    resp = HtmlResponse(
        url="https://www.ilboe.org/board-information/board-meetings/",
        body=html.encode("utf-8"),
    )
    sp = IlBoardOfExaminersSpider()
    sp.settings = Settings(values={"CITY_SCRAPERS_ARCHIVE": True})
    items = list(sp.parse(resp))
    assert len(items) == 1
    assert items[0]["location"] == {
        "name": "Location 1:",
        "address": (
            "NIU - 1120 E. Diehl Rd., Naperville, IL 60563, "
            "Location 2:, WIU - 1 University Cir., Macomb, IL 61455"
        ),
    }


def test_whitespace_date_skipped_and_missing_time_defaults_to_midnight():
    html = """
    <div class="minutes">
      <div class="minuteDate">   \n\t  </div>
      <div class="minuteTime">  </div>
      <div class="minuteLocation"><p>Room 100</p></div>
    </div>
    <div class="minutes">
      <div class="minuteDate">   </div>
      <div class="minuteTime">10:00 AM</div>
      <div class="minuteLocation"><p>Room 100</p></div>
    </div>
    <div class="minutes">
      <div class="minuteDate">October 22nd, 2026</div>
      <div class="minuteTime"> \n </div>
      <div class="minuteLocation"><p>Room 100</p></div>
    </div>
    """
    resp = HtmlResponse(
        url="https://www.ilboe.org/board-information/board-meetings/",
        body=html.encode("utf-8"),
    )
    sp = IlBoardOfExaminersSpider()
    sp.settings = Settings(values={"CITY_SCRAPERS_ARCHIVE": True})
    items = list(sp.parse(resp))
    assert len(items) == 1
    assert items[0]["start"] == datetime(2026, 10, 22, 0, 0)
