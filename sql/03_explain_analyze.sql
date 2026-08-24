explain analyze
select
category_id,
count(*)
from tickets
group by category_id;


explain analyze
select * from tickets where customer_id = 42;















