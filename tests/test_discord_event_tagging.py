import sys
import asyncio
from datetime import datetime, timezone
from unittest.mock import MagicMock, AsyncMock
from uuid import uuid4

from easydict import EasyDict
from freezegun import freeze_time
from disnake import GuildScheduledEvent

sys.modules['resonite_communities.utils.config'] = MagicMock()
sys.modules['resonite_communities.utils.db'] = MagicMock()

from resonite_communities.models.community import Community, CommunityPlatform
from resonite_communities.signals.collectors.events.discord import DiscordEventsCollector
from resonite_communities.models.signal import Event, EventStatus

class _DiscordState:
    def get_user(self, user_id):
        return None

def create_event(channel_id=None):
    return GuildScheduledEvent(state=_DiscordState(), data={
        'id': '1',
        'guild_id': '1',
        'channel_id': str(channel_id) if channel_id is not None else None,
        'creator_id': None,
        'name': 'Test Event',
        'scheduled_start_time': '2025-01-01T00:00:00+00:00',
        'scheduled_end_time': None,
        'privacy_level': 2,
        'status': 1,
        'entity_type': 2,
        'entity_id': None,
        'entity_metadata': None,
    })

def create_community(tags, private_channel_id=None):
    return Community(
        created_at=datetime.now(timezone.utc),
        external_id='test',
        platform=CommunityPlatform.DISCORD,
        name='Test Community',
        monitored=False,
        tags=tags,
        config=EasyDict({'private_channel_id': private_channel_id})
    )
class TestDiscordEventTagging:

    # Test Case 1: Public-only community
    def test_public_only_community_no_private_channel_event_with_channel(self):
        community = create_community(tags='public')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    def test_public_only_community_event_in_private_channel(self):
        community = create_community(tags='public', private_channel_id='999')
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_public_only_community_event_not_in_private_channel(self):
        community = create_community(tags='public', private_channel_id='999')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    def test_public_only_community_no_private_channel_event_without_channel(self):
        community = create_community(tags='public')
        event = create_event(channel_id=None)
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    # Test Case 2: Private-only community
    def test_private_only_community_no_private_channel_event_with_channel(self):
        community = create_community(tags='private')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_only_community_event_in_private_channel(self):
        community = create_community(tags='private', private_channel_id='999')
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_only_community_event_not_in_private_channel(self):
        community = create_community(tags='private', private_channel_id='999')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_only_community_no_private_channel_event_without_channel(self):
        community = create_community(tags='private')
        event = create_event(channel_id=None)
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_only_community_private_channel_configured_event_without_channel(self):
        community = create_community(tags='private', private_channel_id='999')
        event = create_event()
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    # Test Case 3: Mixed community (both public and private), private channel not configured
    def test_mixed_community_no_private_channel_event_with_channel(self):
        community = create_community(tags='public,private')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_mixed_community_no_private_channel_event_without_channel(self):
        community = create_community(tags='public,private')
        event = create_event(channel_id=None)
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_mixed_community_no_private_channel_tag_order(self):
        community1 = create_community(tags='public,private')
        community2 = create_community(tags='private,public')
        event = create_event(channel_id='123')
        event_visibility_1 = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community1)
        event_visibility_2 = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community2)
        assert event_visibility_1 == event_visibility_2, "Tag order should not affect the result"
        assert event_visibility_2 == 'private', "Both should be private as they have both tags and event is not in private channel"

    # Test Case 4: Mixed community (both public and private), private channel configured

    def test_mixed_community_event_in_private_channel(self):
        community = create_community(tags='public,private', private_channel_id='999')
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_mixed_community_event_not_in_private_channel(self):
        community = create_community(tags='public,private', private_channel_id='999')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    def test_mixed_community_private_channel_configured_event_without_channel(self):
        community = create_community(tags='public,private', private_channel_id='999')
        event = create_event()
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    # Test Case 5: Edge cases
    def test_tags_with_spaces_no_private_channel_event_with_channel(self):
        community = create_community(tags='public, private')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_tags_with_spaces_event_in_private_channel(self):
        community = create_community(tags='public, private', private_channel_id='999')
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_tags_with_spaces_event_not_in_private_channel(self):
        community = create_community(tags='public, private', private_channel_id='999')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'public'

    def test_tags_with_capitals(self):
        community = create_community(tags='public,Private')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_empty_tags(self):
        community = create_community(tags='')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_channel_id_string_vs_int(self):
        community = create_community(tags='public', private_channel_id=999)
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_channel_id_string_vs_int(self):
        community = create_community(tags='public', private_channel_id='999')
        event = create_event(channel_id=999)
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_channel_id_with_spaces(self):
        community = create_community(tags='public,private', private_channel_id='999 ')
        event = create_event(channel_id='999')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'

    def test_private_channel_id_invalid(self):
        community = create_community(tags='public,private', private_channel_id='my-channel')
        event = create_event(channel_id='123')
        event_visibility = DiscordEventsCollector(config=None, services=None, scheduler=None).determine_event_visibility(event, community)
        assert event_visibility == 'private'


def create_guild(guild_id=1):
    return MagicMock(id=guild_id, icon=None, description=None)

def update_communities(monkeypatch, communities, main_bot_guilds, ad_bot_guilds, ad_bot):
    monkeypatch.setattr(Community, 'find', AsyncMock(return_value=communities if isinstance(communities, list) else [communities]))
    monkeypatch.setattr(Community, 'update', AsyncMock())
    services = MagicMock()
    services.discord.bot.guilds = main_bot_guilds
    services.discord.ad_bot.guilds = ad_bot_guilds
    collector = DiscordEventsCollector(config=None, services=services, scheduler=None, ad_bot=ad_bot)
    asyncio.run(collector.update_communities())
    return collector.communities
