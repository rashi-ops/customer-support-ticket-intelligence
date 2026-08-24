create table Customers(
	customer_id serial primary key,
	name varchar(100) not null,
	email varchar(150) unique not null ,
	plan_tier varchar(20),
	signup_date date,
	check(plan_tier in ('free','premium','enterprise'))
);

select * from Customers;

create table Tickets(
	ticket_id serial primary key,
	customer_id INT ,
	agent_id INT ,
	category_id int ,
	subject varchar(50) not null,
	description text,
	status varchar(20) default 'open',
	priority varchar(20),
	created_at timestamp default current_timestamp,
	updated_at timestamp,
	resolved_at timestamp,
	channel varchar(50) not null,
	check(status in ('open', 'in_progress', 'resolved', 'closed')),
	check(priority in ('low', 'medium', 'high', 'urgent'))
);

create table agents(
	agent_id serial primary key,
	name varchar(100) not null,
	team varchar(20),
	hire_date date not null,
	check(team in ('billing', 'technical', 'general', 'escalations'))
);

create table categories(
	category_id serial primary key,
	category_name varchar(100) not null
);


ALTER TABLE Tickets
ADD CONSTRAINT fk_tickets_customer
FOREIGN KEY (customer_id) REFERENCES Customers(customer_id)
on delete restrict;

alter table Tickets
add constraint fk_tickets_agent
foreign key (agent_id) references agents(agent_id)
ON DELETE SET NULL;

alter table Tickets
add constraint fk_tickets_category
foreign key (category_id) references categories(category_id)
ON DELETE SET NULL;


SELECT
    tc.constraint_name, tc.table_name, kcu.column_name,
    ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_name = 'tickets';


create table ticket_analysis(
	ticket_id int primary key,
	sentiment_score float
);

create table ticket_events(
	event_id serial primary key,
	ticket_id int,
	event_type varchar(20),
	event_time timestamp,
	old_value varchar(20),
	new_value varchar(20),
	actor varchar(20)
);

create table knowledge_base(
article_id serial primary key,
title varchar(100),
content text,
category_id int 
);


alter table ticket_analysis
add constraint fk_ticket_analysis
foreign key (ticket_id) references tickets(ticket_id)
on delete cascade;

alter table ticket_events
add constraint fk_ticket_events
foreign key (ticket_id) references tickets(ticket_id)
on delete cascade;


alter table knowledge_base
add constraint fk_knowledge_base_category
foreign key (category_id) references categories(category_id)
on delete set null;


SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

ALTER TABLE tickets ALTER COLUMN subject TYPE VARCHAR(150);







































