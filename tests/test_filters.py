from unittest.mock import MagicMock, patch

import pytest
from datetime import datetime

@pytest.fixture(scope='module', autouse=True)
def _patch_modules():
    with patch.dict('sys.modules', {
        'resonite_communities.utils.config': MagicMock(),
        'resonite_communities.utils.db': MagicMock(),
    }):
        yield

@pytest.fixture(scope='module')
def format_datetime(_patch_modules):
    from resonite_communities.clients.web.utils.filters import format_datetime
    return format_datetime

class TestFormatDatetime:

    def test_datetime_includes_year(self, format_datetime):
        value = datetime(2027, 1, 3, 22, 0)
        result = format_datetime(value)
        assert isinstance(result, str)
        assert "2027" in result

    def test_datetime_default_format(self, format_datetime):
        value = datetime(2027, 1, 3, 22, 0)
        result = format_datetime(value)
        assert result == "03 Jan 2027 10:00 PM"

    def test_datetime_end_of_year_keeps_year(self, format_datetime):
        value = datetime(2026, 12, 31, 23, 59)
        result = format_datetime(value)
        assert "2026" in result

    def test_datetime_start_of_year_keeps_year(self, format_datetime):
        value = datetime(2027, 1, 1, 0, 0)
        result = format_datetime(value)
        assert "2027" in result

    def test_iso_string_include_year(self, format_datetime):
        value = "2027-01-03T22:00:00Z"
        result = format_datetime(value)
        assert isinstance(result, str)
        assert "2027" in result

    def test_iso_string_past_year_is_not_current_year(self, format_datetime):
        value = "2024-06-15T12:00:00Z"
        result = format_datetime(value)
        assert "2024" in result
        assert str(datetime.now().year) not in result

    def test_custom_format_is_used(self, format_datetime):
        value = datetime(2027, 1, 3, 22, 0)
        result = format_datetime(value, format="%Y-%m-%d")
        assert result == "2027-01-03"

    def test_none_input_returns_empty_string(self, format_datetime):
        result = format_datetime(None)
        assert isinstance(result, str)
        assert result == ""

    def test_empty_string_returns_empty_string(self, format_datetime):
        result = format_datetime("")
        assert isinstance(result, str)
        assert result == ""

    def test_unparseable_string_is_returned_unchanged(self, format_datetime):
        assert format_datetime("not a date") == "not a date"


@pytest.fixture(scope='module')
def parse_description(_patch_modules):
    from resonite_communities.clients.web.utils.filters import parse_description
    return parse_description

class TestParseDescription:

    def test_none_inpuyt_returns_empty_string(self, parse_description):
        assert parse_description(None) == ""