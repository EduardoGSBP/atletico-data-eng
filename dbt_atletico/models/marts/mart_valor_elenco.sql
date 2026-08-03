-- Mart: valor de mercado do elenco, atual e por posição.
-- Usa apenas a extração mais recente (evita duplicar histórico aqui;
-- para série histórica de valor, ver mart_evolucao_valor_mercado).

with elenco as (

    select * from {{ ref('stg_elenco') }}

),

ultima_extracao as (

    select max(extraction_date) as max_date from elenco

),

atual as (

    select e.*
    from elenco e
    inner join ultima_extracao u
        on e.extraction_date = u.max_date

)

select
    posicao,
    count(*)                          as qtd_jogadores,
    sum(valor_mercado_num)            as valor_total,
    round(avg(valor_mercado_num), 2)  as valor_medio,
    max(valor_mercado_num)            as valor_maximo
from atual
group by posicao
order by valor_total desc
