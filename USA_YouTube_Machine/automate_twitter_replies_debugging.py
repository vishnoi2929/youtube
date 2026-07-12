import os
import sys
import time
import urllib.parse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import utils

# get_debugging_driver is replaced by utils.get_stealth_driver()

def try_auto_reply_twitter(driver, reply_text):
    """Locates the latest tweet on the user's profile timeline, clicks reply, pastes text, and submits."""
    print("  -> Waiting for Twitter profile timeline to load...")
    
    # 1. Locate the first tweet on the page (wait up to 15 seconds)
    first_tweet = None
    for _ in range(30):
        try:
            tweets = driver.find_elements(By.XPATH, "//article[@data-testid='tweet']")
            if tweets and tweets[0].is_displayed():
                first_tweet = tweets[0]
                break
        except Exception:
            pass
        time.sleep(0.5)
        
    if not first_tweet:
        print("  [!] Could not find any tweets on this profile timeline.")
        return False
        
    # 2. Find and click the 'Reply' button inside the first tweet (wait up to 5 seconds)
    reply_btn = None
    for _ in range(10):
        try:
            reply_btn = first_tweet.find_element(By.XPATH, ".//*[@data-testid='reply']")
            if reply_btn.is_displayed():
                break
        except Exception:
            pass
        time.sleep(0.5)
        
    if not reply_btn:
        print("  [!] Could not locate or click the Reply button.")
        return False
        
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", first_tweet)
        time.sleep(0.5)
        try:
            reply_btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", reply_btn)
        print("  -> Clicked 'Reply' button.")
        time.sleep(1)
    except Exception as e:
        print(f"  [!] Error clicking the Reply button: {e}")
        return False
        
    # 3. Find the reply textbox editor (wait up to 8 seconds)
    textbox_xpaths = [
        "//*[@role='textbox' and @data-testid='tweetTextarea_0']",
        "//*[@role='textbox']",
        "//*[contains(@class, 'public-DraftEditor-content')]"
    ]
    
    reply_input = None
    for _ in range(16):
        for xpath in textbox_xpaths:
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for el in elements:
                    if el.is_displayed():
                        reply_input = el
                        break
                if reply_input:
                    break
            except Exception:
                continue
        if reply_input:
            break
        time.sleep(0.5)
            
    if not reply_input:
        print("  [!] Could not locate the reply textbox.")
        return False
        
    # 4. Input the comment text using the clipboard
    try:
        try:
            reply_input.click()
        except Exception:
            driver.execute_script("arguments[0].click();", reply_input)
        time.sleep(0.2)
        
        # Clear any text (just in case)
        reply_input.send_keys(Keys.CONTROL + "a")
        reply_input.send_keys(Keys.BACKSPACE)
        time.sleep(0.2)
        
        # Use safe clipboard paste
        utils.safe_clipboard_paste(driver, reply_input, reply_text)
        print("  -> Pasted reply text.")
        time.sleep(0.8)
    except Exception as e:
        print(f"  [!] Error typing text into reply box: {e}")
        # Try a fallback action chains focus and paste
        try:
            driver.execute_script("arguments[0].focus();", reply_input)
            time.sleep(0.3)
            webdriver.ActionChains(driver).send_keys(Keys.CONTROL + "v").perform()
        except Exception:
            return False
            
    # 5. Find and click the 'Post'/'Reply' submit button (wait up to 5 seconds)
    submit_btn_xpaths = [
        "//*[@data-testid='tweetButton']",
        "//*[@data-testid='tweetButtonInline']",
        "//span[text()='Reply' or text()='Post']/ancestor::*[@role='button']",
        "//*[@role='button' and contains(., 'Reply') or contains(., 'Post')]"
    ]
    
    submit_btn = None
    for _ in range(10):
        for xpath in submit_btn_xpaths:
            try:
                elements = driver.find_elements(By.XPATH, xpath)
                for btn in elements:
                    if btn.is_displayed() and btn != reply_input:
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
        print("  -> Clicking 'Reply/Post' submit button...")
        try:
            submit_btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", submit_btn)
        time.sleep(1.5) # wait for submission to process
        return True
    else:
        print("  [!] Could not find the submit 'Reply' button.")
        return False

def main():
    config = utils.read_config()
    video_url = config.get("VIDEO_URL", "")
    twitter_reply_template = config.get("TWITTER_REPLY", "")
    
    if not video_url or not twitter_reply_template:
        print("Error: Missing VIDEO_URL or TWITTER_REPLY in 00_Current_Video.txt!")
        sys.exit(1)
        
    formatted_reply = twitter_reply_template.replace("[VIDEO_URL]", video_url)
    
    accounts = utils.load_list_file("02_Twitter_Accounts_Part3.txt")
    if not accounts:
        print("No Twitter accounts found in 02_Twitter_Accounts_Part3.txt.")
        sys.exit(1)
        
    driver = utils.get_stealth_driver()
    original_window = driver.current_window_handle
    
    print(f"\nSuccessfully connected to Chrome! Processing {len(accounts)} Twitter profiles in batches of 2...")
    
    batch_size = 2
    for i in range(0, len(accounts), batch_size):
        batch = accounts[i:i+batch_size]
        print(f"\nProcessing batch: {batch}")
        
        # 1. Open Twitter profiles in new tabs
        new_handles = []
        for handle in batch:
            url = f"https://x.com/{handle}"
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
                
                # Check for handle in URL
                url_handle = current_url.split("/")[-1].split("?")[0]
                
                # Generate a unique randomized comment for this page
                comment_variation = utils.spin_comment(twitter_reply_template)
                formatted_reply = comment_variation.replace("[VIDEO_URL]", video_url)
                print(f"  -> Generated Comment: \"{formatted_reply[:60]}...\"")
                
                success = try_auto_reply_twitter(driver, formatted_reply)
                
                if not success:
                    print(f"  [!] Automated reply failed for @{url_handle}.")
                else:
                    print("  -> Waiting 3 seconds to ensure reply went live...")
                    time.sleep(3)
            except Exception as e:
                print(f"  [!] Error on active tab: {e}")
            finally:
                try:
                    driver.close()
                except Exception:
                    pass
                    
        # Switch back to original window to keep state clean
        try:
            driver.switch_to.window(original_window)
        except Exception:
            # Fallback if original window was closed by the user or session
            remaining_handles = driver.window_handles
            if remaining_handles:
                original_window = remaining_handles[0]
                driver.switch_to.window(original_window)
            else:
                driver.switch_to.new_window('tab')
                original_window = driver.current_window_handle
        
        if i + batch_size < len(accounts):
            print("\nBatch finished. Waiting 5 seconds before launching next batch...")
            time.sleep(5)
            
    print("\n" + "="*50)
    print("SUCCESS: Twitter/X reply automation complete!")
    print("="*50)

if __name__ == "__main__":
    main()
