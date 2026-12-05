select
    expected.source_file,
    loaded.sha256 as loaded_sha256,
    expected.sha256 as expected_sha256,
    loaded.row_count as loaded_rows,
    expected.row_count as expected_rows
from {{ ref('expected_cmapss_files') }} as expected
left join {{ ref('stg_cmapss__files') }} as loaded
    on expected.source_file = loaded.source_file
where
    loaded.source_file is null
    or loaded.sha256 <> expected.sha256
    or loaded.byte_count <> expected.byte_count
    or (
        expected.row_count is not null
        and loaded.row_count <> expected.row_count
    )
