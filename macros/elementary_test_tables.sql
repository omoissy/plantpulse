{# Elementary writes per-test monitoring tables with create_or_replace and
   reads them from on-run-end. DuckDB keeps that create inside the test
   transaction and rolls it back when the test node ends, so the hook cannot
   see the table. Commit the create on DuckDB, the same way Redshift does. #}
{% macro duckdb__create_or_replace(
    temporary, relation, sql_query, expiration_hours=none
) %}
    {% do elementary.edr_create_table_as(
        temporary,
        relation,
        sql_query,
        should_commit=false,
        expiration_hours=expiration_hours,
    ) %}
    {# dbt does not mark this connection's transaction open, so adapter.commit()
       is a no-op. DuckDB still has an implicit transaction, and the test
       connection's later ROLLBACK drops the monitoring table. Commit in SQL. #}
    {% if not temporary %}
        {# Two reads share an id only inside an explicit transaction.
           Autocommit gives each read a new id, and COMMIT would raise. #}
        {% set first_txn = elementary.run_query("select current_transaction_id() as txn_id") %}
        {% set second_txn = elementary.run_query("select current_transaction_id() as txn_id") %}
        {% if first_txn.rows[0][0] == second_txn.rows[0][0] %}
            {% do elementary.run_query("commit") %}
        {% endif %}
    {% endif %}
{% endmacro %}
