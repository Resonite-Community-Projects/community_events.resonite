import traceback
from collections import Counter
from datetime import datetime, timezone, time
from dateutil.relativedelta import relativedelta
from urllib.parse import urlsplit, urlunsplit
from typing import Any
import requests
import icalendar

import recurring_ical_events

from resonite_communities.models.community import Community, CommunityPlatform
from resonite_communities.models.signal import EventStatus, Event
from resonite_communities.signals.collectors.event import EventsCollector
from resonite_communities.signals import SignalSchedulerType

class ICSEventsCollector(EventsCollector):
    scheduler_type = SignalSchedulerType.APSCHEDULER
    platform = CommunityPlatform.ICS

    def __init__(self, config, services, scheduler):
        super().__init__(config, services, scheduler)


    @staticmethod
    def normalize_feed_url(url):
        parts = urlsplit(url)
        if parts.scheme == 'webcal':
            return urlunsplit(parts._replace(scheme='https'))
        return url

    @staticmethod
    def to_utc(value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc)
        return datetime.combine(value, time.min, timezone.utc)

    async def update_communities(self):
        self.communities = []
        for community in await Community.find(platform__in=[CommunityPlatform.ICS]):
            await Community.update(
                filters=(
                    (Community.external_id == community.external_id) &
                    (Community.platform == CommunityPlatform.ICS)
                ),
                monitored=True,
            )
            self.communities.append(community)


    async def detect_and_handle_passed_events(self, community: Any) -> None:
        """ Detect events that are no longer active in the database are marked as completed.

        Args:
            community (_type_): The community object which events are associated with.
        """

        for local_event in await self.model.find(
                community_id=community.id,
                status__in=(EventStatus.ACTIVE, EventStatus.READY),
                end_time__less=datetime.now(timezone.utc),
        ):

            await self.model.update(
                filters=(Event.external_id == local_event.external_id),
                status=EventStatus.COMPLETED
            )


    async def detect_and_handle_unknown_events(self, seen_external_ids: set[str], community: Any) -> None:
        """ Detect events that are no longer in the ICS file and mark them as cancelled.

        If an event exists in the database but is not present in ICS file,
        and passes the cancellation check, it will be marked as CANCELLED.

        Args:
            seen_external_ids (set[str]): The external ids generated from the ICS file.
            community (_type_): The community object which events are associated with.
        """
        for local_event in await self.model.find(
                community_id=community.id,
                status__in=(EventStatus.ACTIVE, EventStatus.READY),
                start_time__gtr_eq=datetime.now(timezone.utc)
        ):

            if local_event.external_id not in seen_external_ids:
                await self.model.update(
                    filters=(Event.external_id == local_event.external_id),
                    status=EventStatus.CANCELED
                )


    async def collect(self):
        await super().collect()
        self.logger.info('Update events collector for external source')
        await self.update_communities()
        for community in self.communities:
            if not community.config.get('events_url'):
                self.logger.warning(f"Skipping {community.name}: no events_url in config")
                continue
            try:
                self.logger.info(f"Processing events for {community.name}")

                response = requests.get(self.normalize_feed_url(community.config.events_url), timeout=10)

                if response.status_code != 200:
                    raise ValueError(f"{response.status_code}")

                calendar = icalendar.Calendar.from_ical(response.content)

                start = datetime.now(timezone.utc)
                end = start + relativedelta(years=1)

                occurrences = []
                for occurrence in recurring_ical_events.of(calendar).between(start, end):
                    if 'UID' not in occurrence:
                        self.logger.warning(
                            f"Skipping event without UID in {community.name}: "
                            f"'{occurrence.get('SUMMARY', '')}' starting {occurrence['DTSTART'].dt}"
                        )
                        continue

                    occurrences.append(occurrence)

                occurrences.sort(key=lambda o: (str(o['UID']), self.to_utc(o['DTSTART'].dt)))

                recurring_uids = {
                    str(vevent['UID'])
                    for vevent in calendar.walk('VEVENT')
                    if 'UID' in vevent and ('RRULE' in vevent or 'RDATE' in vevent)
                }

                current_sync_external_ids = set()

                counts = Counter()
                for occurrence in occurrences:
                    if counts[occurrence['UID']] >= 52:
                        continue
                    start_time = self.to_utc(occurrence['DTSTART'].dt)
                    end_time = self.to_utc(occurrence['DTEND'].dt)
                    value = occurrence['RECURRENCE-ID'].dt
                    if isinstance(value, datetime):
                        recurrence_id = self.to_utc(value).strftime('%Y%m%dT%H%M%SZ')
                    else:
                        recurrence_id = value.strftime('%Y%m%d')
                    if str(occurrence['UID']) in recurring_uids:
                        external_id = f"{community.id}-{occurrence['UID']}_{recurrence_id}"
                    else:
                        external_id = f"{community.id}-{occurrence['UID']}"
                    current_sync_external_ids.add(external_id)
                    counts[occurrence['UID']] += 1

                    summary = str(occurrence.get('SUMMARY', ''))
                    description = str(occurrence.get('DESCRIPTION', ''))
                    location = str(occurrence.get('LOCATION', ''))

                    status = EventStatus.CANCELED if occurrence.get('STATUS') == 'CANCELLED' else EventStatus.READY

                    await self.model.upsert(
                        _filter_field='external_id',
                        _filter_value=external_id,
                        name=summary,
                        description=description,
                        session_image=None,
                        location=location,
                        location_web_session_url=self.get_location_web_session_url(location) or self.get_location_web_session_url(description),
                        location_session_url=self.get_location_session_url(location) or self.get_location_session_url(description),
                        start_time=start_time,
                        end_time=end_time,
                        community_id=community.id,
                        tags=community.tags,
                        external_id=external_id,
                        scheduler_type=self.scheduler_type.name,
                        status=status,
                        created_at_external=None,
                        is_private='private' in community.tags,
                        is_resonite='resonite' in community.tags,
                        is_vrchat='vrchat' in community.tags,
                    )

                await self.detect_and_handle_passed_events(community)
                await self.detect_and_handle_unknown_events(current_sync_external_ids, community)

            except Exception as e:
                self.logger.error(f"Error processing community {community.name}: {str(e)}")
                self.logger.error(f"Traceback: {traceback.format_exc()}")
                continue