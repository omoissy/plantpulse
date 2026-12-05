{% macro hex_nibble(asset_id_expr, position) %}
(position(substr(md5({{ asset_id_expr }}), {{ position }}, 1) in '0123456789abcdef') - 1)
{% endmacro %}

{% macro asset_start_offset_days(asset_id_expr) %}
mod(
    {{ hex_nibble(asset_id_expr, 1) }} * 16 + {{ hex_nibble(asset_id_expr, 2) }},
    {{ var('asset_start_spread_days') }}
)
{% endmacro %}

{% macro add_days(date_expr, days_expr) %}
    {%- if target.type == 'snowflake' -%}
        dateadd(day, {{ days_expr }}, {{ date_expr }})
    {%- else -%}
        cast({{ date_expr }} + ({{ days_expr }}) * interval 1 day as date)
    {%- endif -%}
{% endmacro %}

{% macro cycle_date(asset_id_expr, cycle_expr) %}
{{ add_days(
    "cast('" ~ var('calendar_anchor') ~ "' as date)",
    asset_start_offset_days(asset_id_expr) ~ " + (" ~ cycle_expr ~ " - 1)"
) }}
{% endmacro %}

{% macro to_date_key(date_expr) %}
    {%- if target.type == 'snowflake' -%}
        cast(to_char({{ date_expr }}, 'YYYYMMDD') as integer)
    {%- else -%}
        cast(strftime({{ date_expr }}, '%Y%m%d') as integer)
    {%- endif -%}
{% endmacro %}

{% macro day_name(date_expr) %}
    {%- if target.type == 'snowflake' -%}
        trim(to_char({{ date_expr }}, 'DY'))
    {%- else -%}
        strftime({{ date_expr }}, '%A')
    {%- endif -%}
{% endmacro %}

{% macro is_weekend(date_expr) %}
    {%- if target.type == 'snowflake' -%}
        dayofweek({{ date_expr }}) in (0, 6)
    {%- else -%}
        cast(strftime({{ date_expr }}, '%w') as integer) in (0, 6)
    {%- endif -%}
{% endmacro %}
