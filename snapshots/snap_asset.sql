{% snapshot snap_asset %}
{{ config(
    target_schema='snapshots',
    unique_key='asset_id',
    strategy='check',
    check_cols=['asset_status', 'cycle_count'],
    hard_deletes='ignore'
) }}

    select
        asset_id,
        dataset,
        split,
        asset_status,
        cycle_count
    from {{ ref('int_asset_status') }}

{% endsnapshot %}
