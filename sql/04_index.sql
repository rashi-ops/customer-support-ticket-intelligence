create index id_tickets_customer_id on tickets(customer_id);

explain analyze
select * from tickets where customer_id = 42;

create index idx_tickets_status_created on tickets(status, created_at);

explain analyze
select *
from tickets
where status = 'open'
order by created_at desc
limit 20;

create index idx_tickets_agent_id on tickets(agent_id);
explain analyze 
select * from tickets where agent_id = 15;

-- after indexing agent_id:
-- Index scan using idx_tickets_agent_id 
-- execution time : 0.104 ms.which is very less than that of before creating index(1.772 ms.)
 















