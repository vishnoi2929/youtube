import os
import sys
import urllib.request
import urllib.error
import time
import utils

def verify_groups():
    groups = utils.load_list_file("03_Facebook_Groups.txt")
    if not groups:
        print("No groups/pages to verify.")
        return
        
    verified = []
    dead = []
    
    print(f"Verifying {len(groups)} Facebook Pages via HTTP headers...")
    
    for idx, url in enumerate(groups, 1):
        print(f"[{idx}/{len(groups)}] Checking {url}...")
        try:
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                page_source = response.read().decode('utf-8', errors='ignore').lower()
                final_url = response.geturl()
                
                # Check if page is unavailable or login checkpoint occurs
                if "login" in final_url or "checkpoint" in final_url:
                    print(f"  -> Login checkpoint/Unavailable: {url}")
                    dead.append(url)
                else:
                    verified.append(url)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"  -> Dead page (404): {url}")
                dead.append(url)
            else:
                verified.append(url)
        except Exception as e:
            verified.append(url)
            
        time.sleep(0.5)
        
    print(f"\nVerification finished! Verified: {len(verified)}, Private/Dead: {len(dead)}")
    
    # Safety Check: If ALL pages fail, assume we were blocked by Facebook security, do NOT write.
    if len(dead) == len(groups) and len(groups) > 0:
        print("WARNING: All pages reported unavailable. Facebook likely blocked this machine's IP. Aborting file update to protect your list.")
        return
        
    if dead:
        print("Updating 03_Facebook_Groups.txt...")
        utils.write_list_file("03_Facebook_Groups.txt", verified)
        print("List updated successfully!")
    else:
        print("All pages are verified and active!")

if __name__ == "__main__":
    verify_groups()
