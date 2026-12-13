# Snowflake and dbt

The Snowflake implementation loads the same normalized case projection used by Databricks. dbt builds one staging model and three reporting marts, with six data tests covering uniqueness, required fields, partitions and reconciliation.

## Cloud configuration

- Use an authorized setup role and a writable Snowflake warehouse. The load script uses `COMPUTE_WH`.
- Generate and compress the private projection as described in the [Databricks notebook](../databricks/Boston_311_Lakehouse.ipynb).
- Execute the initialization statements in `load_snowflake.sql`, stage `Boston_311_private_fact.csv.gz` in `BOSTON_311_ANALYTICS.RAW.PRIVATE_INPUT`, then execute the `COPY INTO` statement. The file is not included in the public repository.
- Configure a local dbt profile named `boston311` with authorized Snowflake credentials and a writable target schema. Set `BOSTON311_DATABASE` to `BOSTON_311_ANALYTICS` and `BOSTON311_SOURCE_SCHEMA` to `RAW`.

From the repository root, run:

```bash
dbt build --project-dir dbt --profiles-dir <your-local-profile-directory>
```

Replace the profile directory placeholder with the actual local directory. Keep credentials, raw data and detailed aggregates private. Install dbt Core and the Snowflake adapter separately in a compatible environment.

## Execution evidence

The original build completed four models and six tests successfully (PASS=10, WARN=0, ERROR=0, SKIP=0).

- [Build output](../screenshots/dbt-build.png)
- [Model lineage](../screenshots/dbt-lineage.png)
- [Mart reconciliation](../docs/snowflake_mart_reconciliation.csv)
