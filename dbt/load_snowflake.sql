-- Warehouse initialization and staged data ingestion.
-- Prerequisites: authorized setup role and the compressed projection in PRIVATE_INPUT before COPY INTO.
USE WAREHOUSE COMPUTE_WH;
CREATE DATABASE IF NOT EXISTS BOSTON_311_ANALYTICS;
CREATE SCHEMA IF NOT EXISTS BOSTON_311_ANALYTICS.RAW;
CREATE SCHEMA IF NOT EXISTS BOSTON_311_ANALYTICS.ANALYTICS;
CREATE STAGE IF NOT EXISTS BOSTON_311_ANALYTICS.RAW.PRIVATE_INPUT;
CREATE TABLE IF NOT EXISTS BOSTON_311_ANALYTICS.RAW.FACT_REQUESTS (
 case_id varchar, opened timestamp_ntz, target timestamp_ntz, closed timestamp_ntz,
 department varchar, neighborhood varchar, service_type varchar, month varchar, close_hours float,
 closed_by_cutoff boolean, not_closed_by_cutoff boolean, closure_unknown boolean,
 sla_eligible boolean, sla_met boolean, sla_missed boolean, overdue_backlog boolean,
 aged_backlog_30d boolean, mature_30d boolean, closed_30d boolean
);
COPY INTO BOSTON_311_ANALYTICS.RAW.FACT_REQUESTS
FROM @BOSTON_311_ANALYTICS.RAW.PRIVATE_INPUT FILES=('Boston_311_private_fact.csv.gz')
FILE_FORMAT=(TYPE=CSV COMPRESSION=GZIP SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"' EMPTY_FIELD_AS_NULL=TRUE ESCAPE_UNENCLOSED_FIELD=NONE ERROR_ON_COLUMN_COUNT_MISMATCH=TRUE)
ON_ERROR=ABORT_STATEMENT;
