{% snapshot snap_customer %}
{{ config(
    target_schema='snapshots',
    unique_key='customer_id',
    strategy='check',
    check_cols=['plan_code', 'customer_status', 'segment', 'region'],
    hard_deletes='ignore'
) }}

    select
        customer_id,
        customer_name,
        segment,
        region,
        plan_code,
        customer_status,
        is_synthetic
    from {{ ref('stg_saas__customers') }}

{% endsnapshot %}
