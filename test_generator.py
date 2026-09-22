import pandas as pd
from src.generator.generate_data import generate_customers, generate_loans


def test_customer_ranges():
    c = generate_customers()
    assert c["credit_score"].between(300, 850).all()
    assert (c["annual_income"] > 0).all()


def test_loans_reference_customers():
    c = generate_customers()
    loans, _ = generate_loans(c)
    assert set(loans["customer_id"]).issubset(set(c["customer_id"]))
