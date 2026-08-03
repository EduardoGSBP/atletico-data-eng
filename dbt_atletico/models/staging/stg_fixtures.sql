-- Camada staging: extrai (flatten) os campos do JSON bruto de partidas
-- vindo da API-Football. Uma linha por partida.

with source as (

    select
        elem as payload,
        extraction_date,
        loaded_at
    from raw.raw_fixtures,
        jsonb_array_elements(payload -> 'response') as elem

),

renamed as (

    select
        (payload -> 'fixture' ->> 'id')::bigint          as fixture_id,
        (payload -> 'fixture' ->> 'date')::timestamptz    as match_datetime,
        payload -> 'fixture' -> 'venue' ->> 'name'        as venue_name,
        payload -> 'fixture' -> 'status' ->> 'short'       as status_short,
        (payload -> 'league' ->> 'id')::int                as league_id,
        payload -> 'league' ->> 'name'                     as league_name,
        (payload -> 'league' ->> 'season')::int             as season,
        (payload -> 'league' ->> 'round')                   as round,
        (payload -> 'teams' -> 'home' ->> 'id')::int        as home_team_id,
        payload -> 'teams' -> 'home' ->> 'name'              as home_team_name,
        (payload -> 'teams' -> 'away' ->> 'id')::int         as away_team_id,
        payload -> 'teams' -> 'away' ->> 'name'               as away_team_name,
        (payload -> 'goals' ->> 'home')::int                 as goals_home,
        (payload -> 'goals' ->> 'away')::int                 as goals_away,
        (payload -> 'teams' -> 'home' ->> 'winner')::boolean as home_winner,
        (payload -> 'teams' -> 'away' ->> 'winner')::boolean as away_winner,
        extraction_date,
        loaded_at

    from source

)

select * from renamed
