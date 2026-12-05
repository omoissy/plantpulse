select
    cast(source_file as varchar) as source_file,
    cast(dataset as varchar) as dataset,
    cast(unit_number as integer) as unit_number,
    cast(dataset as varchar) || '_test_' || cast(unit_number as varchar) as asset_id,
    cast(rul as integer) as label_rul_cycles,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('cmapss', 'rul') }}
