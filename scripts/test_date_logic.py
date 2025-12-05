#!/usr/bin/env python3
"""
Test script to verify Gmail query date logic
"""
from datetime import datetime, timedelta

def build_query_test(categories, start_date=None, end_date=None):
    """Test version of build_query function"""
    query_parts = []
    
    # Date range filter (if provided) - FIXED LOGIC
    if start_date and end_date:
        # For emails older than X days, we want emails BEFORE the cutoff date
        if start_date.year == 2000:  # This indicates "older than" or "up to" logic
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
        else:
            # For date ranges, use both after and before
            query_parts.append(f"after:{start_date.strftime('%Y/%m/%d')}")
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
    
    # Handle multiple Email Categories - CORRECT GMAIL SYNTAX
    if 'all' in categories:
        # No category filter for 'all' - search everything
        pass
    else:
        # Build category filter using correct Gmail syntax
        if len(categories) == 1:
            category = categories[0]
            if category == 'promotions':
                query_parts.append("category:promotions")
            elif category == 'updates':
                query_parts.append("category:updates")
            elif category == 'social':
                query_parts.append("category:social")
            elif category == 'inbox':
                query_parts.append("category:primary")
            elif category == 'spam':
                query_parts.append("in:spam")
        else:
            # Multiple categories - use OR logic with parentheses
            category_parts = []
            for category in categories:
                if category == 'promotions':
                    category_parts.append("category:promotions")
                elif category == 'updates':
                    category_parts.append("category:updates")
                elif category == 'social':
                    category_parts.append("category:social")
                elif category == 'inbox':
                    category_parts.append("category:primary")
                elif category == 'spam':
                    category_parts.append("in:spam")
            
            if category_parts:
                # Gmail OR syntax: (query1 OR query2 OR query3)
                query_parts.append(f"({' OR '.join(category_parts)})")
    
    return " ".join(query_parts)

def test_date_scenarios():
    """Test different date scenarios"""
    print("Gmail Query Date Logic Test")
    print("=" * 50)
    
    # Test 1: Delete emails older than 10 days
    print("\n1. Delete emails older than 10 days:")
    cutoff_date = datetime.now() - timedelta(days=10)
    start_date = datetime(2000, 1, 1)
    end_date = cutoff_date
    query = build_query_test(['inbox'], start_date, end_date)
    print(f"   Query: {query}")
    print(f"   Meaning: Delete inbox emails before {cutoff_date.strftime('%Y/%m/%d')}")
    
    # Test 2: Delete emails older than 20 days
    print("\n2. Delete emails older than 20 days:")
    cutoff_date = datetime.now() - timedelta(days=20)
    start_date = datetime(2000, 1, 1)
    end_date = cutoff_date
    query = build_query_test(['inbox'], start_date, end_date)
    print(f"   Query: {query}")
    print(f"   Meaning: Delete inbox emails before {cutoff_date.strftime('%Y/%m/%d')}")
    
    # Test 3: Delete emails between two dates
    print("\n3. Delete emails between 2024-01-01 and 2024-06-01:")
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 6, 1)
    query = build_query_test(['inbox'], start_date, end_date)
    print(f"   Query: {query}")
    print(f"   Meaning: Delete inbox emails from {start_date.strftime('%Y/%m/%d')} to {end_date.strftime('%Y/%m/%d')}")
    
    # Test 4: Different categories
    print("\n4. Delete promotions older than 30 days:")
    cutoff_date = datetime.now() - timedelta(days=30)
    start_date = datetime(2000, 1, 1)
    end_date = cutoff_date
    query = build_query_test(['promotions'], start_date, end_date)
    print(f"   Query: {query}")
    print(f"   Meaning: Delete promotional emails before {cutoff_date.strftime('%Y/%m/%d')}")
    
    # Test 5: Multiple categories
    print("\n5. Delete promotions and updates older than 7 days:")
    cutoff_date = datetime.now() - timedelta(days=7)
    start_date = datetime(2000, 1, 1)
    end_date = cutoff_date
    query = build_query_test(['promotions', 'updates'], start_date, end_date)
    print(f"   Query: {query}")
    print(f"   Meaning: Delete promotional and update emails before {cutoff_date.strftime('%Y/%m/%d')}")
    
    # Test 6: Single category tests
    print("\n6. Test each category individually:")
    categories_to_test = ['inbox', 'promotions', 'updates', 'social', 'spam']
    for cat in categories_to_test:
        query = build_query_test([cat])
        print(f"   {cat}: {query}")

if __name__ == '__main__':
    test_date_scenarios()