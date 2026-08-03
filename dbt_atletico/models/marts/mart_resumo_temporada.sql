-- Mart agregado: resumo de desempenho por temporada e mando de campo.
-- Alimenta os KPIs principais do dashboard (aproveitamento, saldo de gols etc).

with partidas as (

    select * from {{ ref('mart_desempenho_partidas') }}
    where resultado is not null

),

agregado as (

    select
        season,
        mando_de_campo,
        count(*)                                            as jogos,
        sum(case when resultado = 'vitoria' then 1 else 0 end) as vitorias,
        sum(case when resultado = 'empate'  then 1 else 0 end) as empates,
        sum(case when resultado = 'derrota' then 1 else 0 end) as derrotas,
        sum(gols_atletico)                                   as gols_marcados,
        sum(gols_adversario)                                 as gols_sofridos,
        sum(gols_atletico) - sum(gols_adversario)             as saldo_de_gols,
        round(
            100.0 * sum(case when resultado = 'vitoria' then 3
                              when resultado = 'empate' then 1
                              else 0 end)
            / nullif(count(*) * 3, 0),
            1
        ) as aproveitamento_pct

    from partidas
    group by season, mando_de_campo

)

select * from agregado
order by season desc, mando_de_campo
