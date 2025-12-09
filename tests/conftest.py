"""Pytest configuration and fixtures."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock


@pytest.fixture
def mock_gmail_service():
    """Mock Gmail API service for testing."""
    service = Mock()
    
    # Mock messages().list() response
    list_response = {
        'messages': [
            {'id': 'msg1', 'threadId': 'thread1'},
            {'id': 'msg2', 'threadId': 'thread2'}
        ],
        'resultSizeEstimate': 2
    }
    
    service.users().messages().list.return_value.execute.return_value = list_response
    
    # Mock messages().get() response
    get_response = {
        'id': 'msg1',
        'threadId': 'thread1',
        'labelIds': ['INBOX', 'UNREAD'],
        'payload': {
            'headers': [
                {'name': 'Subject', 'value': 'Test Email'},
                {'name': 'From', 'value': 'test@example.com'},
                {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
            ]
        }
    }
    
    service.users().messages().get.return_value.execute.return_value = get_response
    
    # Mock messages().trash() response
    trash_response = {
        'id': 'msg1',
        'threadId': 'thread1',
        'labelIds': ['INBOX', 'UNREAD', 'TRASH']
    }
    
    service.users().messages().trash.return_value.execute.return_value = trash_response
    
    return service


@pytest.fixture
def sample_dates():
    """Sample dates for testing."""
    return {
        'now': datetime.now(),
        'yesterday': datetime.now() - timedelta(days=1),
        'week_ago': datetime.now() - timedelta(days=7),
        'month_ago': datetime.now() - timedelta(days=30),
        'year_ago': datetime.now() - timedelta(days=365)
    }


@pytest.fixture
def sample_categories():
    """Sample email categories for testing."""
    return ['inbox', 'promotions', 'updates', 'social', 'spam']