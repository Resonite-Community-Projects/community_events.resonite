# Kind of events that will need to be test to be sure that everything works correctly

# - All-day: turns a date into midnight in UTC timezone (for me if the ics file don't precise any timezone then its UTC)

import asyncio
import sys
import requests
from uuid import uuid4
from unittest.mock import MagicMock, AsyncMock, patch
from easydict import EasyDict
from freezegun import freeze_time
from datetime import datetime, timezone

sys.modules['resonite_communities.utils.config'] = MagicMock()
sys.modules['resonite_communities.utils.db'] = MagicMock()

from resonite_communities.models.community import Community
from resonite_communities.models.signal import Event, EventStatus
from resonite_communities.signals.collectors.events.ics import ICSEventsCollector, CommunityPlatform
from resonite_communities.signals import SignalSchedulerType

def make_community(tags='', events_url='https://example.com'):
    return Community(
        created_at=datetime.now(timezone.utc),
        external_id='test-community',
        platform=CommunityPlatform.ICS,
        name='Test Community',
        monitored=False,
        tags=tags,
        config=EasyDict({'events_url': events_url}),
    )



# TODO: make a better one in some way this is temporary
ONE_OFF_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:one-off@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
SUMMARY:One-off party
DESCRIPTION:Come and party with us
LOCATION:The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club
END:VEVENT
END:VCALENDAR
"""

MISSING_UID_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
SUMMARY:No uid event
END:VEVENT
BEGIN:VEVENT
UID:with-uid@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261121T190000Z
DTEND:20261121T210000Z
SUMMARY:Has uid event
END:VEVENT
END:VCALENDAR
"""

NO_OPTIONAL_FIELDS_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:one-off@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
END:VEVENT
END:VCALENDAR
"""

LOCATION_IN_DESCRIPTION_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:one-off@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
SUMMARY:One-off party
DESCRIPTION:Come and party with us at The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club
END:VEVENT
END:VCALENDAR
"""

LOCATION_IN_BOTH_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:one-off@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
SUMMARY:One-off party
DESCRIPTION:Come and party with us at The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club
LOCATION:The Fluffy Club res-steam://fluffy-club-2 https://cloudx.azurewebsites.net/open/session/fluffy-club-2
END:VEVENT
END:VCALENDAR
"""

ALL_DAY_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:all-day@example.com
DTSTAMP:20261101T000000Z
DTSTART;VALUE=DATE:20261120
DTEND;VALUE=DATE:20261121
SUMMARY:All-day party
END:VEVENT
END:VCALENDAR
"""

LONG_DAILY_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:daily-long@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=DAILY;COUNT=60
SUMMARY:Long Daily meetup
END:VEVENT
END:VCALENDAR
"""

TWO_OPEN_ENDED_DAILY_SERIES_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:daily-long@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=DAILY
SUMMARY:Long Daily meetup
END:VEVENT
BEGIN:VEVENT
UID:daily-long-2@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T200000Z
DTEND:20261110T220000Z
RRULE:FREQ=DAILY
SUMMARY:Second long daily meetup
END:VEVENT
END:VCALENDAR
"""

DAILY_LIMITED_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:daily-limited@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=DAILY;UNTIL=20261201T190000Z
SUMMARY:Daily Limited meetup
END:VEVENT
END:VCALENDAR
"""

WEEKLY_WITH_EXCLUDED_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:weekly-excluded@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=WEEKLY;COUNT=3
SUMMARY:Weekly meetup with excluded
EXDATE:20261124T190000Z
END:VEVENT
END:VCALENDAR
"""

WEEKLY_WITH_MOVED_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:weekly@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=WEEKLY;COUNT=3
SUMMARY:Weekly meetup
END:VEVENT
BEGIN:VEVENT
UID:weekly@example.com
DTSTAMP:20261101T000000Z
RECURRENCE-ID:20261117T190000Z
DTSTART:20261117T200000Z
DTEND:20261117T220000Z
SUMMARY:Weekly meetup (moved)
END:VEVENT
END:VCALENDAR
"""

PARIS_TZ_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:paris@example.com
DTSTAMP:20261101T000000Z
DTSTART;TZID=Europe/Paris:20261120T200000
DTEND;TZID=Europe/Paris:20261120T220000
SUMMARY:Paris event
END:VEVENT
END:VCALENDAR
"""

