SELECT COUNT(*) FROM categories;

-- to verify the data insertion
SELECT 'customers' AS table_name, COUNT(*) FROM customers
UNION ALL SELECT 'agents', COUNT(*) FROM agents
UNION ALL SELECT 'categories', COUNT(*) FROM categories
UNION ALL SELECT 'tickets', COUNT(*) FROM tickets
UNION ALL SELECT 'ticket_analysis', COUNT(*) FROM ticket_analysis
UNION ALL SELECT 'ticket_events', COUNT(*) FROM ticket_events
UNION ALL SELECT 'knowledge_base', COUNT(*) FROM knowledge_base;