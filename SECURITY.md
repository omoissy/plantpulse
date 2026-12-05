# Security

PlantPulse does not take a secret for the default DuckDB path.

Snowflake credentials are environment variables read by `profiles.yml`:

- `SNOWFLAKE_ACCOUNT`
- `SNOWFLAKE_USER`
- `SNOWFLAKE_PASSWORD`
- `SNOWFLAKE_ROLE`
- `SNOWFLAKE_DATABASE`
- `SNOWFLAKE_WAREHOUSE`
- `SNOWFLAKE_SCHEMA` (optional, default `ANALYTICS`)

Do not commit `.env` files, warehouse files, or the NASA download. The
synthetic customers are fictional and are not a list of real operators.
