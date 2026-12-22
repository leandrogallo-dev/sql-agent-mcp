from app.agent.graph import agent_app

res = agent_app.invoke({
    'question': '¿Cuántos clientes hay en cada ciudad?',
    'max_attempts': 3,
})

print('INTENTOS:', res['attempts'])
print('SQL EJECUTADO:', res['sql_query'])
print('ERROR FINAL:', res['error'])
print('RESPUESTA:\n', res['answer'])

# out (muy buena respueta):
# [+] MCP Server -> ok query. 
# INTENTOS: 1
# SQL EJECUTADO: SELECT city, COUNT(*) AS num_customers FROM customers GROUP BY city
# ERROR FINAL: None
# RESPUESTA:
#  In Mendoza: 1 customer  
# In Rosario: 1 customer  
# In Córdoba: 1 customer  
# In Buenos Aires: 1 customer  
# In Tandil: 1 customer

# python -m test.test_agent