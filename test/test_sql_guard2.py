import pytest
from app.services.sql_guard import validate_query


def test_allows_simple_select_and_adds_limit():
    result = validate_query("SELECT name, city FROM customers")
    assert result == "SELECT name, city FROM customers LIMIT 100"


def test_preserves_existing_limit():
    result = validate_query("SELECT * FROM orders LIMIT 5;")
    assert result == "SELECT * FROM orders LIMIT 5"


def test_allows_cte_with():
    q = "WITH top AS (SELECT * FROM orders) SELECT * FROM top"
    result = validate_query(q)
    assert result.startswith("WITH top")
    assert result.endswith("LIMIT 100")


@pytest.mark.parametrize(
    "bad_query",
    [
        "",
        "DROP TABLE orders",
        "DELETE FROM customers WHERE id = 1",
        "UPDATE orders SET status = 'cancelled'",
        "INSERT INTO customers (name) VALUES ('x')",
        "SELECT * FROM orders; DROP TABLE customers",
        "SELECT * FROM orders -- comment",
        "SELECT * FROM orders /* comment */",
    ],
)
def test_blocks_unsafe_queries(bad_query):
    with pytest.raises(ValueError):
        validate_query(bad_query)

# con pytest:
# python -m pytest test/test_sql_guard2.py -v