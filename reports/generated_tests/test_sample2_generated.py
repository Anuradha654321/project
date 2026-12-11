"""Contract tests generated for sample2.py by the code-quality utility.

Each test asserts that a public definition still exists. Regenerate with main.py
instead of editing this file by hand.
"""
import importlib.util
import inspect
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / '../../sample_files/sample2.py').resolve()
_spec = importlib.util.spec_from_file_location('analysed_module', SOURCE)
target = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(target)


def _params(obj):
    return list(inspect.signature(obj).parameters)


def test_Order_class_exists():
    assert inspect.isclass(target.Order)


def test_apply_discount_signature():
    assert callable(target.apply_discount)
    assert _params(target.apply_discount) == ['amount', 'percent']


def test_build_invoice_signature():
    assert callable(target.build_invoice)
    assert _params(target.build_invoice) == ['customer', 'items', 'tax', 'discount', 'currency', 'notes', 'priority']


def test_format_money_signature():
    assert callable(target.format_money)
    assert _params(target.format_money) == ['value', 'symbol']


def test_fetch_status_signature():
    assert callable(target.fetch_status)
    assert _params(target.fetch_status) == ['order_id']


def test_OrderBook_class_exists():
    assert inspect.isclass(target.OrderBook)


def test_OrderBook_add_signature():
    assert callable(target.OrderBook.add)
    assert _params(target.OrderBook.add) == ['self', 'order']


def test_OrderBook_total_signature():
    assert callable(target.OrderBook.total)
    assert _params(target.OrderBook.total) == ['self']
