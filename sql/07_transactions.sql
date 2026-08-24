-- TRANSACTIONS : 

-- Transferring a ticket from one agent to another, log a note into ticket_events
begin;

update tickets  
set agent_id = 76
where ticket_id = 10;

insert into agents(team,name,hire_date) values('accounting','lisa rosefield','2024-12-10'); 

rollback;
	
SELECT ticket_id, agent_id FROM tickets WHERE ticket_id = 10;

select ticket_id,category_id,description from tickets limit 5;


select * from tickets limit 1;

