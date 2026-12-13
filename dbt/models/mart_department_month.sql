select department, month, count(*) as requests,
       sum(iff(closed_by_cutoff,1,0)) as closed_by_cutoff,
       sum(iff(not_closed_by_cutoff,1,0)) as not_closed_by_cutoff,
       sum(iff(closure_unknown,1,0)) as closure_unknown,
       sum(iff(sla_eligible,1,0)) as sla_eligible,
       sum(iff(sla_met,1,0)) as sla_met,
       sum(iff(sla_missed,1,0)) as sla_missed,
       sum(iff(overdue_backlog,1,0)) as overdue_backlog,
       sum(iff(aged_backlog_30d,1,0)) as aged_backlog_30d,
       sum(iff(mature_30d,1,0)) as mature_30d,
       sum(iff(closed_30d,1,0)) as closed_30d
from {{ ref('stg_requests') }}
group by department, month
