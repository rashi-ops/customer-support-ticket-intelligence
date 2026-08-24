-- VIEWS FOR POWER BI

select * from tickets limit 1;
select * from ticket_analysis limit 1;
select * from categories;
select * from agents limit 1;
select * from ticket_events limit 1;

select 
t.category_id,
count(*) as cnt_open_tickets,
avg(a.sentiment_score) as avg_sentiment_score
from tickets t
join ticket_analysis a
on t.ticket_id = a.ticket_id 
where t.status = 'open'
group by t.category_id;

-- after creating view for what's frustrating people right now, by category :
create view open_tickets_summary as 
select 
t.category_id,
count(*) as cnt_open_tickets,
avg(a.sentiment_score) as avg_sentiment_score
from tickets t
join ticket_analysis a
on t.ticket_id = a.ticket_id 
where t.status = 'open'
group by t.category_id;

-- testing view :
select * from open_tickets_summary;

-- view 2: category volume trend over time 
create view category_volume_trend as
select
t.category_id,
c.category_name,
date_trunc('month', t.created_at) as month,
count(*) as category_volume
from tickets t
join categories c
on t.category_id = c.category_id
group by t.category_id,month,c.category_name
order by t.category_id, month;

--testing the view 2:
select * from category_volume_trend;

-- view 3 : resolution time by agent
create view agent_resolution_performance as 
select
t.agent_id,
a.name,
avg( extract(epoch from (t.resolved_at - t.created_at)) / 3600) as resolution_time 
from tickets t
join agents a 
on t.agent_id = a.agent_id 
where t.resolved_at is not null
group by t.agent_id,a.name
order by t.agent_id;

-- testign view 3:
select * from agent_resolution_performance;

-- create or replace 

-- most tickets by category
create or replace view category_totals as
select
t.category_id,
c.category_name,
count(*) as total_tickets
from tickets t
join categories c
on t.category_id = c.category_id
group by t.category_id, c.category_name
order by total_tickets desc;


-- new tickets entering the system per month: MONTHLY TICKET INLFOW
create or replace view monthly_ticket_inflow as
select
count(*) as no_of_open_tkts,
date_trunc('month',event_time) as month
from ticket_events
where event_type = 'created'
group by month;

-- overall backlog trend :
CREATE OR REPLACE VIEW cumulative_tickets_created AS
SELECT
    DATE_TRUNC('month', event_time) AS month,
    COUNT(*) AS new_tickets_this_month,
    SUM(COUNT(*)) OVER (ORDER BY DATE_TRUNC('month', event_time)) AS running_total_backlog
FROM ticket_events
WHERE event_type = 'created'
GROUP BY DATE_TRUNC('month', event_time)
ORDER BY month;

/*
Ticket inflow has remained consistent at roughly 500 tickets per month over the past year, with no sustained upward or downward trend 
,suggesting the support team's workload volume has been stable rather than growing, which is useful context for capacity planning.*/


-- Total Unresolved Tickets (Open + In Progress):
CREATE OR REPLACE VIEW unresolved_ticket_backlog AS
WITH monthly_created AS (
    SELECT DATE_TRUNC('month', event_time) AS month, 
    COUNT(*) AS created_count
    FROM ticket_events
    WHERE event_type = 'created'
    GROUP BY DATE_TRUNC('month', event_time)
),
monthly_resolved AS (
    SELECT DATE_TRUNC('month', event_time) AS month, COUNT(*) AS resolved_count
    FROM ticket_events
    WHERE event_type = 'status_change' AND new_value IN ('resolved', 'closed')
    GROUP BY DATE_TRUNC('month', event_time)
)
SELECT
    c.month,
    c.created_count,
    COALESCE(r.resolved_count, 0) AS resolved_count,
    SUM(c.created_count - COALESCE(r.resolved_count, 0)) OVER (ORDER BY c.month) AS net_backlog
FROM monthly_created c
LEFT JOIN monthly_resolved r ON c.month = r.month
ORDER BY c.month;


/*
Net backlog grew from 111 to 1756 over the observed period, indicating ticket creation has consistently outpaced resolution
,a genuine capacity signal worth flagging to leadership*/


-- Ticket count per agent 
CREATE or replace  view agent_ticket_load AS
SELECT
    a.agent_id,
    a.name,
    a.team,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE t.status = 'open') AS open_tickets
