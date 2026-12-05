select
    cast(run_id as varchar) as run_id,
    cast(ingested_at as timestamp) as ingested_at,
    cast(zip_sha256 as varchar) as zip_sha256,
    cast(zip_md5 as varchar) as zip_md5,
    cast(source_url as varchar) as source_url,
    cast(synthetic_seed as integer) as synthetic_seed,
    cast(git_commit as varchar) as git_commit,
    cast(is_synthetic_saas as boolean) as is_synthetic_saas
from {{ source('saas', 'pipeline_run') }}
