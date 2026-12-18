-- Every learner (current and new) gets the owner's two Common lists (verbs and non-verbs) in their Personal section,
-- like the Bible lists. The words are copied from the owner's Common lists as they are today, keeping their permanent
-- progress keys. Safe to re-run: a learner who already has a list (or a word) keeps it; nothing is changed or deleted.

-- 1. Mark the owner's Common lists so seeding never repeats (the seed is only a label; keys and progress are untouched).
update public.user_lists l
set seed = case l.kind when 'verb' then 'common-v-1' else 'common-n-1' end
from auth.users u
where u.id = l.user_id and u.email = 'jacobsmethurst1@gmail.com'
  and l.name = 'Common' and l.deleted_at is null and l.seed is null;

-- 2. Keep a private copy for new signups.
create schema if not exists private;
create table if not exists private.common_seed (
  seed   text not null,
  kind   text not null check (kind in ('verb', 'nonverb')),
  name   text not null,
  pos    int  not null,
  pkey   text not null,
  tr     text not null,
  en     text not null,
  forms  jsonb,
  primary key (seed, pkey)
);
revoke all on private.common_seed from public, anon, authenticated;

insert into private.common_seed (seed, kind, name, pos, pkey, tr, en, forms)
select l.seed, l.kind, l.name, t.position, t.pkey, t.tr, t.en, t.forms
from public.user_lists l
join auth.users ou on ou.id = l.user_id and ou.email = 'jacobsmethurst1@gmail.com'
join public.user_terms t on t.list_id = l.id and t.deleted_at is null
where l.seed like 'common-%' and l.deleted_at is null
on conflict do nothing;

-- 3. Seeding function (used for current learners now and for every new signup).
create or replace function private.seed_common_lists(p_user uuid)
returns void
language plpgsql
security definer
set search_path = public, private, pg_temp
as $$
begin
  insert into public.user_lists (user_id, kind, name, seed)
  select distinct p_user, s.kind, s.name, s.seed from private.common_seed s
  on conflict do nothing;

  insert into public.user_terms (user_id, list_id, kind, pkey, tr, en, forms, position)
  select p_user, l.id, s.kind, s.pkey, s.tr, s.en, s.forms, s.pos
  from private.common_seed s
  join public.user_lists l on l.user_id = p_user and l.seed = s.seed
  on conflict (user_id, pkey) do nothing;
end $$;
revoke all on function private.seed_common_lists(uuid) from public, anon, authenticated;

-- 4. New signups: seed Bible and Common (a failure never blocks a signup).
create or replace function private.on_new_user_seed()
returns trigger
language plpgsql
security definer
set search_path = public, private, pg_temp
as $$
begin
  begin
    perform private.seed_bible_lists(new.id);
  exception when others then
    raise warning 'bible seeding failed for %: %', new.id, sqlerrm;
  end;
  begin
    perform private.seed_common_lists(new.id);
  exception when others then
    raise warning 'common seeding failed for %: %', new.id, sqlerrm;
  end;
  return new;
end $$;
revoke all on function private.on_new_user_seed() from public, anon, authenticated;

-- 5. Current learners.
select private.seed_common_lists(id) from auth.users;
