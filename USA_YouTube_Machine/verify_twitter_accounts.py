import os
import sys
import urllib.request
import urllib.error
import time
import utils

def verify_accounts():
    accounts = utils.load_list_file("02_Twitter_Accounts.txt")
    if not accounts:
        print("No accounts to verify.")
        return
        
    verified = []
    dead = []
    
    print(f"Verifying {len(accounts)} Twitter accounts via Twitter Embed API...")
    
    for idx, handle in enumerate(accounts, 1):
        api_url = f"https://publish.twitter.com/oembed?url=https://twitter.com/{handle}"
        
        try:
            req = urllib.request.Request(
                api_url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                if response.status == 200:
                    verified.append(handle)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"Dead account found: @{handle}")
                dead.append(handle)
            else:
                verified.append(handle)
        except Exception as e:
            verified.append(handle)
            
        time.sleep(0.1)
        
    print(f"\nVerification finished! Verified: {len(verified)}, Dead: {len(dead)}")
    
    # Safety Check: If ALL accounts fail, assume we were rate-limited/blocked, do NOT write.
    if len(dead) == len(accounts) and len(accounts) > 0:
        print("WARNING: All accounts reported dead. Twitter likely rate-limited our requests. Aborting file update to protect your list.")
        return
        
    if dead:
        print("Updating 02_Twitter_Accounts.txt...")
        utils.write_list_file("02_Twitter_Accounts.txt", verified)
        print("List updated successfully!")
    else:
        print("All accounts are verified and active!")

if __name__ == "__main__":
    verify_accounts()
