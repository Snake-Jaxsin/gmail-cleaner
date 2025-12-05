import os
import pickle
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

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
        print(f"\nDEBUG: Executing query: '{query}'")
        results = service.users().messages().list(
            userId='me', q=query, maxResults=max_results).execute()
        messages = results.get('messages', [])
        print(f"DEBUG: Found {len(messages)} messages")
        return messages
    except Exception as e:
        print(f"Search error: {e}")
        return []

def delete_emails(service, message_ids):
    """Move emails to trash (safe deletion)"""
    deleted = 0
    for i, msg_id in enumerate(message_ids, 1):
        try:
            print(f"\nDEBUG: Moving message {msg_id} to trash...")
            result = service.users().messages().trash(userId='me', id=msg_id).execute()
            print(f"DEBUG: Trash result: {result}")
            deleted += 1
            print(f"Moved to trash {i}/{len(message_ids)}")
        except Exception as e:
            print(f"\nError moving message {i} to trash: {e}")
    
    print(f"\nSuccessfully moved {deleted} emails to trash!")
    
    # Verify emails are in trash
    print("\nDEBUG: Verifying emails are in trash...")
    try:
        # Get total count in trash
        trash_results = service.users().messages().list(
            userId='me', q='in:trash', maxResults=1).execute()
        total_trash_count = trash_results.get('resultSizeEstimate', 0)
        print(f"DEBUG: Total emails in trash folder: {total_trash_count}")
        
        # Verify a few of our specific emails are in trash
        sample_ids = message_ids[:3]  # Check first 3 emails we moved
        verified = 0
        for msg_id in sample_ids:
            try:
                msg = service.users().messages().get(
                    userId='me', id=msg_id, format='minimal').execute()
                labels = msg.get('labelIds', [])
                if 'TRASH' in labels:
                    verified += 1
            except:
                pass
        print(f"DEBUG: Verified {verified}/{len(sample_ids)} sample emails are in trash")
        
    except Exception as e:
        print(f"DEBUG: Error checking trash: {e}")
    
    return deleted

def main():
    print("Gmail API Cleaner")
    print("=" * 20)
    
    # Authenticate
    try:
        service = authenticate()
        print("Authentication successful!")
    except Exception as e:
        print(f"Authentication failed: {e}")
        return
    
    # Show categories
    categories = get_categories()
    print("\nSelect category:")
    for i, (label, name) in enumerate(categories, 1):
        print(f"{i}. {name}")
    
    choice = input(f"Choose (1-{len(categories)}): ").strip()
    if not choice.isdigit() or int(choice) < 1 or int(choice) > len(categories):
        print("Invalid choice")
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
        print("No emails found")
        return
    
    print(f"\nFound {len(messages)} emails in {selected_name}")
    
    # Preview first few
    print("\nPreview (first 10 emails):")
    for i, msg in enumerate(messages[:10]):
        try:
            email_data = service.users().messages().get(
                userId='me', id=msg['id'], format='metadata',
                metadataHeaders=['Subject', 'From', 'Date']).execute()
            
            headers = {h['name']: h['value'] for h in email_data['payload']['headers']}
            print(f"{i+1}. From: {headers.get('From', 'Unknown')[:50]}")
            print(f"   Subject: {headers.get('Subject', 'No Subject')[:50]}")
            print(f"   Date: {headers.get('Date', 'Unknown')[:25]}")
            print()
        except Exception as e:
            print(f"{i+1}. Error: {e}")
    
    # Confirm
    confirm = input(f"Move all {len(messages)} emails to trash? (y/n): ").lower()
    if confirm == 'y':
        message_ids = [msg['id'] for msg in messages]
        delete_emails(service, message_ids)
    else:
        print("Cancelled")

if __name__ == '__main__':
    main()