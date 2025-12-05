import imaplib
import email
from datetime import datetime, timedelta
import ssl
import re

def get_credentials():
    """Get Gmail credentials"""
    print("Gmail App Password Authentication")
    print("=" * 40)
    print("1. Go to Google Account settings")
    print("2. Enable 2-Factor Authentication")
    print("3. Generate an App Password for 'Mail'")
    print("4. Use that App Password below (not your regular password)")
    print()
    
    email_addr = input("Enter your Gmail address: ").strip()
    app_password = input("Enter your App Password: ").strip()
    
    return email_addr, app_password

def connect_gmail(email_addr, app_password):
    """Connect to Gmail via IMAP"""
    try:
        # Create SSL context
        context = ssl.create_default_context()
        
        # Connect to Gmail IMAP
        mail = imaplib.IMAP4_SSL('imap.gmail.com', 993, ssl_context=context)
        mail.login(email_addr, app_password)
        
        print("Successfully connected to Gmail!")
        return mail
    except Exception as e:
        print(f"Connection failed: {str(e)}")
        return None

def get_all_options(mail):
    """Get all available folders and Gmail categories"""
    try:
        # Get IMAP folders
        status, folders = mail.list()
        folder_list = []
        existing_names = set()
        
        for folder in folders:
            folder_name = folder.decode().split('"')[3]
            folder_list.append((folder_name, 'folder'))
            existing_names.add(folder_name)
        
        # Gmail categories don't work reliably via IMAP, so we only show real folders
        all_options = folder_list
        
        return all_options
    except Exception as e:
        print(f"Error getting options: {str(e)}")
        return []

def display_options(options):
    """Display all folders and categories with numbers"""
    print("\nSelect folders/categories to clean:")
    print("=" * 40)
    
    for i, (name, option_type) in enumerate(options, 1):
        if option_type == 'category':
            print(f"{i:2d}. {name} (Gmail Category)")
        else:
            print(f"{i:2d}. {name}")
    
    print("\nYou can select multiple options by separating numbers with commas")
    print("Examples: '1', '1,3,5', '2,4'")

def get_user_selections(options):
    """Get user's folder/category selections"""
    while True:
        try:
            choice_input = input(f"\nSelect options (1-{len(options)}): ").strip()
            
            if not choice_input:
                print("Please select at least one option.")
                continue
            
            # Parse selections
            selected_numbers = [num.strip() for num in choice_input.split(',')]
            selected_options = []
            
            for num in selected_numbers:
                if not num.isdigit():
                    raise ValueError(f"Invalid input: {num}")
                
                index = int(num) - 1
                if index < 0 or index >= len(options):
                    raise ValueError(f"Number out of range: {num}")
                
                selected_options.append(options[index])
            
            # Show selections for confirmation
            selected_names = [name for name, _ in selected_options]
            print(f"\nSelected: {', '.join(selected_names)}")
            confirm = input("Is this correct? (y/n): ").lower()
            
            if confirm == 'y':
                return selected_options
            else:
                print("Let's try again...")
                
        except ValueError as e:
            print(f"Error: {e}")
            print("Please enter numbers separated by commas (e.g., 1,3,5)")

def parse_date(date_str):
    """Parse date string in M-D-YY or MM-DD-YYYY format"""
    formats = ['%m-%d-%y', '%m-%d-%Y', '%m/%d/%y', '%m/%d/%Y']
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    raise ValueError(f"Invalid date format: {date_str}. Use M-D-YY or MM-DD-YYYY")

def get_deletion_method():
    """Get user's preferred deletion method"""
    print("\nDeletion Method:")
    print("1. Delete specific number of emails (e.g., 5, 10, 50)")
    print("2. Delete emails older than X days")
    print("3. Delete emails between two dates")
    
    choice = input("Choose method (1-3, default=1): ").strip()
    return choice

