-- Nur für ein neues Projekt. Vor Ausführung die Null-UUID durch die User UID der Schulleitung ersetzen.
begin;
create table public.lumiro (
 id integer primary key check (id=1),
 data jsonb,
 rev bigint not null default 0
);
insert into public.lumiro(id) values(1);
alter table public.lumiro enable row level security;
revoke all on public.lumiro from anon, authenticated, public;
grant select, update(data,rev) on public.lumiro to authenticated;
create function public.lumiro_admin() returns boolean language sql stable security invoker
set search_path = '' as $$
 select auth.uid() = '00000000-0000-0000-0000-000000000000'::uuid;
$$;
revoke all on function public.lumiro_admin() from public, anon;
grant execute on function public.lumiro_admin() to authenticated;
create policy schule_lesen on public.lumiro for select to authenticated using (true);
create policy schule_aendern on public.lumiro for update to authenticated
 using (public.lumiro_admin()) with check (public.lumiro_admin());
commit;
