-- Staging: elenco vindo do scraper do Transfermarkt (valor de mercado)

with source as (

    select
        elem as payload,
        extraction_date
    from raw.raw_elenco_valor_mercado,
        jsonb_array_elements(payload) as elem

),

renamed as (

    select
        payload ->> 'nome'                              as nome_jogador,
        payload ->> 'posicao'                            as posicao,
        -- o Transfermarkt às vezes retorna "22/07/1990 (36)" na coluna de
        -- idade (data de nascimento + idade entre parênteses) e às vezes
        -- só o número puro; esta expressão cobre os dois formatos
        coalesce(
            nullif(substring(payload ->> 'idade' from '\((\d+)\)'), ''),
            nullif(substring(payload ->> 'idade' from '^(\d+)$'), '')
        )::int as idade,
        payload ->> 'nacionalidade'                       as nacionalidade,
        payload ->> 'valor_mercado'                       as valor_mercado_raw,
        -- normaliza formatos como "€5.00 mi.", "R$ 1,20 mi." para número
        -- (extrai só o primeiro token numérico e troca vírgula por ponto
        -- decimal antes de converter)
        nullif(
            replace((regexp_match(payload ->> 'valor_mercado', '(\d+[.,]?\d*)'))[1], ',', '.'),
            ''
        )::numeric as valor_mercado_num,
        (payload ->> 'extraido_em')::timestamptz         as extraido_em,
        extraction_date

    from source

)

select * from renamed
