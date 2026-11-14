"""Unit tests for the my.tsi.lv schedule HTML parser."""

from datetime import date

from src.diff import filter_entries_for_date
from src.portal import PortalClient


SAMPLE_HTML = """
<div class="table-wrapper wide-screen">
  <table class="table table-bordered table-condensed montbl">
    <tbody>
      <tr>
        <td id="2026-10-31">
          <div>31</div>
          <div style="color:#4B0082;font-size:85%">
            <div>10:30</div>
            <div> : Iev.spec. un dig. (II)</div>
          </div>
          <div style="color:red;font-size:85%">
            <div>12:30</div>
            <div> : Programming (canceled)</div>
          </div>
        </td>
        <td id="2026-11-14">
          <div>14</div>
          <div style="color:#4B0082;font-size:85%">
            <div>10:30</div>
            <div> : Higher Mathematics (II)</div>
          </div>
          <div style="color:#4B0082;font-size:85%">
            <div>12:30</div>
            <div> : Programming (223)</div>
          </div>
        </td>
      </tr>
    </tbody>
  </table>
</div>
"""


def test_parse_my_tsi_schedule() -> None:
    client = PortalClient("https://my.tsi.lv", "user", "pass")
    entries = client._parse_schedule(SAMPLE_HTML)

    assert len(entries) == 4

    oct31 = filter_entries_for_date(entries, date(2026, 10, 31))
    assert len(oct31) == 2
    assert oct31[0].subject == "Iev.spec. un dig."
    assert oct31[0].room == "II"
    assert oct31[0].notes == ""

    assert oct31[1].subject == "Programming"
    assert oct31[1].room == ""
    assert oct31[1].notes == "canceled"

    nov14 = filter_entries_for_date(entries, date(2026, 11, 14))
    assert len(nov14) == 2
    assert nov14[0].time == "10:30"
    assert nov14[0].subject == "Higher Mathematics"
    assert nov14[0].room == "II"
    assert nov14[1].time == "12:30"
    assert nov14[1].subject == "Programming"
    assert nov14[1].room == "223"