FROM tickets t
JOIN agents a ON t.agent_id = a.agent_id
GROUP BY a.agent_id, a.name, a.team
ORDER BY open_tickets DESC;

-- Team-level Pressure:
CREATE or replace VIEW team_ticket_load AS
SELECT
    a.team,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE t.status = 'open') AS open_tickets,
    COUNT(DISTINCT a.agent_id) AS agent_count,
    ROUND(COUNT(*) FILTER (WHERE t.status = 'open')::numeric / COUNT(DISTINCT a.agent_id), 2) AS open_tickets_per_agent
FROM tickets t
JOIN agents a ON t.agent_id = a.agent_id
GROUP BY a.team
ORDER BY open_tickets DESC;

/*
Workload is evenly distributed across teams so ,no single team is meaningfully overloaded relative to the others 
which suggests that current staffing allocation is balanced*/


-- Ticket volume AND service speed by plan_tier
CREATE or replace VIEW plan_tier_service_levels AS
SELECT
    c.plan_tier,
    COUNT(*) AS total_tickets,
    COUNT(*) FILTER (WHERE t.status = 'open') AS open_tickets,
    ROUND(AVG(EXTRACT(EPOCH FROM (t.resolved_at - t.created_at)) / 3600)::numeric, 2) AS avg_resolution_hours
FROM tickets t
JOIN customers c ON t.customer_id = c.customer_id
WHERE t.resolved_at IS NOT NULL
GROUP BY c.plan_tier
ORDER BY avg_resolution_hours;


/*
Enterprise customers do NOT get meaningfully faster service than Free customers in this data.
Resolution time shows no meaningful variation by customer plan tier (48-49 hours across Free, Premium, and Enterprise), 
indicating support prioritization is not currently tied to account value in this dataset. In a real production system, 
this would be worth validating against actual SLA policy.*/

-- Repeat contact / high-ticket-count customers (churn risk):
CREATE or replace VIEW repeat_contact_customers AS
SELECT
    c.customer_id,
    c.name,
    c.plan_tier,
    COUNT(*) AS ticket_count
FROM tickets t
JOIN customers c ON t.customer_id = c.customer_id
GROUP BY c.customer_id, c.name, c.plan_tier
HAVING COUNT(*) >= 3
ORDER BY ticket_count DESC;


-- Time spent in each stage:
CREATE VIEW ticket_stage_durations AS
SELECT
    ticket_id,
    event_type,
    old_value AS stage,
    event_time,
    LAG(event_time) OVER (PARTITION BY ticket_id ORDER BY event_time) AS previous_event_time,
    ROUND(EXTRACT(EPOCH FROM (event_time - LAG(event_time) OVER (PARTITION BY ticket_id ORDER BY event_time))) / 3600, 2) AS hours_in_stage
FROM ticket_events
ORDER BY ticket_id, event_time;

-- Average time per stage:
CREATE OR REPLACE VIEW avg_time_per_stage AS
SELECT stage, ROUND(AVG(hours_in_stage), 2) AS avg_hours_in_stage
FROM ticket_stage_durations
WHERE hours_in_stage IS NOT NULL
  AND ticket_id != 5  -- excluded: manually triggered during trigger-testing, not representative of real data
GROUP BY stage
ORDER BY avg_hours_in_stage DESC;

/*
Tickets spend an average of 47 hours in the 'in_progress' stage before resolution, compared to just 1 hour in the initial 'open' stage 
— indicating the primary bottleneck is active work/troubleshooting time, not initial triage delay. No legitimate 'closed→reopened' transitions 
exist in the dataset, confirming tickets do not cycle back once resolved.*/


-- does a particular issue type disproportionately come through one channel?
create or replace VIEW channel_category_crosstab AS
SELECT
    c.category_name,
    t.channel,
    COUNT(*) AS ticket_count
FROM tickets t
JOIN categories c ON t.category_id = c.category_id
GROUP BY c.category_name, t.channel
ORDER BY c.category_name, ticket_count DESC;


/*
No channel shows a meaningful skew toward any particular issue category . ticket distribution across channels is essentially uniform, 
which is expected given random channel assignment in the underlying data*/
--testing
select * from channel_category_crosstab;
select count(*) from tickets where status = 'open';
SELECT status, COUNT(*) FROM tickets GROUP BY status;


