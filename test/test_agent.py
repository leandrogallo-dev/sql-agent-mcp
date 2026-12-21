from app.agent.graph import agent_app

res = agent_app.invoke({
    'question': '¿Cuántos clientes hay en cada ciudad?',
    'max_attempts': 3,
})

print('INTENTOS:', res['attempts'])
print('SQL EJECUTADO:', res['sql_query'])
print('ERROR FINAL:', res['error'])
print('RESPUESTA:\n', res['answer'])

# python -m test.test_agent