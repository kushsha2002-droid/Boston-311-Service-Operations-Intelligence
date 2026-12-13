select case_id::varchar as case_id, department::varchar as department,
       neighborhood::varchar as neighborhood, service_type::varchar as service_type,
       month::varchar as month, try_to_double(close_hours::varchar) as close_hours,
       closed_by_cutoff::boolean as closed_by_cutoff, not_closed_by_cutoff::boolean as not_closed_by_cutoff,
       closure_unknown::boolean as closure_unknown, sla_eligible::boolean as sla_eligible,
       sla_met::boolean as sla_met, sla_missed::boolean as sla_missed, overdue_backlog::boolean as overdue_backlog,
       aged_backlog_30d::boolean as aged_backlog_30d, mature_30d::boolean as mature_30d, closed_30d::boolean as closed_30d
from {{ source('boston311_raw','fact_requests') }}
