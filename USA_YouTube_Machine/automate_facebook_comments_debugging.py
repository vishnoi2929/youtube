import os
import sys
import time
import re
import random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import utils

# get_debugging_driver is replaced by utils.get_stealth_driver()

def verify_comment_posted(driver, video_url):
    """Checks if the comment's video ID is visible in the page's HTML (verifies it went live)."""
    # Extract unique YouTube video ID (e.g. 'EVjwGT7KMvo')
    video_id = video_url.split("v=")[-1] if "v=" in video_url else video_url.split("/")[-1]
    
    print(f"  -> Verifying comment on page (checking for video ID: {video_id})...")
    time.sleep(2) # wait for page update
    
    # Try to find any element containing the video ID text
    try:
        elements = driver.find_elements(By.XPATH, f"//*[contains(text(), '{video_id}')]")
        if len(elements) > 0:
            print("  [OK] VERIFICATION SUCCESS: Comment is visible on the page!")
            return True
    except Exception:
        pass
    
    print("  [!] Warning: Comment text not detected in public comment list yet.")
    return False

def try_auto_comment(driver, comment_text, video_url):
    # Try multiple common XPaths for the Comment button to expand comment input box (wait up to 10 seconds)
    comment_btn_xpaths = [
        "//div[@aria-label='Comment' or @aria-label='Leave a comment']",
        "//span[text()='Comment']",
        "//div[span[text()='Comment']]",
        "//div[contains(@aria-label, 'Comment') or contains(@aria-label, 'comment')]"
    ]
    
    print("  -> Waiting for comment button to load...")
    comment_btn = None
    for _ in range(20):
        for xpath in comment_btn_xpaths:
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for el in elements:
                    if el.is_displayed():
                        comment_btn = el
                        break
                if comment_btn:
                    break
            except Exception:
                continue
        if comment_btn:
            break
        time.sleep(0.5)
        
    if comment_btn:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment_btn)
            time.sleep(0.5)
            try:
                comment_btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", comment_btn)
            print("  -> Clicked 'Comment' button.")
            time.sleep(1)
        except Exception as e:
            print(f"  [!] Error clicking comment button: {e}")
            return False
    else:
        print("  [!] Could not locate Comment button.")
        return False
            
    # Try multiple common XPaths for the comment textbox input area (wait up to 8 seconds)
    input_xpaths = [
        "//div[@role='textbox' and (contains(@aria-label, 'comment') or contains(@aria-label, 'Comment') or contains(@aria-label, 'Write a comment'))]",
        "//div[@role='textbox' and @contenteditable='true']",
        "//p[contains(@class, 'xdj266r')]"
    ]
    
    comment_input = None
    for _ in range(16):
        for xpath in input_xpaths:
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for el in elements:
                    if el.is_displayed():
                        comment_input = el
                        break
                if comment_input:
                    break
            except Exception:
                continue
        if comment_input:
            break
        time.sleep(0.5)
            
    if comment_input:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", comment_input)
        time.sleep(0.5)
        try:
            comment_input.click()
        except Exception:
            driver.execute_script("arguments[0].click();", comment_input)
        time.sleep(0.5)
        
        print("  -> Entering comment text...")
        try:
            comment_input.send_keys(Keys.CONTROL + "a")
            comment_input.send_keys(Keys.BACKSPACE)
        except Exception:
            pass
        time.sleep(0.2)
        
        # Paste the text from the clipboard safely using utils lock
        try:
            utils.safe_clipboard_paste(driver, comment_input, comment_text)
            time.sleep(0.8)
        except Exception:
            driver.execute_script("arguments[0].focus();", comment_input)
            time.sleep(0.3)
            webdriver.ActionChains(driver).send_keys(Keys.CONTROL + "v").perform()
            time.sleep(0.5)
            
        # Try to locate and click the Send/Post button (wait up to 5 seconds)
        submit_btn_xpaths = [
            "//div[@aria-label='Comment' and @role='button']",
            "//div[@aria-label='Post' and @role='button']",
            "//span[text()='Comment' and @role='button']",
            "//div[contains(@aria-label, 'comment') and @role='button']",
            "//div[contains(@aria-label, 'Post') and @role='button']",
            "//div[contains(@aria-label, 'post') and @role='button']"
        ]
        
        submit_btn = None
        for _ in range(10):
            for xpath in submit_btn_xpaths:
                try:
                    elements = driver.find_elements(By.XPATH, xpath)
                    for btn in elements:
                        if btn.is_displayed() and btn != comment_input:
                            submit_btn = btn
                            break
                    if submit_btn:
                        break
                except Exception:
                    continue
            if submit_btn:
                break
            time.sleep(0.5)
                
        if submit_btn:
            print("  -> Clicking Submit/Post button...")
            try:
                submit_btn.click()
            except Exception:
                driver.execute_script("arguments[0].click();", submit_btn)
        else:
            # Fallback to pressing Enter
            print("  -> Post button not found. Fallback: Pressing ENTER...")
            try:
                comment_input.send_keys(Keys.ENTER)
            except Exception:
                webdriver.ActionChains(driver).send_keys(Keys.ENTER).perform()
                
        # Verify the comment went live on the page
        verified = verify_comment_posted(driver, video_url)
        return verified
        
    return False

