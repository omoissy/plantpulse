select
    cast(source_file as varchar) as source_file,
    cast(sha256 as varchar) as sha256,
    cast(byte_count as bigint) as byte_count,
    cast(row_count as bigint) as row_count,
    cast(ingested_at as timestamp) as ingested_at
from {{ source('cmapss', 'cmapss_files') }}
