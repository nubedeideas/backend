# Schema Summary - Giras Backend

Referencia rápida de todos los modelos del proyecto.

**Leyenda:**
- `FK` = ForeignKey
- `O2O` = OneToOneField
- `M2M` = ManyToManyField
- `?` = null=True (opcional)
- `*` = required

---

## App: `core`

### BaseModel (Abstract)
```
uuid          = UUIDField (pk)
created_at    = DateTimeField (auto)
updated_at    = DateTimeField (auto)
is_deleted    = BooleanField (default=False)
```

### TimeStampedModel (Abstract)
```
created_at    = DateTimeField (auto)
updated_at    = DateTimeField (auto)
```

---

## App: `authentication`

### User
```
email*        = EmailField (unique)
first_name    = CharField(150)?
last_name     = CharField(150)?
phone         = CharField(20)?
avatar_url    = URLField?
is_verified   = BooleanField (default=False)
telegram_id   = CharField(50)?
telegram_username = CharField(100)?
# ... campos estándar de AbstractUser
```

### MagicLink
```
email*        = EmailField
token*        = CharField(255) (unique)
created_at*   = DateTimeField (auto)
expires_at*   = DateTimeField
used_at       = DateTimeField?
is_used       = BooleanField (default=False)
ip_address    = GenericIPAddressField?
user_agent    = TextField?
```

---

## App: `tours`

### Tour
```
owner*        = FK(User) → owned_tours
name*         = CharField(200)
description   = TextField?
artist_name*  = CharField(200)
genre         = CharField(100)?
spotify_artist_id = CharField(100)?
spotify_artist_url = URLField?
spotify_image_url = URLField?
spotify_followers = IntegerField?
spotify_synced_at = DateTimeField?
start_date*   = DateField
end_date*     = DateField
status        = CharField ['draft', 'active', 'completed', 'cancelled']
budget        = DecimalField(12,2)?
currency      = CharField(3) default='EUR'
team_size     = PositiveIntegerField?
google_sheet_id = CharField(255)?
google_sheet_url = URLField?
google_sheet_synced_at = DateTimeField?
default_calendar = FK(CalendarSubscription)? → tours
enable_notifications = BooleanField (default=True)
notification_channels = JSONField
notes         = TextField?
tags          = JSONField (list)
settings      = JSONField (dict)
```

### TourMember
```
tour*         = FK(Tour) → members
user*         = FK(User) → tour_memberships
role          = CharField ['tour_manager', 'admin', 'member', 'viewer']
is_active     = BooleanField (default=True)
joined_at     = DateTimeField (auto)
left_at       = DateTimeField?
position      = CharField(100)?
notes         = TextField?
# unique_together: [tour, user]
```

---

## App: `events`

### EventCategory
```
name*         = CharField(100) (unique)
slug*         = SlugField(100) (unique)
description   = TextField?
icon          = CharField(50)?
color         = CharField(7) default='#3B82F6'
is_active     = BooleanField (default=True)
```

### Venue
```
name*         = CharField(255)
venue_type    = CharField ['stadium', 'arena', 'theater', 'club', 'festival_ground', 'outdoor', 'hall', 'auditorium', 'other']
capacity      = PositiveIntegerField?
address       = CharField(500)?
city*         = CharField(100)
state         = CharField(100)?
country*      = CharField(100)
postal_code   = CharField(20)?
latitude      = DecimalField(10,7)?
longitude     = DecimalField(10,7)?
website       = URLField?
phone         = CharField(50)?
email         = EmailField?
notes         = TextField?
timezone      = CharField(50) default='UTC'
is_verified   = BooleanField (default=False)
```

### Event
```
tour*         = FK(Tour) → events
category*     = FK(EventCategory) → events
venue*        = FK(Venue) → events
title*        = CharField(255)
description   = TextField?
date*         = DateTimeField
doors_open_time = TimeField?
show_start_time = TimeField?
expected_end_time = TimeField?
status        = CharField ['draft', 'scheduled', 'confirmed', 'cancelled', 'postponed', 'in_progress', 'completed']
ticket_price_min = DecimalField(10,2)?
ticket_price_max = DecimalField(10,2)?
currency      = CharField(3) default='USD'
ticket_url    = URLField?
expected_attendance = PositiveIntegerField?
actual_attendance = PositiveIntegerField?
weather_forecast = CharField(100)?
stage_plot    = URLField?
technical_rider = TextField?
hospitality_rider = TextField?
notes         = TextField?
is_featured   = BooleanField (default=False)
is_sold_out   = BooleanField (default=False)
```

