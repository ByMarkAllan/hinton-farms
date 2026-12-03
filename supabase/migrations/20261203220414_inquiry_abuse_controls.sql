create function public.accept_inquiry(p_id uuid,p_category text,p_name text,p_email text,p_message text,p_environment text) returns text language plpgsql security invoker set search_path='' as $$
begin
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('hinton-inquiry-'||p_environment,0));
 if exists(select 1 from public.inquiries where environment=p_environment and lower(email)=lower(p_email) and category=p_category and message=p_message and created_at>now()-interval '15 minutes') then return 'duplicate'; end if;
 if (select count(*) from public.inquiries where environment=p_environment and created_at>now()-interval '1 hour')>=60 or (select count(*) from public.inquiries where environment=p_environment and lower(email)=lower(p_email) and created_at>now()-interval '1 hour')>=3 then return 'limited'; end if;
 insert into public.inquiries(id,category,name,email,message,environment) values(p_id,p_category,p_name,p_email,p_message,p_environment);
 return 'accepted';
end; $$;
revoke all on function public.accept_inquiry(uuid,text,text,text,text,text) from public,anon,authenticated;
grant execute on function public.accept_inquiry(uuid,text,text,text,text,text) to service_role;
create index inquiries_environment_email_time_idx on public.inquiries(environment,lower(email),created_at);