class TestDiscordEventRouting:

    # Test Case 0: Public Only community
    def test_public_only_community_main_bot_only(self, monkeypatch):
        community = create_community(tags='public')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=True)
        assert main_bot_communities == [community]
        assert ad_bot_communities == []

    def test_public_only_community_ad_bot_only(self, monkeypatch):
        community = create_community(tags='public')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == []

    def test_public_only_community_both_bots(self, monkeypatch):
        community = create_community(tags='public')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == [community]
        assert ad_bot_communities == []

    # Test Case 1: Private Only community
    def test_private_only_community_main_bot_only(self, monkeypatch):
        community = create_community(tags='private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=True)
        assert main_bot_communities == [community]
        assert ad_bot_communities == []

    def test_private_only_community_ad_bot_only(self, monkeypatch):
        community = create_community(tags='private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    def test_private_only_community_both_bots(self, monkeypatch):
        community = create_community(tags='private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    # Test Case 2: Mixed community
    def test_mixed_community_main_bot_only(self, monkeypatch):
        community = create_community(tags='public,private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[], ad_bot=True)
        assert main_bot_communities == [community]
        assert ad_bot_communities == []

    def test_mixed_community_ad_bot_only(self, monkeypatch):
        community = create_community(tags='public,private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    def test_mixed_community_both_bots(self, monkeypatch):
        community = create_community(tags='public,private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    # Test Case 3: Edge cases
    def test_tags_with_spaces_both_bots(self, monkeypatch):
        community = create_community(tags='public, private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    def test_tags_with_capitals_both_bots(self, monkeypatch):
        community = create_community(tags='public,Private')
        community.external_id = '1'
        guild = create_guild()
        main_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, community, main_bot_guilds=[guild], ad_bot_guilds=[guild], ad_bot=True)
        assert main_bot_communities == []
        assert ad_bot_communities == [community]

    def test_every_community_is_collected_exactly_once(self, monkeypatch):
        public_main = create_community(tags='public')
        public_main.external_id = '1'
        private_main = create_community(tags='private')
        private_main.external_id = '2'
        private_both = create_community(tags='private')
        private_both.external_id = '3'
        private_ad = create_community(tags='private')
        private_ad.external_id = '4'
        communities = [public_main, private_main, private_both, private_ad]
        main_bot_guilds = [create_guild(1), create_guild(2), create_guild(3)]
        ad_bot_guilds = [create_guild(3), create_guild(4)]
        main_bot_communities = update_communities(monkeypatch, communities, main_bot_guilds, ad_bot_guilds, ad_bot=False)
        ad_bot_communities = update_communities(monkeypatch, communities, main_bot_guilds, ad_bot_guilds, ad_bot=True)
        assert main_bot_communities == [public_main, private_main]
        assert ad_bot_communities == [private_both, private_ad]

@freeze_time("2023-10-6T18:00:00+00:00")
class TestDiscordIsCancel:

    def test_event_with_end_time_in_the_past(self):
        local_event = Event(
            created_at=datetime(2023, 10, 6, 18, 0, 0, tzinfo=timezone.utc),
            external_id='resonite',
            name='Fluffy opening!',
            start_time=datetime(2023, 10, 6, 19, 0, 0, tzinfo=timezone.utc),
            end_time=datetime(2023, 10, 6, 18, 0, 0, tzinfo=timezone.utc),
            community_id=uuid4(),
            scheduler_type='DISCORD',
            status=EventStatus.READY,
        )
        is_cancel = DiscordEventsCollector.is_cancel(None, local_event)
        assert is_cancel == None

    def test_event_with_end_time_in_the_future(self):
        local_event = Event(
            created_at=datetime(2023, 10, 6, 18, 0, 0, tzinfo=timezone.utc),
            external_id='resonite',
            name='Fluffy opening!',
            start_time=datetime(2023, 10, 6, 19, 0, 0, tzinfo=timezone.utc),
            end_time=datetime(2023, 10, 6, 20, 0, 0, tzinfo=timezone.utc),
            community_id=uuid4(),
            scheduler_type='DISCORD',
            status=EventStatus.READY,
        )
        is_cancel = DiscordEventsCollector.is_cancel(None, local_event)
        assert is_cancel == None

    def test_event_without_end_time_start_time_in_the_past(self):
        local_event = Event(
            created_at=datetime(2023, 10, 6, 18, 0, 0, tzinfo=timezone.utc),
            external_id='resonite',
            name='Fluffy opening!',
            start_time=datetime(2023, 10, 6, 17, 0, 0, tzinfo=timezone.utc),
            community_id=uuid4(),
            scheduler_type='DISCORD',
            status=EventStatus.READY,
        )
        is_cancel = DiscordEventsCollector.is_cancel(None, local_event)
        assert is_cancel == True

    def test_event_without_end_time_start_time_in_the_future(self):
        local_event = Event(
            created_at=datetime(2023, 10, 6, 18, 0, 0, tzinfo=timezone.utc),
            external_id='resonite',
            name='Fluffy opening!',
            start_time=datetime(2023, 10, 6, 20, 0, 0, tzinfo=timezone.utc),
            community_id=uuid4(),
            scheduler_type='DISCORD',
            status=EventStatus.READY,
        )
        is_cancel = DiscordEventsCollector.is_cancel(None, local_event)
        assert is_cancel == None
