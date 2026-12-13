select * from {{ ref('stg_requests') }}
where closed_by_cutoff is null or not_closed_by_cutoff is null or closure_unknown is null
   or sla_eligible is null or sla_met is null or sla_missed is null
   or iff(closed_by_cutoff,1,0)+iff(not_closed_by_cutoff,1,0)+iff(closure_unknown,1,0) != 1
   or iff(sla_met,1,0)+iff(sla_missed,1,0) != iff(sla_eligible,1,0)
   or close_hours < 0