def main():
    config = utils.read_config()
    video_url = config.get("VIDEO_URL", "")
    fb_post_template = config.get("FACEBOOK_POST", "")
    
    if not video_url or not fb_post_template:
        print("Error: Missing VIDEO_URL or FACEBOOK_POST in 00_Current_Video.txt!")
        sys.exit(1)
        
    pages = utils.load_list_file("03_Facebook_Groups.txt")
    if not pages:
        print("No pages found in 03_Facebook_Groups.txt.")
        sys.exit(1)
        
    driver = utils.get_stealth_driver()
    original_window = driver.current_window_handle
    
    print(f"\nSuccessfully connected to Chrome! Processing {len(pages)} pages in batches of 2...")
    
    batch_size = 2
    for i in range(0, len(pages), batch_size):
        batch = pages[i:i+batch_size]
        print(f"\nProcessing batch: {batch}")
        
        # 1. Open the URLs in new tabs
        new_handles = []
        for url in batch:
            try:
                print(f"  -> Opening tab for: {url}")
                driver.switch_to.new_window('tab')
                driver.get(url)
                new_handles.append(driver.current_window_handle)
                time.sleep(1)
            except Exception as e:
                print(f"  [!] Error opening tab for {url}: {e}")
                       # 2. Process each newly opened tab
        for handle in new_handles:
            try:
                driver.switch_to.window(handle)
                current_url = driver.current_url
                print(f"\nActive Tab: {current_url}")
                time.sleep(2.5)
                
                # Generate a unique randomized comment for this page
                comment_variation = utils.spin_comment(fb_post_template)
                formatted_comment = comment_variation.replace("[VIDEO_URL]", video_url)
                print(f"  -> Generated Comment: \"{formatted_comment[:60]}...\"")
                
                # Attempt to comment
                success = try_auto_comment(driver, formatted_comment, video_url)
                
                if not success:
                    print("  [!] Comment verification failed (it may take a few seconds to appear).")
                
                print("  -> Waiting 4 seconds before closing this tab...")
                time.sleep(4)
                    
            except Exception as e:
                print(f"  [!] Error on active tab: {e}")
                print("      Waiting 10 seconds to allow manual correction before auto-closing...")
                time.sleep(10)
            finally:
                try:
                    driver.close()
                except Exception:
                    pass
                    
        # Switch back to original window to keep state clean
        try:
            driver.switch_to.window(original_window)
        except Exception as e:
            if "invalid session id" in str(e).lower() or "no such session" in str(e).lower():
                print("  [!] Critical: Chrome session is invalid or browser was closed. Exiting...")
                sys.exit(1)
            # Fallback if original window was closed by the user
            try:
                remaining_handles = driver.window_handles
                if remaining_handles:
                    original_window = remaining_handles[0]
                    driver.switch_to.window(original_window)
                else:
                    driver.switch_to.new_window('tab')
                    original_window = driver.current_window_handle
            except Exception as e2:
                print(f"  [!] Critical: Connection to Chrome lost. Exiting... ({e2})")
                sys.exit(1)
          
        if i + batch_size < len(pages):
            print("\nBatch finished. Waiting 8 seconds before launching the next 2 tabs...")
            time.sleep(8)

    print("\n" + "="*50)
    print("SUCCESS: Commenting run completed on your active browser!")
    print("="*50)

if __name__ == "__main__":
    main()
