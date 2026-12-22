from app.services.sql_guard import validate_query

try:
    print('[+] OKOK: \n\t', validate_query('SELECT name, city FROM customers'))
except ValueError as err:
    print(err)

for bad in [
    'DROP TABLE orders;',
    'SELECT * FROM orders; DELETE FROM customers',
    'UPDATE orders SET status = \'completed\''
]:
    try:
        validate_query(bad)
    except ValueError as e:
        print('[x] BLOQUEADA:', bad, '\n\t', e)

# python -m test.test_sql_guard1