"""Test date parsing and calculation logic."""
import pytest
from datetime import datetime, timedelta
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'scripts'))

from gmail_cleaner_api import parse_date


@pytest.mark.unit
def test_parse_date_formats():
    """Test various date format parsing."""
    # Test MM-DD-YY format
    result = parse_date("12-25-24")
    assert result.year == 2024
    assert result.month == 12
    assert result.day == 25
    
    # Test MM-DD-YYYY format
    result = parse_date("01-15-2024")
    assert result.year == 2024
    assert result.month == 1
    assert result.day == 15
    
    # Test MM/DD/YYYY format
    result = parse_date("06/30/2024")
    assert result.year == 2024
    assert result.month == 6
    assert result.day == 30


@pytest.mark.unit
def test_invalid_date():
    """Test invalid date handling."""
    with pytest.raises(ValueError):
        parse_date("invalid-date")
    
    with pytest.raises(ValueError):
        parse_date("13/45/2024")  # Invalid month/day


@pytest.mark.unit
def test_older_than_calculation():
    """Test 'older than X days' calculation."""
    now = datetime.now()
    days_ago_30 = now - timedelta(days=30)
    
    # Simulate the "older than 30 days" logic
    cutoff_date = now - timedelta(days=30)
    
    assert cutoff_date.date() == days_ago_30.date()
    assert cutoff_date < now