WEEKLY_WITH_CANCELLED_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:weekly-cancelled@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RRULE:FREQ=WEEKLY;COUNT=3
SUMMARY:Weekly meetup with cancelled
END:VEVENT
BEGIN:VEVENT
UID:weekly-cancelled@example.com
DTSTAMP:20261101T000000Z
RECURRENCE-ID:20261117T190000Z
DTSTART:20261117T190000Z
DTEND:20261117T210000Z
SUMMARY:Weekly meetup with cancelled
STATUS:CANCELLED
END:VEVENT
END:VCALENDAR
"""

ALL_DAY_MOVED_TO_TIMED_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:allday-moved@example.com
DTSTAMP:20261101T000000Z
DTSTART;VALUE=DATE:20261110
DTEND;VALUE=DATE:20261111
RRULE:FREQ=WEEKLY;COUNT=3
SUMMARY:Weekly all-day
END:VEVENT
BEGIN:VEVENT
UID:allday-moved@example.com
DTSTAMP:20261101T000000Z
RECURRENCE-ID;VALUE=DATE:20261117
DTSTART:20261117T190000Z
DTEND:20261117T210000Z
SUMMARY:Weekly all-day (moved to timed)
END:VEVENT
END:VCALENDAR
"""

PAST_AND_FUTURE_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:past@example.com
DTSTAMP:20261001T000000Z
DTSTART:20261025T190000Z
DTEND:20261025T210000Z
SUMMARY:Past event
END:VEVENT
BEGIN:VEVENT
UID:future@example.com
DTSTAMP:20261001T000000Z
DTSTART:20261120T190000Z
DTEND:20261120T210000Z
SUMMARY:Future event
END:VEVENT
END:VCALENDAR
"""

ONGOING_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:ongoing@example.com
DTSTAMP:20261001T000000Z
DTSTART:20261031T230000Z
DTEND:20261101T020000Z
SUMMARY:Ongoing event
END:VEVENT
END:VCALENDAR
"""

RDATE_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:rdate@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261110T190000Z
DTEND:20261110T210000Z
RDATE:20261117T190000Z,20261201T190000Z
SUMMARY:Event with extra dates
END:VEVENT
END:VCALENDAR
"""

NEAR_AND_FAR_FUTURE_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:near@example.com
DTSTAMP:20261101T000000Z
DTSTART:20270601T190000Z
DTEND:20270601T210000Z
SUMMARY:Within the year
END:VEVENT
BEGIN:VEVENT
UID:far@example.com
DTSTAMP:20261101T000000Z
DTSTART:20271201T190000Z
DTEND:20271201T210000Z
SUMMARY:Beyond the year
END:VEVENT
END:VCALENDAR
"""

