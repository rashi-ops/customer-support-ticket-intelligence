-- TRIGGERS :
-- fn - what should happen
create function set_updated_at()
returns trigger as $$
begin
	new.updated_at = current_timestamp; -- NEW refers to the row being updated in tickets
	return new; -- hands the modified row back to Postgres
end;
$$ language plpgsql;

-- trigger - when/where it fires
create trigger trg_set_updated_at
before update on tickets
for each row 
execute function set_updated_at();

-- testing trigger
update tickets set status = 'closed' where ticket_id =5;
select ticket_id,status,updated_at from tickets where ticket_id = 5;


-- Logging every status change into ticket_events:
-- After a ticket's status is updated, automatically insert a new row into ticket_events recording the old value, the new value, and when it happened.
create or replace function update_tickets()
returns trigger as $$
begin
	if old.status is distinct from new.status 
	then insert into ticket_events(old_value,new_value,ticket_id,event_time,event_type,actor)
							values(old.status,new.status,new.ticket_id,current_timestamp,'status_change','agent');
	end if;
	return new;
end;
$$ language plpgsql;

-- trigger 
create trigger trg_log_status_change
after update on tickets
for each row 
execute function update_tickets();

-- testing trigger for logging
UPDATE tickets SET status = 'open' WHERE ticket_id = 5;

select 
ticket_id,
status,
updated_at
from tickets where ticket_id = 5;

select  * 
from ticket_events 
where ticket_id = 5
order by event_time desc
limit 3;

























