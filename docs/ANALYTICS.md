# First-party analytics
Daily aggregate counters only; no visitor IDs, raw referrers, IP addresses or inquiry content in metrics. DNT/GPC respected by browser collector. Source is coarse classification, not campaign attribution. Preview and production separated. Accepted inquiry counts use the existing inquiries table, not client events. Run private SQL in Supabase SQL editor:
```sql
select day,event,sum(total) from public.website_daily_metrics where environment='preview' group by day,event order by day desc;
select category,count(*) from public.inquiries where environment='preview' group by category;
```
Before launch: verify RPC access, test events, add infrastructure abuse controls and approve retention/privacy disclosure. No unique visitor or session conversion claims. Schema in docs/analytics-schema.sql must be applied before collection works.
