{#
    Por padrão, o dbt concatena o schema do profile (ex: "public") com o
    schema customizado definido em dbt_project.yml (ex: "marts"), gerando
    "public_marts" em vez de só "marts".

    Essa macro sobrescreve esse comportamento padrão do dbt para usar
    exatamente o nome do schema customizado, sem concatenar.
    Referência: https://docs.getdbt.com/docs/build/custom-schemas
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
