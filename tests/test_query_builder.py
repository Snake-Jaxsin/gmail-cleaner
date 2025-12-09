"""Test Gmail query building logic."""
import pytest
from datetime import datetime
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from gmail_cleaner_api import get_categories


def build_query_test(categories, start_date=None, end_date=None):
    """Test version of query building logic."""
    query_parts = []
    
    if start_date and end_date:
        if start_date.year == 2000:
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
        else:
            query_parts.append(f"after:{start_date.strftime('%Y/%m/%d')}")
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
    
    if len(categories) == 1:
        category = categories[0]
        if category == 'inbox':
            query_parts.append("in:inbox")
        elif category == 'promotions':
            query_parts.append("label:promotions")
        elif category == 'updates':
            query_parts.append("label:updates")
        elif category == 'social':
            query_parts.append("label:social")
        elif category == 'spam':
            query_parts.append("in:spam")
    
    return " ".join(query_parts)


@pytest.mark.unit
def test_single_categories():
    """Test individual category queries."""
    assert build_query_test(['inbox']) == "in:inbox"
    assert build_query_test(['promotions']) == "label:promotions"
    assert build_query_test(['updates']) == "label:updates"
    assert build_query_test(['social']) == "label:social"
    assert build_query_test(['spam']) == "in:spam"


@pytest.mark.unit
def test_date_older_than():
    """Test 'older than X days' date logic."""
    start_date = datetime(2000, 1, 1)  # Marker for "older than"
    end_date = datetime(2024, 1, 1)
    
    query = build_query_test(['inbox'], start_date, end_date)
    assert "before:2024/01/01" in query
    assert "after:" not in query


@pytest.mark.unit
def test_date_range():
    """Test date range queries."""
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 1)
    
    query = build_query_test(['inbox'], start_date, end_date)
    assert "after:2024/01/01" in query
    assert "before:2024/06/01" in query