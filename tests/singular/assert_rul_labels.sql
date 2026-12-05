-- Test RUL is the NASA label. Train engines are observed through failure, so the label is absent.
select
    asset_id,
    split,
    label_rul_cycles
from {{ ref('dim_asset') }}
where (
    split = 'test'
    and (label_rul_cycles is null or label_rul_cycles < 0)
)
or (
    split = 'train'
    and label_rul_cycles is not null
)
