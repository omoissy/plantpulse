select
    runs.zip_sha256,
    pins.zip_sha256 as expected_zip_sha256,
    runs.synthetic_seed
from {{ ref('stg_saas__pipeline_run') }} as runs
cross join {{ ref('expected_source_pin') }} as pins
where
    runs.zip_sha256 <> pins.zip_sha256
    or runs.synthetic_seed <> pins.synthetic_seed
    or runs.is_synthetic_saas <> true
