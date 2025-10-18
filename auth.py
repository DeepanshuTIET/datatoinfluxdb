"""
Kite Connect Authentication Script
Handles the complete authentication flow
"""

import os
import webbrowser
from kiteconnect import KiteConnect
from config import API_KEY, API_SECRET, REDIRECT_URL

def get_login_url():
    """Get the Kite Connect login URL"""
    kite = KiteConnect(api_key=API_KEY)
    return kite.login_url()

def authenticate():
    """Complete authentication flow"""
    print("=" * 60)
    print("Kite Connect Authentication")
    print("=" * 60)
    
    # Initialize KiteConnect
    kite = KiteConnect(api_key=API_KEY)
    
    # Generate login URL
    login_url = kite.login_url()
    print(f"\n[INFO] Your login URL:")
    print(f"{login_url}")
    
    print(f"\n[INFO] Redirect URL: {REDIRECT_URL}")
    
    # Open browser
    print("\n[INFO] Opening browser for login...")
    webbrowser.open(login_url)
    
    print("\n[INSTRUCTIONS]")
    print("1. Complete the login in the browser that just opened")
    print("2. After login, you'll be redirected to a URL like:")
    print(f"   {REDIRECT_URL}?request_token=YOUR_TOKEN&action=login&status=success")
    print("3. Copy the entire redirect URL")
    print("4. Paste it below when prompted")
    
    # Get redirect URL from user
    print("\n" + "=" * 60)
    redirect_url = input("Paste the redirect URL here: ").strip()
    
    if not redirect_url:
        print("[ERROR] No URL provided. Exiting.")
        return False
    
    # Extract request token
    try:
        # Simple extraction - look for request_token parameter
        if "request_token=" in redirect_url:
            request_token = redirect_url.split("request_token=")[1].split("&")[0]
            print(f"\n[OK] Extracted request token: {request_token}")
        else:
            print("[ERROR] No request_token found in the URL")
            return False
        
        # Generate session
        print("\n[INFO] Generating session...")
        data = kite.generate_session(request_token, api_secret=API_SECRET)
        
        print("\n[SUCCESS] Authentication successful!")
        print("=" * 60)
        print("User Profile:")
        print(f"User ID: {data['user_id']}")
        print(f"User Name: {data['user_name']}")
        print(f"Email: {data['email']}")
        print(f"Broker: {data['broker']}")
        print(f"Access Token: {data['access_token'][:20]}...")
        print("=" * 60)
        
        # Save tokens
        with open('kite_tokens.txt', 'w') as f:
            f.write(f"access_token={data['access_token']}\n")
            f.write(f"user_id={data['user_id']}\n")
            f.write(f"api_key={API_KEY}\n")
        
        print("[OK] Tokens saved to kite_tokens.txt")
        
        # Test API calls
        print("\n[INFO] Testing API calls...")
        
        # Get profile
        profile = kite.profile()
        print(f"[OK] Profile API working - User: {profile['user_name']}")
        
        # Get margins
        margins = kite.margins()
        print(f"[OK] Margins API working - Equity: {margins['equity']['net']}")
        
        print("\n[SUCCESS] All API calls working! You're ready to fetch historical data.")
        return True
        
    except Exception as e:
        print(f"\n[ERROR] Authentication failed: {e}")
        print("\nPossible issues:")
        print("1. Invalid request token")
        print("2. Token expired (request tokens expire quickly)")
        print("3. Wrong API secret")
        print("4. Network issues")
        print("\nTry running the script again and complete login quickly.")
        return False

def check_authentication():
    """Check if user is already authenticated"""
    if os.path.exists('kite_tokens.txt'):
        try:
            with open('kite_tokens.txt', 'r') as f:
                tokens = {}
                for line in f:
                    if '=' in line:
                        key, value = line.strip().split('=', 1)
                        tokens[key] = value
            
            if 'access_token' in tokens:
                kite = KiteConnect(api_key=API_KEY)
                kite.set_access_token(tokens['access_token'])
                
                # Test API call
                profile = kite.profile()
                print(f"[OK] Already authenticated - User: {profile['user_name']}")
                return kite
            else:
                print("[ERROR] No access_token found in kite_tokens.txt")
                return None
        except Exception as e:
            print(f"[ERROR] Authentication check failed: {e}")
            return None
    else:
        print("[INFO] No saved tokens found")
        return None

def main():
    """Main authentication function"""
    # Check if already authenticated
    kite = check_authentication()
    if kite:
        print("\n[INFO] You're already authenticated!")
        print("To re-authenticate, delete kite_tokens.txt and run this script again.")
        return True
    
    # Start authentication flow
    return authenticate()

if __name__ == "__main__":
    main()
