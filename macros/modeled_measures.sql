{% macro modeled_flight_hours(setting_expr) %}
cast(round(
    1.5 + 6.5 * least(1.0, greatest(0.0, {{ setting_expr }} / 42.0)),
    4
) as double)
{% endmacro %}

{% macro synthetic_repair_days(asset_id_expr) %}
(
    {{ var('synthetic_repair_day_min') }}
    + mod({{ hex_nibble(asset_id_expr, 3) }}, {{ var('synthetic_repair_day_span') }})
)
{% endmacro %}

{% macro health_index_expr() %}
cast(round(
    1.0 - least(
        1.5,
        greatest(
            0.0,
            (
                coalesce((s_02 - baseline_s_02) / nullif(abs(baseline_s_02), 0), 0)
                + coalesce((s_03 - baseline_s_03) / nullif(abs(baseline_s_03), 0), 0)
                + coalesce((s_04 - baseline_s_04) / nullif(abs(baseline_s_04), 0), 0)
                + coalesce((s_11 - baseline_s_11) / nullif(abs(baseline_s_11), 0), 0)
                + coalesce((s_15 - baseline_s_15) / nullif(abs(baseline_s_15), 0), 0)
                + coalesce((s_17 - baseline_s_17) / nullif(abs(baseline_s_17), 0), 0)
                + coalesce((baseline_s_07 - s_07) / nullif(abs(baseline_s_07), 0), 0)
                + coalesce((baseline_s_12 - s_12) / nullif(abs(baseline_s_12), 0), 0)
                + coalesce((baseline_s_20 - s_20) / nullif(abs(baseline_s_20), 0), 0)
                + coalesce((baseline_s_21 - s_21) / nullif(abs(baseline_s_21), 0), 0)
            ) / 10.0
        )
    ),
    6
) as double)
{% endmacro %}
