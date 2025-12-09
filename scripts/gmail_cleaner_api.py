import os
import pickle
import logging
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO').upper(),
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def authenticate():
    """Authenticate with Gmail API"""
    creds = None
    token_path = '/app/tokens/token.pickle'
    
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                '/app/config/credentials.json', SCOPES)
            
            # Use manual flow for Docker
            flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
            auth_url, _ = flow.authorization_url(prompt='consent')
            
            print(f"\nGo to this URL in your browser:")
            print(auth_url)
            print("\nAfter authorization, you'll get a code. Copy it here.")
            
            auth_code = input("Enter authorization code: ").strip()
            flow.fetch_token(code=auth_code)
            creds = flow.credentials
        
        os.makedirs('/app/tokens', exist_ok=True)
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('gmail', 'v1', credentials=creds)

def get_categories():
    """Get Gmail categories"""
    return [
        ('inbox', 'Inbox'),
        ('promotions', 'Promotions'),
        ('updates', 'Updates'),
        ('social', 'Social'),
        ('spam', 'Spam')
    ]

def parse_date(date_str):
    """Parse date string"""
    formats = ['%m-%d-%y', '%m-%d-%Y', '%m/%d/%y', '%m/%d/%Y']
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Invalid date format: {date_str}")

def search_emails(service, query, max_results=500):
    """Search emails with query"""
    try:
        logger.debug(f"Executing query: '{query}'")
        results = service.users().messages().list(
            userId='me', q=query, maxResults=max_results).execute()
        messages = results.get('messages', [])
        logger.info(f"Found {len(messages)} emails")
        return messages
    except Exception as e:
        logger.error(f"Search error: {e}")
        return []

def delete_emails(service, message_ids):
    """Move emails to trash (safe deletion)"""
    deleted = 0
    for i, msg_id in enumerate(message_ids, 1):
        try:
            logger.debug(f"Moving message {msg_id} to trash...")
            result = service.users().messages().trash(userId='me', id=msg_id).execute()
            logger.debug(f"Trash result: {result}")
            deleted += 1
            if i % 10 == 0 or i == len(message_ids):
                logger.info(f"Moved to trash {i}/{len(message_ids)}")
        except Exception as e:
            logger.error(f"Error moving message {i} to trash: {e}")
    
    logger.info(f"Successfully moved {deleted} emails to trash!")
    return deleted

def main():
    logger.info("Gmail API Cleaner")
    
    # Authenticate
    try:
        service = authenticate()
        logger.info("Authentication successful!")
    except Exception as e:
        logger.error(f"Authentication failed: {e}")
        return
    
    # Show categories
    categories = get_categories()
    print("\nSelect category:")
    for i, (label, name) in enumerate(categories, 1):
        print(f"{i}. {name}")
    
    choice = input(f"Choose (1-{len(categories)}): ").strip()
    if not choice.isdigit() or int(choice) < 1 or int(choice) > len(categories):
        logger.error("Invalid choice")
        return
    
    selected_label, selected_name = categories[int(choice) - 1]
    
    # Get deletion method
    print("\nDeletion method:")
    print("1. Delete X number of emails")
    print("2. Delete emails between dates")
    print("3. Delete emails older than X days")
    
    method = input("Choose (1-3): ").strip()
    
    query_parts = []
    
    # Add category filter using correct Gmail syntax
    if selected_label == 'inbox':
        query_parts.append("in:inbox")
    elif selected_label == 'promotions':
        query_parts.append("label:promotions")
    elif selected_label == 'updates':
        query_parts.append("label:updates")
    elif selected_label == 'social':
        query_parts.append("label:social")
    elif selected_label == 'spam':
        query_parts.append("in:spam")
    
    if method == "1":
        # Quantity
        count = input("How many emails? (default: 10): ").strip()
        count = int(count) if count.isdigit() else 10
        
        query = " ".join(query_parts) if query_parts else "in:inbox"
        messages = search_emails(service, query, count)
        
    elif method == "2":
        # Date range
        print("Enter dates (M-D-YY or MM-DD-YYYY):")
        date1_str = input("First date: ").strip()
        date2_str = input("Second date: ").strip()
        
        try:
            date1 = parse_date(date1_str)
            date2 = parse_date(date2_str)
            
            # Auto-swap if needed
            start_date = min(date1, date2)
            end_date = max(date1, date2)
            
            if date1 > date2:
                print(f"Swapped: {start_date.strftime('%Y/%m/%d')} to {end_date.strftime('%Y/%m/%d')}")
            
            query_parts.append(f"after:{start_date.strftime('%Y/%m/%d')}")
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
            
        except ValueError as e:
            print(f"Date error: {e}")
            return
        
        query = " ".join(query_parts)
        messages = search_emails(service, query)
        
    else:
        # Days old
        days = input("Delete emails older than how many days? (default: 30): ").strip()
        days = int(days) if days.isdigit() else 30
        
        cutoff_date = datetime.now() - timedelta(days=days)
        query_parts.append(f"before:{cutoff_date.strftime('%Y/%m/%d')}")
        
        query = " ".join(query_parts)
        messages = search_emails(service, query)
    
    if not messages:
        logger.warning("No emails found")
        return
    
    logger.info(f"Found {len(messages)} emails in {selected_name}")
    
    # Preview first few
    if method == "1":
        preview_count = min(count, 10)
        preview_text = f"Preview (first {preview_count} emails):" if preview_count < 10 else "Preview (first 10 emails):"
    else:
        preview_count = min(len(messages), 10)
        preview_text = "Preview (first 10 emails):"
    
    print(f"\n{preview_text}")
    for i, msg in enumerate(messages[:preview_count]):
        try:
            email_data = service.users().messages().get(
                userId='me', id=msg['id'], format='metadata',
                metadataHeaders=['Subject', 'From', 'Date']).execute()
            
            headers = {h['name']: h['value'] for h in email_data['payload']['headers']}
            
            # Parse and format date properly
            date_str = headers.get('Date', 'Unknown')
            logger.debug(f"Raw email date: {date_str}")
            try:
                from email.utils import parsedate_to_datetime
                import pytz
                parsed_date = parsedate_to_datetime(date_str)
                logger.debug(f"Parsed date (UTC): {parsed_date}")
                
                # Convert to local timezone (Eastern Time)
                if parsed_date.tzinfo is None:
                    # If no timezone info, assume UTC
                    parsed_date = pytz.UTC.localize(parsed_date)
                
                # Convert to Eastern Time
                eastern = pytz.timezone('US/Eastern')
                local_date = parsed_date.astimezone(eastern)
                logger.debug(f"Local date (Eastern): {local_date}")
                
                # Format as non-military time
                formatted_date = local_date.strftime('%a, %b %d, %Y at %I:%M %p %Z')
            except Exception as e:
                logger.debug(f"Date parsing error: {e}")
                formatted_date = date_str[:25]  # Fallback to original
            
            print(f"{i+1}. From: {headers.get('From', 'Unknown')[:50]}")
            print(f"   Subject: {headers.get('Subject', 'No Subject')[:50]}")
            print(f"   Date: {formatted_date}")
            print()
        except Exception as e:
            print(f"{i+1}. Error: {e}")
    
    # Confirm
    confirm = input(f"Move all {len(messages)} emails to trash? (y/n): ").lower()
    if confirm == 'y':
        message_ids = [msg['id'] for msg in messages]
        delete_emails(service, message_ids)
    else:
        logger.info("Cancelled")

if __name__ == '__main__':
    main()