### ActivityType
```
user          = FK(User)? → activity_types  (null=sistema)
code*         = CharField(50)
name*         = CharField(100)
category      = CharField ['logistics', 'production', 'media', 'meetings', 'fan', 'personal', 'other']
description   = TextField?
icon          = CharField(50) default='calendar'
color         = CharField(7) default='#3B82F6'
display_order = PositiveIntegerField (default=0)
is_system     = BooleanField (default=False)
is_active     = BooleanField (default=True)
metadata_schema = JSONField
has_destination = BooleanField (default=False)
has_duration  = BooleanField (default=True)
default_duration_minutes = PositiveIntegerField (default=60)
default_reminder_minutes = JSONField (list)
# unique_constraint: [user, code]
```

### Activity
```
tour*         = FK(Tour) → activities
event         = FK(Event)? → activities
venue         = FK(Venue)? → activities
activity_type* = FK(ActivityType) → activities
created_by    = FK(User)? → created_activities
title*        = CharField(200)
description   = TextField?
scheduled_at* = DateTimeField
end_at        = DateTimeField?
location_name = CharField(200)?
location_address = TextField?
timezone      = CharField(50) default='UTC'
destination_name = CharField(200)?
destination_address = TextField?
destination_timezone = CharField(50)?
status        = CharField ['draft', 'scheduled', 'confirmed', 'in_progress', 'completed', 'cancelled', 'delayed']
priority      = CharField ['low', 'normal', 'high', 'urgent']
attendees     = M2M(TourMember) → activities
metadata      = JSONField
cost          = DecimalField(10,2)?
currency      = CharField(3) default='USD'
external_id   = CharField(255)?
external_source = CharField(50)?
last_synced_at = DateTimeField?
notes         = TextField?
completed_at  = DateTimeField?
all_day       = BooleanField (default=False)
```

### Setlist
```
event*        = FK(Event) → setlists
name          = CharField(255)?
type          = CharField ['main', 'encore', 'soundcheck', 'meet_greet']
notes         = TextField?
is_confirmed  = BooleanField (default=False)
```

### SetlistSong
```
setlist*      = FK(Setlist) → songs
song_title*   = CharField(255)
artist        = CharField(255)?
order         = PositiveIntegerField (default=0)
duration_minutes = PositiveIntegerField?
notes         = TextField?
is_cover      = BooleanField (default=False)
# unique_together: [setlist, order]
```

---

## App: `contacts`

### ContactRole
```
name*         = CharField(100) (unique)
slug*         = SlugField(100) (unique)
description   = TextField?
icon          = CharField(50)?
color         = CharField(7) default='#3B82F6'
is_active     = BooleanField (default=True)
```

### ContactGroup
```
name*         = CharField(100)
slug*         = SlugField(100) (unique)
description   = TextField?
color         = CharField(7) default='#6B7280'
tour          = FK(Tour)? → contact_groups
created_by    = FK(User)? → created_contact_groups
```

### Contact
```
contact_type  = CharField ['person', 'company']
first_name    = CharField(150)?
last_name     = CharField(150)?
company_name  = CharField(255)?
job_title     = CharField(255)?
role          = FK(ContactRole)? → contacts
groups        = M2M(ContactGroup) → contacts
primary_email = EmailField?
primary_phone = CharField(50)?
website       = URLField?
address       = CharField(500)?
city          = CharField(100)?
state         = CharField(100)?
country       = CharField(100)?
postal_code   = CharField(20)?
notes         = TextField?
is_favorite   = BooleanField (default=False)
is_emergency  = BooleanField (default=False)
tours         = M2M(Tour) through=ContactTourRelation → contacts
created_by    = FK(User)? → created_contacts
source        = CharField ['manual', 'google', 'import']
google_resource_name = CharField(255)?
google_etag   = CharField(255)?
google_synced_at = DateTimeField?
google_raw_data = JSONField
```

### ContactTourRelation
```
contact*      = FK(Contact) → tour_relations
tour*         = FK(Tour) → contact_relations
role          = FK(ContactRole)? → tour_relations
notes         = TextField?
is_primary    = BooleanField (default=False)
# unique_together: [contact, tour]
```

