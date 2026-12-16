from enum import Enum


class ArtistTier(str, Enum):
    TIER1 = "tier_1"
    TIER2 = "tier_2"
    TIER3 = "tier_3"


class ArtistSource(str, Enum):
    MANUAL = "manual"
    SPOTIFY_FOLLOWED = "spotify_followed"
    SPOTIFY_TOP = "spotify_top"
    SPOTIFY_RECENT = "spotify_recent"


class TravelScope(str, Enum):
    BAY_AREA = "bay_area"
    CALIFORNIA = "california_only"
    US_WIDE = "us_wide"


class ProviderName(str, Enum):
    TICKETMASTER = "ticketmaster"
    BANDSINTOWN = "bandsintown"
    SONGKICK = "songkick"
    LIVE_NATION = "live_nation"
    OFFICIAL_SITE = "official_site"


class PresaleType(str, Enum):
    ARTIST = "artist_presale"
    VENUE = "venue_presale"
    CARD = "credit_card_presale"
    FAN_CLUB = "fan_club_presale"
    GENERAL = "general_sale"
    UNKNOWN = "unknown"


class ReminderType(str, Enum):
    NEW_EVENT = "new_event"
    PRESALE_48H = "presale_48h"
    PRESALE_2H = "presale_2h"
    GENERAL_SALE = "general_sale"
    DAILY_DIGEST = "daily_digest"


class ChannelType(str, Enum):
    EMAIL = "email"
    SMS = "sms"


class DiscoveryTaskStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
