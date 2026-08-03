-- Mart principal: uma linha por partida do Atlético-MG, já com a
-- perspectiva do clube (mandante ou visitante) e o resultado calculado.
--
-- Como a extração roda periodicamente e cada execução salva um novo
-- registro bruto (sem sobrescrever o anterior), a mesma partida pode
-- aparecer em várias extrações. Deduplicamos aqui, mantendo sempre a
-- versão mais recente (maior extraction_date) de cada fixture_id.

with fixtures as (

    select * from {{ ref('stg_fixtures') }}

),

fixtures_deduped as (

    select
        *,
        row_number() over (
            partition by fixture_id
            order by extraction_date desc
        ) as rn

    from fixtures

),

atletico_perspective as (

    select
        fixture_id,
        match_datetime,
        league_name,
        season,
        round,
        status_short,
        case when home_team_id = {{ var('atletico_team_id') }}
            then 'casa' else 'fora' end as mando_de_campo,
        case when home_team_id = {{ var('atletico_team_id') }}
            then away_team_name else home_team_name end as adversario,
        case when home_team_id = {{ var('atletico_team_id') }}
            then goals_home else goals_away end as gols_atletico,
        case when home_team_id = {{ var('atletico_team_id') }}
            then goals_away else goals_home end as gols_adversario,
        case
            when status_short != 'FT' then null
            when (home_team_id = {{ var('atletico_team_id') }} and goals_home > goals_away)
              or (away_team_id = {{ var('atletico_team_id') }} and goals_away > goals_home)
                then 'vitoria'
            when goals_home = goals_away then 'empate'
            else 'derrota'
        end as resultado

    from fixtures_deduped
    where rn = 1
      and (home_team_id = {{ var('atletico_team_id') }}
           or away_team_id = {{ var('atletico_team_id') }})

)

select * from atletico_perspective
order by match_datetime desc
