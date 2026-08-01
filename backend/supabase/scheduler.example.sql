-- Run once in Supabase SQL Editor after replacing both placeholders.
-- Requires the pg_cron and pg_net extensions available in Supabase.
select cron.schedule(
  'medcare-line-notifications-every-minute',
  '* * * * *',
  $$
  select net.http_post(
    url := 'https://YOUR-BACKEND.example.com/api/v1/jobs/notifications/run',
    headers := jsonb_build_object(
      'Content-Type', 'application/json',
      'Authorization', 'Bearer YOUR_SCHEDULER_SECRET'
    ),
    body := '{}'::jsonb,
    timeout_milliseconds := 30000
  );
  $$
);

-- Inspect recent invocations:
-- select * from cron.job_run_details order by start_time desc limit 20;

-- Rollback:
-- select cron.unschedule('medcare-line-notifications-every-minute');
