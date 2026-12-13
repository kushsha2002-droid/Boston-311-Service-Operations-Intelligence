with base as (select count(*) as n from {{ ref('stg_requests') }}),
checks as (
 select 'department_month' as mart, sum(requests) as n from {{ ref('mart_department_month') }}
 union all select 'neighborhood', sum(requests) from {{ ref('mart_neighborhood') }}
 union all select 'service', sum(requests) from {{ ref('mart_service') }}
)
select checks.* from checks cross join base where checks.n is null or checks.n != base.n
