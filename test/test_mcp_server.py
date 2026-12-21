from app.mcp_server import get_schema, run_readonly_sql

print('=== SCHEMA ===')
print(get_schema())

print('\n=== QUERY VÁLIDA ===')
print(run_readonly_sql("SELECT city, COUNT(*) AS clientes FROM customers GROUP BY city"))

print('\n=== QUERY BLOQUEADA ===')
print(run_readonly_sql('DROP TABLE orders'))

# python -m test.test_mcp_server