### ContactEmail
```
contact*      = FK(Contact) → emails
email*        = EmailField
label         = CharField ['work', 'personal', 'booking', 'press', 'other']
is_primary    = BooleanField (default=False)
```

### ContactPhone
```
contact*      = FK(Contact) → phones
phone*        = CharField(50)
label         = CharField ['mobile', 'work', 'home', 'fax', 'other']
is_primary    = BooleanField (default=False)
```

### ContactSocialMedia
```
contact*      = FK(Contact) → social_media
platform      = CharField ['twitter', 'instagram', 'facebook', 'linkedin', 'youtube', 'tiktok', 'spotify', 'website', 'other']
username      = CharField(255)?
url*          = URLField
# unique_together: [contact, platform, url]
```

---

## App: `notifications`

### NotificationTemplate
```
name*         = CharField(200)
code*         = CharField(100) (unique)
notification_type = CharField ['event_reminder', 'flight_update', 'schedule_change', 'tour_update', 'system', 'custom']
channel       = CharField ['email', 'sms', 'push', 'whatsapp', 'telegram']
subject_template = CharField(500)
body_template = TextField
html_template = TextField?
variables     = JSONField (list)
is_active     = BooleanField (default=True)
is_system     = BooleanField (default=False)
created_by    = FK(User)? → created_notification_templates
```

### Notification
```
title*        = CharField(255)
message*      = TextField
notification_type = CharField ['event_reminder', 'flight_update', 'schedule_change', 'tour_update', 'system', 'custom']
channel       = CharField ['email', 'sms', 'push', 'whatsapp', 'telegram']
priority      = CharField ['low', 'normal', 'high', 'urgent']
status        = CharField ['draft', 'scheduled', 'sending', 'sent', 'failed', 'cancelled']
tour          = FK(Tour)? → notifications
event         = FK(Event)? → notifications
activity      = FK(Activity)? → notifications  ← **NUEVO**
template      = FK(NotificationTemplate)? → notifications
sender        = FK(User)? → sent_notifications
scheduled_for = DateTimeField?
sent_at       = DateTimeField?
metadata      = JSONField
```

### NotificationRecipient
```
notification* = FK(Notification) → recipients
contact       = FK(Contact)? → received_notifications  ← **CAMBIADO de user**
email         = EmailField? (override)
phone         = CharField(50)? (override)
status        = CharField ['pending', 'sent', 'delivered', 'failed', 'bounced']
sent_at       = DateTimeField?
delivered_at  = DateTimeField?
read_at       = DateTimeField?
error_message = TextField?
attempts      = PositiveIntegerField (default=0)
external_id   = CharField(255)?
```

---

## App: `integrations`

### CalendarSubscription
```
user*         = FK(User) → calendar_subscriptions
calendar_id   = CharField(255) default='primary'
calendar_name = CharField(255)?
sync_token    = TextField?
last_synced_at = DateTimeField?
webhook_channel_id = CharField(255)?
webhook_resource_id = CharField(255)?
webhook_expiration = DateTimeField?
is_active     = BooleanField (default=True)
sync_enabled  = BooleanField (default=True)
last_error    = TextField?
error_count   = PositiveIntegerField (default=0)
# unique_together: [user, calendar_id]
```

### ImportedEvent
```
subscription* = FK(CalendarSubscription) → imported_events
tour          = FK(Tour)? → imported_events
google_event_id* = CharField(255)
google_calendar_id* = CharField(255)
summary*      = CharField(500)
description   = TextField?
location      = CharField(500)?
start_datetime* = DateTimeField
end_datetime  = DateTimeField?
all_day       = BooleanField (default=False)
timezone      = CharField(50) default='UTC'
google_created_at = DateTimeField?
google_updated_at = DateTimeField?
google_etag   = CharField(255)?
google_html_link = URLField?
google_ical_uid = CharField(255)?
is_recurring  = BooleanField (default=False)
recurring_event_id = CharField(255)?
recurrence_rule = TextField?
extended_properties = JSONField
import_status = CharField ['pending', 'assigned', 'ambiguous', 'no_match', 'imported', 'ignored']
imported_as_type = CharField ['event', 'activity']?
imported_event = FK(Event)? → google_import
imported_activity = FK(Activity)? → google_import
last_synced_at = DateTimeField (auto)
giras_processed = BooleanField (default=False)
# unique_together: [subscription, google_event_id]
```