def search_emails_multi(mail, selected_options, **kwargs):
    """Search for emails across multiple folders/categories"""
    all_email_ids = set()  # Use set to prevent duplicates
    
    for folder_name, option_type in selected_options:
        try:
            print(f"\nSearching in {folder_name}...")
            
            # Quote folder names with special characters
            quoted_folder = f'"{folder_name}"' if '[' in folder_name or ']' in folder_name else folder_name
            mail.select(quoted_folder)
            
            # Build search criteria
            search_parts = []
            
            # Add date criteria
            if 'days_old' in kwargs:
                days_old = kwargs['days_old']
                date_threshold = datetime.now() - timedelta(days=days_old)
                date_str = date_threshold.strftime("%d-%b-%Y")
                search_parts.append(f'BEFORE {date_str}')
                
            elif 'start_date' in kwargs and 'end_date' in kwargs:
                start_date = kwargs['start_date']
                end_date = kwargs['end_date']
                start_str = start_date.strftime("%d-%b-%Y")
                end_str = end_date.strftime("%d-%b-%Y")
                search_parts.append(f'SINCE {start_str}')
                search_parts.append(f'BEFORE {end_str}')
            
            elif 'limit' in kwargs:
                # For quantity-based deletion, no date filter
                pass
            
            # All options are now real IMAP folders
            
            # Combine search criteria
            if search_parts:
                search_criteria = ' '.join(search_parts)
            else:
                search_criteria = 'ALL'
            
            # Perform search
            status, messages = mail.search(None, search_criteria)
            
            if status == 'OK':
                email_ids = messages[0].split()
                print(f"  Found {len(email_ids)} emails in {folder_name}")
                # Add to set to automatically remove duplicates
                all_email_ids.update(email_ids)
            
        except Exception as e:
            print(f"  Error searching {folder_name}: {str(e)}")
    
    # Convert back to list
    unique_email_ids = list(all_email_ids)
    
    # Handle sorting for quantity-based deletion
    if 'sort_option' in kwargs:
        sort_option = kwargs['sort_option']
        limit = kwargs.get('quantity', len(unique_email_ids))
        
        if sort_option == '3':  # Let user choose
            return show_and_choose_emails(mail, unique_email_ids, limit)
        
        # Sort by getting email dates and sorting properly
        if len(unique_email_ids) > 1:  # Only sort if we have multiple emails
            try:
                print(f"Sorting {len(unique_email_ids)} emails by date...")
                # Get dates for all emails (or sample if too many)
                sample_size = min(len(unique_email_ids), 500)  # Limit for performance
                email_dates = []
                
                for i, email_id in enumerate(unique_email_ids[:sample_size]):
                    try:
                        status, msg_data = mail.fetch(email_id, '(INTERNALDATE)')
                        if status == 'OK' and msg_data[0]:
                            date_str = msg_data[0].decode()
                            email_dates.append((email_id, date_str))
                        else:
                            email_dates.append((email_id, '01-Jan-1970 00:00:00 +0000'))
                    except Exception as e:
                        email_dates.append((email_id, '01-Jan-1970 00:00:00 +0000'))
                    
                    if i % 50 == 0:
                        print(f"  Processed {i+1}/{sample_size} emails for sorting")
                
                # Sort by date
                if sort_option == '1':  # Newest first
                    email_dates.sort(key=lambda x: x[1], reverse=True)
                    print("Sorted: newest first")
                else:  # Oldest first
                    email_dates.sort(key=lambda x: x[1])
                    print("Sorted: oldest first")
                
                # Extract sorted email IDs
                unique_email_ids = [email_id for email_id, _ in email_dates]
                
                # Add remaining emails if we sampled
                if len(unique_email_ids) < len(unique_email_ids):
                    unique_email_ids.extend(unique_email_ids[sample_size:])
                
            except Exception as e:
                print(f"Sorting failed: {e}")
                print("Using simple reverse for newest first")
                if sort_option == '1':  # Newest first
                    unique_email_ids = unique_email_ids[::-1]
        else:
            print(f"Only {len(unique_email_ids)} email(s) found, no sorting needed")
        
        # Limit to requested quantity after sorting
        unique_email_ids = unique_email_ids[:limit]
        print(f"Limited to {len(unique_email_ids)} emails as requested")
    
    # Don't limit here - let the caller handle limiting after sorting
    print(f"\nTotal unique emails found: {len(unique_email_ids)}")
    return unique_email_ids

