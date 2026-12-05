{% test valid_half_open_range(model, start_column, end_column) %}
select
    {{ start_column }} as range_start,
    {{ end_column }} as range_end
from {{ model }}
where {{ end_column }} <= {{ start_column }}
{% endtest %}