### ContactSubscription
```
user*         = O2O(User) → contact_subscription
sync_token    = TextField?
last_synced_at = DateTimeField?
is_active     = BooleanField (default=True)
sync_enabled  = BooleanField (default=True)
last_error    = TextField?
error_count   = PositiveIntegerField (default=0)
```

---

## App: `messaging`

### Conversation
```
conversation_type = CharField ['direct', 'group', 'channel']
title         = CharField(255)?
description   = TextField?
avatar_url    = URLField?
is_archived   = BooleanField (default=False)
last_message_at = DateTimeField?
tour          = FK(Tour)? → conversations
created_by    = FK(User)? → created_conversations
```

### ConversationMember
```
conversation* = FK(Conversation) → members
user*         = FK(User) → conversation_memberships
role          = CharField ['admin', 'moderator', 'member']
is_muted      = BooleanField (default=False)
is_pinned     = BooleanField (default=False)
last_read_at  = DateTimeField?
added_by      = FK(User)? → added_conversation_members
# unique_together: [conversation, user]
```

### Message
```
conversation* = FK(Conversation) → messages
sender*       = FK(User) → sent_messages
content*      = TextField
message_type  = CharField ['text', 'image', 'video', 'audio', 'file', 'location', 'system']
parent_message = FK(self)? → replies
metadata      = JSONField
is_edited     = BooleanField (default=False)
edited_at     = DateTimeField?
```

### MessageAttachment
```
message*      = FK(Message) → attachments
file_url*     = URLField
file_name*    = CharField(255)
file_type     = CharField ['image', 'video', 'audio', 'document', 'other']
file_size     = PositiveIntegerField?
thumbnail_url = URLField?
metadata      = JSONField
```

### MessageReaction
```
message*      = FK(Message) → reactions
user*         = FK(User) → message_reactions
emoji*        = CharField(10)
# unique_together: [message, user, emoji]
```

### MessageReadReceipt
```
message*      = FK(Message) → read_receipts
user*         = FK(User) → message_read_receipts
read_at       = DateTimeField (auto)
# unique_together: [message, user]
```

### TypingIndicator
```
conversation* = FK(Conversation) → typing_indicators
user*         = FK(User) → typing_indicators
started_at    = DateTimeField (auto)
# unique_together: [conversation, user]
```

---

## App: `reports`

### ReportTemplate
```
name*         = CharField(255)
description   = TextField?
report_type   = CharField ['financial', 'events', 'attendance', 'contacts', 'notifications', 'wallet_passes', 'tour_summary', 'venue_performance', 'merchandise', 'custom']
filters       = JSONField
columns       = JSONField (list)
aggregations  = JSONField
grouping      = JSONField
sorting       = JSONField
export_format = CharField ['pdf', 'csv', 'excel', 'json']
chart_config  = JSONField
is_public     = BooleanField (default=False)
is_favorite   = BooleanField (default=False)
tour          = FK(Tour)? → report_templates
created_by    = FK(User)? → created_report_templates
```

### Report
```
template      = FK(ReportTemplate)? → reports
name*         = CharField(255)
report_type   = CharField (same as ReportTemplate)
status        = CharField ['pending', 'processing', 'completed', 'failed']
filters       = JSONField
columns       = JSONField
aggregations  = JSONField
grouping      = JSONField
sorting       = JSONField
export_format = CharField
chart_config  = JSONField
data          = JSONField
summary       = JSONField
generated_at  = DateTimeField?
file_url      = URLField?
file_size     = PositiveIntegerField?
row_count     = PositiveIntegerField (default=0)
generation_time = FloatField?
download_count = PositiveIntegerField (default=0)
view_count    = PositiveIntegerField (default=0)
error_message = TextField?
tour          = FK(Tour)? → reports
generated_by  = FK(User)? → generated_reports
```

### ScheduledReport
```
template*     = FK(ReportTemplate) → scheduled_reports
name*         = CharField(255)
description   = TextField?
frequency     = CharField ['daily', 'weekly', 'biweekly', 'monthly', 'quarterly', 'custom']
schedule_config = JSONField
next_run      = DateTimeField?
last_run      = DateTimeField?
recipients    = JSONField (list of emails)
is_active     = BooleanField (default=True)
run_count     = PositiveIntegerField (default=0)
success_count = PositiveIntegerField (default=0)
failure_count = PositiveIntegerField (default=0)
tour          = FK(Tour)? → scheduled_reports
created_by    = FK(User)? → created_scheduled_reports
```