def show_and_choose_emails(mail, email_ids, limit):
    """Show emails and let user choose which ones to delete"""
    print(f"\nShowing first 20 emails (you can delete up to {limit}):")
    print("=" * 60)
    
    # Show up to 20 emails
    display_count = min(20, len(email_ids))
    
    for i in range(display_count):
        try:
            status, msg_data = mail.fetch(email_ids[i], '(RFC822)')
            if status == 'OK':
                email_message = email.message_from_bytes(msg_data[0][1])
                subject = email_message.get('Subject', 'No Subject')[:50]
                from_addr = email_message.get('From', 'Unknown')[:40]
                date = email_message.get('Date', 'Unknown')[:25]
                
                print(f"{i+1:2d}. From: {from_addr}")
                print(f"    Subject: {subject}")
                print(f"    Date: {date}")
                print()
        except Exception as e:
            print(f"{i+1:2d}. Error: {str(e)}")
    
    if len(email_ids) > 20:
        print(f"... and {len(email_ids) - 20} more emails")
    
    print(f"\nSelect emails to delete (up to {limit}):")
    print("Examples: '1', '1,3,5', '1-5' (range), 'oldest 10', 'newest 5'")
    
    while True:
        selection = input("Your selection: ").strip().lower()
        
        try:
            if selection.startswith('oldest '):
                count = int(selection.split()[1])
                return email_ids[:min(count, limit)]
            elif selection.startswith('newest '):
                count = int(selection.split()[1])
                return email_ids[-min(count, limit):]
            else:
                # Parse number selections
                selected_indices = []
                for part in selection.split(','):
                    part = part.strip()
                    if '-' in part and not part.startswith('-'):
                        # Range like "1-5"
                        start, end = map(int, part.split('-'))
                        selected_indices.extend(range(start-1, min(end, display_count)))
                    else:
                        # Single number
                        selected_indices.append(int(part) - 1)
                
                # Limit selection
                selected_indices = selected_indices[:limit]
                selected_emails = [email_ids[i] for i in selected_indices if 0 <= i < len(email_ids)]
                
                print(f"Selected {len(selected_emails)} emails for deletion.")
                return selected_emails
                
        except (ValueError, IndexError) as e:
            print(f"Invalid selection: {e}. Please try again.")

def preview_emails(mail, email_ids, count=5):
    """Preview emails that will actually be deleted"""
    print(f"\nEmails that will be DELETED:")
    print("-" * 50)
    
    for i in range(min(count, len(email_ids))):
        try:
            status, msg_data = mail.fetch(email_ids[i], '(RFC822)')
            if status == 'OK':
                email_message = email.message_from_bytes(msg_data[0][1])
                subject = email_message.get('Subject', 'No Subject')
                from_addr = email_message.get('From', 'Unknown')
                date = email_message.get('Date', 'Unknown')
                
                print(f"{i+1}. From: {from_addr[:50]}")
                print(f"   Subject: {subject[:50]}")
                print(f"   Date: {date}")
                print()
        except Exception as e:
            print(f"{i+1}. Error: {str(e)}")
    
    if len(email_ids) > count:
        print(f"... and {len(email_ids) - count} more emails will be deleted")

def delete_emails(mail, email_ids, limit=None):
    """Delete emails with optional limit"""
    if limit and limit < len(email_ids):
        email_ids = email_ids[:limit]
        print(f"Limiting deletion to {limit} emails")
    
    deleted_count = 0
    
    for i, email_id in enumerate(email_ids, 1):
        try:
            # Mark for deletion with both flags
            mail.store(email_id, '+FLAGS', '\\Deleted')
            mail.store(email_id, '+FLAGS', '\\Seen')
            deleted_count += 1
            print(f"Marked {i}/{len(email_ids)} emails for deletion", end='\r')
        except Exception as e:
            print(f"Error marking email {i}: {str(e)}")
    
    print(f"\nExpunging {deleted_count} emails...")
    
    try:
        # Force expunge to actually delete
        result = mail.expunge()
        print(f"Expunge result: {result}")
        
        # Verify deletion by checking if emails still exist
        print("Verifying deletion...")
        still_exist = 0
        for email_id in email_ids[:5]:  # Check first 5
            try:
                status, data = mail.fetch(email_id, '(FLAGS)')
                if status == 'OK' and data[0] is not None:
                    still_exist += 1
            except:
                pass  # Email deleted successfully
        
        if still_exist > 0:
            print(f"Warning: {still_exist} emails may still exist. Gmail IMAP deletion can be unreliable.")
            print("Try refreshing Gmail web interface or check Trash folder.")
        else:
            print(f"Successfully deleted {deleted_count} emails!")
        
    except Exception as e:
        print(f"Expunge error: {str(e)}")
        print("Gmail IMAP deletion failed. Possible solutions:")
        print("1. Use Gmail web interface to delete these emails")
        print("2. Try selecting [Gmail]/Trash folder and delete from there")
        print("3. Gmail may have IMAP restrictions on your account")
    
    return deleted_count

