-- Synthetic MRR components must add back to ending MRR at the customer-month grain.
select
    customer_id,
    month_start,
    ending_mrr,
    starting_mrr,
    new_mrr,
    expansion_mrr,
    contraction_mrr,
    churned_mrr
from {{ ref('fact_mrr_month') }}
where abs(
    ending_mrr - (starting_mrr + new_mrr + expansion_mrr - contraction_mrr - churned_mrr)
) > 0.001
or abs(retained_mrr - (ending_mrr - new_mrr)) > 0.001