### ReportShare
```
report*       = FK(Report) → shares
shared_by*    = FK(User) → shared_reports
shared_with*  = FK(User) → received_reports
message       = TextField?
can_edit      = BooleanField (default=False)
expires_at    = DateTimeField?
viewed_at     = DateTimeField?
# unique_together: [report, shared_with]
```

---

## App: `settings`

### UserPreference
```
user*         = O2O(User) → preferences
language      = CharField ['es', 'en', 'pt'] default='es'
timezone      = CharField(50) default='America/Mexico_City'
date_format   = CharField ['DD/MM/YYYY', 'MM/DD/YYYY', 'YYYY-MM-DD']
time_format   = CharField ['12h', '24h']
theme         = CharField ['light', 'dark', 'auto']
notifications_enabled = BooleanField (default=True)
email_notifications = BooleanField (default=True)
push_notifications = BooleanField (default=True)
sms_notifications = BooleanField (default=False)
notification_sound = BooleanField (default=True)
desktop_notifications = BooleanField (default=True)
profile_visibility = CharField ['public', 'team', 'private']
show_online_status = BooleanField (default=True)
items_per_page = PositiveIntegerField (default=25)
default_view  = CharField ['list', 'grid', 'calendar']
custom_settings = JSONField
```

### AppSetting
```
key*          = CharField(100) (unique)
value*        = TextField
value_type    = CharField ['string', 'integer', 'float', 'boolean', 'json']
category      = CharField ['general', 'security', 'email', 'notifications', 'storage', 'api', 'features']
description   = TextField?
is_public     = BooleanField (default=False)
is_editable   = BooleanField (default=True)
```

### TourSetting
```
tour*         = FK(Tour) → tour_settings
setting_type  = CharField ['general', 'budget', 'scheduling', 'communication', 'reporting']
key*          = CharField(100)
value*        = TextField
description   = TextField?
# unique_together: [tour, key]
```

### NotificationPreference
```
user*         = FK(User) → notification_preferences
notification_type = CharField ['event_created', 'event_updated', 'event_cancelled', 'event_reminder', 'flight_update', 'message_received', 'mention', 'report_ready', 'wallet_pass_issued', 'tour_update']
email_enabled = BooleanField (default=True)
push_enabled  = BooleanField (default=True)
sms_enabled   = BooleanField (default=False)
in_app_enabled = BooleanField (default=True)
# unique_together: [user, notification_type]
```

### IntegrationSetting
```
integration_type = CharField ['email', 'sms', 'calendar', 'storage', 'payment', 'analytics', 'social', 'api']
name*         = CharField(100)
api_key       = CharField(500)?
api_secret    = CharField(500)?
webhook_url   = URLField?
is_active     = BooleanField (default=True)
config        = JSONField
tour          = FK(Tour)? → integrations
created_by    = FK(User)? → created_integrations
```

### FeatureFlag
```
name*         = CharField(100)
key*          = CharField(100) (unique)
description   = TextField?
is_enabled    = BooleanField (default=False)
rollout_percentage = PositiveIntegerField (0-100, default=0)
enabled_for_tours = M2M(Tour) → enabled_features
enabled_for_users = M2M(User) → enabled_features
```

---

## App: `subscriptions`

### Plan
```
code*         = CharField ['free', 'starter', 'pro', 'enterprise'] (unique)
name*         = CharField(100)
description   = TextField?
monthly_notification_limit = PositiveIntegerField (default=100, 0=unlimited)
price_monthly = DecimalField(10,2) (default=0)
price_yearly  = DecimalField(10,2) (default=0)
currency      = CharField(3) default='USD'
features      = JSONField
is_active     = BooleanField (default=True)
is_default    = BooleanField (default=False)
display_order = PositiveIntegerField (default=0)
```

### Subscription
```
user*         = O2O(User) → subscription
plan*         = FK(Plan) → subscriptions
status        = CharField ['active', 'past_due', 'cancelled', 'expired', 'trial']
billing_period = CharField ['monthly', 'yearly']
current_period_start* = DateTimeField
current_period_end* = DateTimeField
notifications_used = PositiveIntegerField (default=0)
trial_end     = DateTimeField?
cancelled_at  = DateTimeField?
external_subscription_id = CharField(255)?
metadata      = JSONField
```