FLOATING_TIME_ICS = b"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//Test//Test//EN
BEGIN:VEVENT
UID:floating@example.com
DTSTAMP:20261101T000000Z
DTSTART:20261120T190000
DTEND:20261120T210000
SUMMARY:Floating time event
END:VEVENT
END:VCALENDAR
"""

@freeze_time("2026-11-01")
class TestICSEventsCollector:

    def test_one_off_event_is_stored_once(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-one-off@example.com"

    def test_one_off_event_all_fields_are_stored(self):
        community = make_community(
            tags="resonite,vrchat,private",
        )
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_args.kwargs['name'] == "One-off party"
        assert mock_upsert.call_args.kwargs['description'] == "Come and party with us"
        assert mock_upsert.call_args.kwargs['session_image'] == None
        assert mock_upsert.call_args.kwargs['location'] == "The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club"
        assert mock_upsert.call_args.kwargs['location_web_session_url'] == "https://cloudx.azurewebsites.net/open/session/fluffy-club"
        assert mock_upsert.call_args.kwargs['location_session_url'] == "res-steam://fluffy-club"
        assert mock_upsert.call_args.kwargs['start_time'] == datetime(2026, 11, 20, 19, tzinfo=timezone.utc)
        assert mock_upsert.call_args.kwargs['end_time'] == datetime(2026, 11, 20, 21, tzinfo=timezone.utc)
        assert mock_upsert.call_args.kwargs['community_id'] == community.id
        assert mock_upsert.call_args.kwargs['tags'] == "resonite,vrchat,private"
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-one-off@example.com"
        assert mock_upsert.call_args.kwargs['scheduler_type'] == SignalSchedulerType.APSCHEDULER.name
        assert mock_upsert.call_args.kwargs['status'] == EventStatus.READY
        assert mock_upsert.call_args.kwargs['created_at_external'] == None
        assert mock_upsert.call_args.kwargs['is_private'] == True
        assert mock_upsert.call_args.kwargs['is_resonite'] == True
        assert mock_upsert.call_args.kwargs['is_vrchat'] == True

    def test_one_off_event_optional_fields_are_stored_empty(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=NO_OPTIONAL_FIELDS_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_args.kwargs['name'] == ''
        assert mock_upsert.call_args.kwargs['description'] == ''
        assert mock_upsert.call_args.kwargs['location'] == ''
        assert mock_upsert.call_args.kwargs['location_web_session_url'] == ''
        assert mock_upsert.call_args.kwargs['location_session_url'] == ''

    def test_recurring_event_creates_one_event_per_occurrence(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=WEEKLY_WITH_MOVED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 3
        events = {call.kwargs['external_id']: call.kwargs for call in mock_upsert.call_args_list}
        assert set(events) == {
            f"{community.id}-weekly@example.com_20261110T190000Z",
            f"{community.id}-weekly@example.com_20261117T190000Z",
            f"{community.id}-weekly@example.com_20261124T190000Z",
        }

    def test_moved_occurrence_keeps_original_id_with_new_time(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=WEEKLY_WITH_MOVED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        events = {call.kwargs['external_id']: call.kwargs for call in mock_upsert.call_args_list}
        moved = events[f"{community.id}-weekly@example.com_20261117T190000Z"]
        assert moved['start_time'] == datetime(2026, 11, 17, 20, tzinfo=timezone.utc)
        assert moved['name'] == "Weekly meetup (moved)"

    def test_times_are_converted_to_utc(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=PARIS_TZ_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        event = mock_upsert.call_args.kwargs
        assert event['start_time'] == datetime(2026, 11, 20, 19, tzinfo=timezone.utc)
        assert event['start_time'].utcoffset().total_seconds() == 0

    def test_time_without_timezone_is_stored_as_utc(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=FLOATING_TIME_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['start_time'] == datetime(2026, 11, 20, 19, tzinfo=timezone.utc)
        assert mock_upsert.call_args.kwargs['end_time'] == datetime(2026, 11, 20, 21, tzinfo=timezone.utc)
        assert mock_upsert.call_args.kwargs['start_time'].utcoffset().total_seconds() == 0

    def test_recurring_event_without_end_is_capped_at_52(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=LONG_DAILY_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 52
        start_times = sorted(call.kwargs['start_time'] for call in mock_upsert.call_args_list)
        assert start_times[0] == datetime(2026, 11, 10, 19, tzinfo=timezone.utc)
        assert start_times[-1] == datetime(2026, 12, 31, 19, tzinfo=timezone.utc)

    def test_each_recurring_series_is_capped_at_52(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=TWO_OPEN_ENDED_DAILY_SERIES_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 104
        start_times = sorted(call.kwargs['start_time'] for call in mock_upsert.call_args_list)
        assert start_times[0] == datetime(2026, 11, 10, 19, tzinfo=timezone.utc)
        assert start_times[-1] == datetime(2026, 12, 31, 20, tzinfo=timezone.utc)

        events = [call.kwargs for call in mock_upsert.call_args_list]
        series_a = [e for e in events if 'daily-long@example.com' in e['external_id']]
        series_b = [e for e in events if 'daily-long-2@example.com' in e['external_id']]
        assert len(series_a) == 52
        assert len(series_b) == 52

    def test_recurring_event_stops_at_until_date(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=DAILY_LIMITED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 22
        start_times = sorted(call.kwargs['start_time'] for call in mock_upsert.call_args_list)
        assert start_times[0] == datetime(2026, 11, 10, 19, tzinfo=timezone.utc)
        assert start_times[-1] == datetime(2026, 12, 1, 19, tzinfo=timezone.utc)

    def test_rdate_creates_one_event_per_date(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=RDATE_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 3
        events = {call.kwargs['external_id']: call.kwargs for call in mock_upsert.call_args_list}
        assert set(events) == {
            f"{community.id}-rdate@example.com_20261110T190000Z",
            f"{community.id}-rdate@example.com_20261117T190000Z",
            f"{community.id}-rdate@example.com_20261201T190000Z",
        }

    def test_event_more_than_one_year_ahead_is_not_stored(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=NEAR_AND_FAR_FUTURE_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-near@example.com"

    def test_excluded_occurrence_is_not_stored(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=WEEKLY_WITH_EXCLUDED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 2
        start_times = sorted(call.kwargs['start_time'] for call in mock_upsert.call_args_list)
        assert start_times[0] == datetime(2026, 11, 10, 19, tzinfo=timezone.utc)
        assert start_times[-1] == datetime(2026, 11, 17, 19, tzinfo=timezone.utc)

    def test_all_day_event_is_stored_at_midnight_utc(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ALL_DAY_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        event = mock_upsert.call_args.kwargs
        assert event['start_time'] == datetime(2026, 11, 20, 0, 0, tzinfo=timezone.utc)
        assert event['end_time'] == datetime(2026, 11, 21, 0, 0, tzinfo=timezone.utc)

    def test_occurence_moved_from_all_day_to_timed_is_stored(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ALL_DAY_MOVED_TO_TIMED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        events = {call.kwargs['external_id']: call.kwargs for call in mock_upsert.call_args_list}
        moved = events[f"{community.id}-allday-moved@example.com_20261117"]
        assert moved['start_time'] == datetime(2026, 11, 17, 19, tzinfo=timezone.utc)
        assert moved['end_time'] == datetime(2026, 11, 17, 21, tzinfo=timezone.utc)
        assert moved['name'] == "Weekly all-day (moved to timed)"

    def test_session_link_is_extracted_from_description(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=LOCATION_IN_DESCRIPTION_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_args.kwargs['description'] == "Come and party with us at The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club"
        assert mock_upsert.call_args.kwargs['location'] == ''
        assert mock_upsert.call_args.kwargs['location_web_session_url'] == "https://cloudx.azurewebsites.net/open/session/fluffy-club"
        assert mock_upsert.call_args.kwargs['location_session_url'] == "res-steam://fluffy-club"

    def test_location_session_link_take_priority_over_description(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=LOCATION_IN_BOTH_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_args.kwargs['description'] == "Come and party with us at The Fluffy Club res-steam://fluffy-club https://cloudx.azurewebsites.net/open/session/fluffy-club"
        assert mock_upsert.call_args.kwargs['location'] == "The Fluffy Club res-steam://fluffy-club-2 https://cloudx.azurewebsites.net/open/session/fluffy-club-2"
        assert mock_upsert.call_args.kwargs['location_web_session_url'] == "https://cloudx.azurewebsites.net/open/session/fluffy-club-2"
        assert mock_upsert.call_args.kwargs['location_session_url'] == "res-steam://fluffy-club-2"

    def test_event_removed_from_feed_is_cancelled(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(side_effect=[
                [],
                [Event(external_id="42", status=EventStatus.READY, start_time=datetime(2026, 11, 15, 19, 0, tzinfo=timezone.utc))]
            ])),
            patch.object(Event, 'update', new=AsyncMock()) as mock_update,
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_update.call_count == 1
        assert mock_update.call_args.kwargs['status'] == EventStatus.CANCELED

    def test_occurrence_removed_from_feed_is_cancelled(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=WEEKLY_WITH_EXCLUDED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(side_effect=[
                [],
                [
                    Event(
                        external_id=f"{community.id}-weekly-excluded@example.com_20261110T190000Z",
                        status=EventStatus.READY,
                        start_time=datetime(2026, 11, 10, 19, 0, tzinfo=timezone.utc)
                    ),
                    Event(
                        external_id=f"{community.id}-weekly-excluded@example.com_20261117T190000Z",
                        status=EventStatus.READY,
                        start_time=datetime(2026, 11, 17, 19, 0, tzinfo=timezone.utc)
                    ),
                    Event(
                        external_id=f"{community.id}-weekly-excluded@example.com_20261124T190000Z",
                        status=EventStatus.READY,
                        start_time=datetime(2026, 11, 24, 19, 0, tzinfo=timezone.utc)
                    ),
                ]
            ])),
            patch.object(Event, 'update', new=AsyncMock()) as mock_update,
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 2
        assert mock_update.call_count == 1
        assert mock_update.call_args.kwargs['status'] == EventStatus.CANCELED
        assert mock_update.call_args.kwargs['filters'].right.value == f"{community.id}-weekly-excluded@example.com_20261124T190000Z"
        assert mock_update.call_args.kwargs['filters'].left.key == 'external_id'

    def test_cancelled_occurrence_is_stored_as_canceled_status(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=WEEKLY_WITH_CANCELLED_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 3
        events = {call.kwargs['external_id']:call.kwargs['status'] for call in mock_upsert.call_args_list}
        assert events[f"{community.id}-weekly-cancelled@example.com_20261110T190000Z"] == EventStatus.READY
        assert events[f"{community.id}-weekly-cancelled@example.com_20261117T190000Z"] == EventStatus.CANCELED
        assert events[f"{community.id}-weekly-cancelled@example.com_20261124T190000Z"] == EventStatus.READY

    def test_ended_event_is_marked_completed(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(side_effect=[
                [
                    Event(
                        external_id="42",
                        status=EventStatus.READY,
                        end_time=datetime(2026, 10, 25, 21, 0, tzinfo=timezone.utc),
                    )
                ],
                []
            ])),
            patch.object(Event, 'update', new=AsyncMock()) as mock_update,
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_update.call_count == 1
        assert mock_update.call_args.kwargs['status'] == EventStatus.COMPLETED
        assert mock_update.call_args.kwargs['filters'].right.value == "42"
        assert mock_update.call_args.kwargs['filters'].left.key == 'external_id'

    def test_feed_http_error_does_not_stop_other_communities(self):
        broken_community = make_community()
        working_community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[broken_community, working_community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', side_effect=[
                MagicMock(status_code=404),
                MagicMock(status_code=200, content=ONE_OFF_ICS),
            ]),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['community_id'] == working_community.id

    def test_invalid_feed_does_not_stop_other_communities(self):
        broken_community = make_community()
        working_community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[broken_community, working_community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', side_effect=[
                MagicMock(status_code=200, content=b"not an ics file"),
                MagicMock(status_code=200, content=ONE_OFF_ICS),
            ]),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['community_id'] == working_community.id

    def test_event_without_uid_is_skipped(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=MISSING_UID_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-with-uid@example.com"

    def test_community_without_events_url_is_skipped(self):
        no_url_community = make_community(events_url=None)
        working_community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[no_url_community, working_community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', side_effect=[
                MagicMock(status_code=200, content=ONE_OFF_ICS),
            ]) as mock_get,
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_get.call_count == 1
        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['community_id'] == working_community.id

    def test_webcal_url_is_fetched_over_https(self):
        community = make_community(events_url='webcal://example.com/feed.ics')
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)) as mock_get,
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_get.call_count == 1
        assert mock_get.call_args.args[0] == 'https://example.com/feed.ics'

    def test_https_url_is_fetched_unchanged(self):
        community = make_community(events_url='https://example.com/feed.ics')
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)) as mock_get,
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_get.call_count == 1
        assert mock_get.call_args.args[0] == 'https://example.com/feed.ics'


    def test_webcal_scheme_is_case_insensitive(self):
        community = make_community(events_url='WEBCAL://example.com/feed.ics')
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)) as mock_get,
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_get.call_count == 1
        assert mock_get.call_args.args[0] == 'https://example.com/feed.ics'


    def test_feed_request_has_timeout(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONE_OFF_ICS)) as mock_get,
            patch.object(Event, 'upsert', new=AsyncMock()),
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_get.call_count == 1
        assert mock_get.call_args.kwargs['timeout'] is not None

    def test_past_event_is_not_stored(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=PAST_AND_FUTURE_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-future@example.com"

    def test_ongoing_event_is_stored(self):
        community = make_community()
        with (
            patch.object(Community, 'find', new=AsyncMock(return_value=[community])),
            patch.object(Community, 'update', new=AsyncMock()),
            patch.object(requests, 'get', return_value=MagicMock(status_code=200, content=ONGOING_ICS)),
            patch.object(Event, 'upsert', new=AsyncMock()) as mock_upsert,
            patch.object(Event, 'find', new=AsyncMock(return_value=[])),
            patch.object(Event, 'update', new=AsyncMock()),
        ):
            collector = ICSEventsCollector(config=None, services=None, scheduler=None)
            asyncio.run(collector.collect())

        assert mock_upsert.call_count == 1
        assert mock_upsert.call_args.kwargs['external_id'] == f"{community.id}-ongoing@example.com"
        assert mock_upsert.call_args.kwargs['start_time'] == datetime(2026, 10, 31, 23, tzinfo=timezone.utc)
        assert mock_upsert.call_args.kwargs['end_time'] == datetime(2026, 11, 1, 2, tzinfo=timezone.utc)