def main():
    print("Simple Gmail Cleaner (IMAP)")
    print("=" * 30)
    
    # Get credentials
    email_addr, app_password = get_credentials()
    
    # Connect
    mail = connect_gmail(email_addr, app_password)
    if not mail:
        return
    
    # Get all available options
    options = get_all_options(mail)
    if not options:
        print("No folders/categories available")
        return
    
    # Display options and get user selections
    display_options(options)
    selected_options = get_user_selections(options)
    
    # Get deletion method
    method = get_deletion_method()
    
    if method == '1':
        # Quantity-based deletion
        quantity = input("\nHow many emails to delete? (default: 5): ").strip()
        quantity = int(quantity) if quantity.isdigit() else 5
        
        # Ask for sorting preference
        print("\nWhich emails to delete:")
        print("1. Newest emails first (default)")
        print("2. Oldest emails first")
        print("3. Let me see and choose")
        sort_choice = input("Choose option (1-3): ").strip() or '1'
        
        # Search all emails (no date filter)
        email_ids = search_emails_multi(mail, selected_options, sort_option=sort_choice, quantity=quantity)
        
    elif method == '3':
        # Date range deletion
        print("\nEnter dates in format: M-D-YY or MM-DD-YYYY (e.g., 2-3-25 or 02-03-2025)")
        start_input = input("Start date: ").strip()
        end_input = input("End date: ").strip()
        
        try:
            date1 = parse_date(start_input)
            date2 = parse_date(end_input)
            
            # Auto-swap dates if needed - always use earlier date as start
            if date1 <= date2:
                start_date, end_date = date1, date2
            else:
                start_date, end_date = date2, date1
                print(f"Swapped dates: {start_date.strftime('%m-%d-%Y')} to {end_date.strftime('%m-%d-%Y')}")
            
            # Search emails by date range
            email_ids = search_emails_multi(mail, selected_options, start_date=start_date, end_date=end_date)
        except ValueError as e:
            print(f"Error: {e}")
            return
    else:
        # Days old deletion (default)
        days_old = input("\nDelete emails older than how many days? (default: 30): ").strip()
        days_old = int(days_old) if days_old.isdigit() else 30
        
        # Search emails by days old
        email_ids = search_emails_multi(mail, selected_options, days_old=days_old)
    
    if not email_ids:
        print("No emails to delete.")
        mail.close()
        mail.logout()
        return
    
    # Preview
    preview_emails(mail, email_ids)
    
    # Confirm deletion
    selected_names = [name for name, _ in selected_options]
    locations = ', '.join(selected_names)
    
    if method == '1':
        if sort_choice == '3':
            confirm = input(f"\nDelete the {len(email_ids)} selected emails from {locations}? (y/n): ").lower()
        else:
            confirm = input(f"\nDelete {len(email_ids)} emails from {locations}? (y/n): ").lower()
        
        if confirm == 'y':
            delete_emails(mail, email_ids)
        else:
            print("Deletion cancelled.")
    else:
        confirm = input(f"\nDelete {len(email_ids)} emails from {locations}? (y/n): ").lower()
        if confirm == 'y':
            delete_emails(mail, email_ids)
        else:
            print("Deletion cancelled.")
    
    # Cleanup
    try:
        mail.close()
    except:
        pass  # Ignore close errors if no folder was selected
    mail.logout()
    print("Disconnected from Gmail.")

if __name__ == '__main__':
    main()