### NotificationUsageLog
```
subscription* = FK(Subscription) → usage_logs
notification  = FK(Notification)? → usage_logs
tour          = FK(Tour)? → notification_usage_logs
recipients_count = PositiveIntegerField (default=1)
plan_code*    = CharField(20)
notifications_used_before* = PositiveIntegerField
notifications_used_after* = PositiveIntegerField
monthly_limit* = PositiveIntegerField
period_start* = DateTimeField
period_end*   = DateTimeField
channel       = CharField(20)?
```

### Payment
```
subscription* = FK(Subscription) → payments
user*         = FK(User) → payments
amount*       = DecimalField(10,2)
currency      = CharField(3) default='USD'
status        = CharField ['pending', 'completed', 'failed', 'refunded']
external_payment_id* = CharField(255) (unique)
authorization_code = CharField(255)?
payment_date* = DateTimeField
processed_at  = DateTimeField?
webhook_payload = JSONField
notes         = TextField?
```

---

## App: `wallet_passes`

### WalletPassTemplate
```
name*         = CharField(255)
pass_type     = CharField ['event_ticket', 'boarding_pass', 'generic', 'coupon', 'store_card']
description   = TextField?
organization_name* = CharField(255)
background_color = CharField(7) default='#000000'
foreground_color = CharField(7) default='#FFFFFF'
label_color   = CharField(7) default='#999999'
logo_text     = CharField(100)?
strip_image   = URLField?
icon_image    = URLField?
logo_image    = URLField?
barcode_format = CharField ['qr', 'pdf417', 'aztec', 'code128']
max_distance  = IntegerField (10-1000, default=100)
custom_fields = JSONField
is_active     = BooleanField (default=True)
tour          = FK(Tour)? → wallet_pass_templates
created_by    = FK(User)? → created_wallet_pass_templates
```

### WalletPass
```
template*     = FK(WalletPassTemplate) → passes
event*        = FK(Event) → wallet_passes
user          = FK(User)? → wallet_passes
pass_type_identifier* = CharField(255)
serial_number* = CharField(255) (unique)
authentication_token* = CharField(255) (unique)
barcode_message* = CharField(500)
status        = CharField ['active', 'redeemed', 'expired', 'revoked', 'cancelled']
issued_at     = DateTimeField (auto)
expires_at    = DateTimeField?
last_updated  = DateTimeField (auto)
redeemed_at   = DateTimeField?
download_count = PositiveIntegerField (default=0)
scan_count    = PositiveIntegerField (default=0)
holder_name   = CharField(255)?
holder_email  = EmailField?
seat_info     = CharField(100)?
metadata      = JSONField
```

### WalletPassUpdate
```
wallet_pass*  = FK(WalletPass) → updates
update_type   = CharField ['issued', 'downloaded', 'scanned', 'redeemed', 'revoked', 'expired', 'updated']
description   = TextField?
metadata      = JSONField
created_at    = DateTimeField (auto)
created_by    = FK(User)? → wallet_pass_updates
```

---

## Relaciones Principales (Diagrama Simplificado)

```
User ─────┬── owned_tours ─────────→ Tour
          ├── tour_memberships ────→ TourMember
          ├── calendar_subscriptions → CalendarSubscription
          ├── contact_subscription ─→ ContactSubscription (O2O)
          ├── subscription ─────────→ Subscription (O2O)
          ├── preferences ──────────→ UserPreference (O2O)
          └── created_* ────────────→ varios

Tour ─────┬── events ──────────────→ Event
          ├── activities ──────────→ Activity
          ├── members ─────────────→ TourMember
          ├── contacts ────────────→ Contact (M2M)
          ├── notifications ───────→ Notification
          ├── conversations ───────→ Conversation
          ├── reports ─────────────→ Report
          └── wallet_pass_templates → WalletPassTemplate

Event ────┬── activities ──────────→ Activity
          ├── setlists ────────────→ Setlist
          ├── wallet_passes ───────→ WalletPass
          └── notifications ───────→ Notification

Activity ─┬── notifications ───────→ Notification (NUEVO)
          └── attendees ───────────→ TourMember (M2M)

Contact ──┬── received_notifications → NotificationRecipient (NUEVO)
          ├── tour_relations ──────→ ContactTourRelation
          ├── emails ──────────────→ ContactEmail
          ├── phones ──────────────→ ContactPhone
          └── social_media ────────→ ContactSocialMedia

Notification ┬── recipients ───────→ NotificationRecipient
             └── usage_logs ───────→ NotificationUsageLog
```

---

**Última actualización:** 2026-01-19
