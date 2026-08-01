# LINE Login + Messaging API

MedCare uses LINE Login to link a LINE user ID to an authenticated Supabase
account once. Push messages use the Messaging API channel access token on the
backend. The application does not use LINE Notify and does not persist a user's
LINE access token or refresh token.

## LINE Developers configuration

Create LINE Login and Messaging API channels under the same Provider, then set:

- `LINE_LOGIN_CHANNEL_ID`: LINE Login > Basic settings > Channel ID
- `LINE_LOGIN_CHANNEL_SECRET`: LINE Login > Basic settings > Channel secret
- `LINE_MESSAGING_CHANNEL_SECRET`: Messaging API > Basic settings > Channel secret
- `LINE_MESSAGING_CHANNEL_ACCESS_TOKEN`: Messaging API > Messaging API > Channel access token
- `LINE_REDIRECT_URI`: public backend URL ending in `/api/v1/line/callback`
- `SCHEDULER_SECRET`: a long, random, backend-only value

Register `LINE_REDIRECT_URI` under LINE Login > Callback URL. Link the Official
Account to the LINE Login channel so `bot_prompt=aggressive` can ask the user to
add it as a friend.

Set the Messaging API webhook URL to:

```text
https://<backend-domain>/api/v1/line/webhook
```

Webhook requests are accepted only when `x-line-signature` is valid.

## Database and scheduler

Apply `supabase/migrations/202607300001_line_login_messaging.sql`. It creates
isolated connection, one-time OAuth state, and durable message outbox tables.
It does not modify user, medication, appointment, OCR, or authentication data.

Configure Supabase Cron using `supabase/scheduler.example.sql`. The scheduler
calls `POST /api/v1/jobs/notifications/run` with
`Authorization: Bearer <SCHEDULER_SECRET>`. The business service creates
idempotent medication and appointment reminders, then sends due outbox entries
with bounded exponential retry.
