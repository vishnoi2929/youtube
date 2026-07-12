import os
import sys
import time
import urllib.parse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import utils

# get_debugging_driver is replaced by utils.get_stealth_driver()

def query_shadow_element(driver, selector, text_content=None):
    js_query = """
    function findInShadow(selector, text, root = document) {
        let elements = Array.from(root.querySelectorAll(selector));
        for (let el of elements) {
            if (!text || el.textContent.trim().includes(text)) {
                return el;
            }
        }
        let shadowRoots = Array.from(root.querySelectorAll('*'))
            .map(el => el.shadowRoot)
            .filter(Boolean);
        for (let shadowRoot of shadowRoots) {
            let found = findInShadow(selector, text, shadowRoot);
            if (found) return found;
        }
        return null;
    }
    return findInShadow(arguments[0], arguments[1]);
    """
    return driver.execute_script(js_query, selector, text_content)

def try_submit_reddit(driver, sub, title_text, body_text):
    """Fills the Title and Body fields, and clicks the Reddit 'Post' button using shadow-DOM-piercing selectors."""
    print("  -> Waiting for submission page to load...")
    time.sleep(4) # Give the page and script assets time to render
    
    # 1. Fill Title
    print("  -> Locating Title field...")
    title_el = query_shadow_element(driver, "textarea[placeholder*='Title']")
    if title_el:
        try:
            title_el.click()
            time.sleep(0.2)
            title_el.send_keys(Keys.CONTROL + "a")
            title_el.send_keys(Keys.BACKSPACE)
            time.sleep(0.2)
            title_el.send_keys(title_text)
            print("  -> Successfully filled Title.")
        except Exception as e:
            print(f"  [!] Error filling Title box: {e}")
            return False
    else:
        print("  [!] Could not locate Title box inside shadow DOM.")
        return False
        
    # 2. Fill Body
    print("  -> Locating Body text editor...")
    js_find_all_textbox = """
    function querySelectorAllShadow(selector, root = document) {
        let elements = Array.from(root.querySelectorAll(selector));
        let shadowRoots = Array.from(root.querySelectorAll('*'))
            .map(el => el.shadowRoot)
            .filter(Boolean);
        for (let shadowRoot of shadowRoots) {
            elements.push(...querySelectorAllShadow(selector, shadowRoot));
        }
        return elements;
    }
    return querySelectorAllShadow(arguments[0]);
    """
    body_elements = driver.execute_script(js_find_all_textbox, "div[role='textbox']")
    body_el = None
    for el in body_elements:
        try:
            if el.is_displayed():
                body_el = el
                break
        except Exception:
            continue
            
    if body_el:
        try:
            body_el.click()
            time.sleep(0.2)
            body_el.send_keys(Keys.CONTROL + "a")
            body_el.send_keys(Keys.BACKSPACE)
            time.sleep(0.2)
            body_el.send_keys(body_text)
            print("  -> Successfully filled Body text.")
            time.sleep(0.5)
        except Exception as e:
            print(f"  [!] Error filling Body box: {e}")
            return False
    else:
        print("  [!] Could not locate Body box inside shadow DOM.")
        return False
        
    # 3. Locate and click Post button
    post_btn = query_shadow_element(driver, "button", "Post")
    if post_btn:
        is_disabled = post_btn.get_attribute("disabled") or "disabled" in (post_btn.get_attribute("class") or "").lower()
        if is_disabled:
            print("  [!] 'Post' button is disabled. Subreddit might require selecting a Flair or captcha.")
            return False
            
        print("  -> Clicking 'Post' button...")
        try:
            post_btn.click()
        except Exception:
            driver.execute_script("arguments[0].click();", post_btn)
            
        # Wait to see if it redirects (which indicates successful posting)
        print("  -> Verifying redirection...")
        for _ in range(10):
            time.sleep(1)
            current_url = driver.current_url
            if "/comments/" in current_url:
                print(f"  [OK] SUCCESS: Post is live at: {current_url}")
                return True
                
        # If it didn't redirect, check if button is still there (could be a captcha or flair block)
        return False
    else:
        print("  [!] Could not locate the 'Post' button automatically.")
        return False

def main():
    config = utils.read_config()
    video_url = config.get("VIDEO_URL", "")
    title = config.get("TITLE", "")
    body_template = config.get("BODY", "")
    
    if not video_url or not title or not body_template:
        print("Error: Missing VIDEO_URL, TITLE, or BODY in 00_Current_Video.txt!")
        sys.exit(1)
        
    subreddits = ["aviation", "Military", "technology", "aerospace", "warplanes", "flying", "MilitaryTechnology", "UAP", "UFOB", "aliens", "ufo", "conspiracy", "documentaries", "interestingasfuck", "damnthatsinteresting", "todayilearned", "science", "Geopolitics", "worldnews", "AirForce"]
    driver = utils.get_stealth_driver()
    original_window = driver.current_window_handle
    
    print(f"\nProcessing {len(subreddits)} subreddits in Chrome Debugging Mode...")
    
    # Process 2 subreddits at a time to match user's tab spacing preference
    batch_size = 2
    for i in range(0, len(subreddits), batch_size):
        batch = subreddits[i:i+batch_size]
        print(f"\nProcessing batch: {batch}")
        
        # 1. Open submit pages in new tabs
        new_handles = []
        handle_data = {}
        for sub in batch:
            # Spin Title and Body dynamically for each subreddit to prevent duplicate content blocks
            spun_title = utils.spin_comment(title)
            spun_body = utils.spin_comment(body_template).replace("[VIDEO_URL]", video_url)
            
            url = f"https://www.reddit.com/r/{sub}/submit"
            try:
                print(f"  -> Opening submit tab for r/{sub}...")
                driver.switch_to.new_window('tab')
                driver.get(url)
                handle = driver.current_window_handle
                new_handles.append(handle)
                handle_data[handle] = (sub, spun_title, spun_body)
                time.sleep(1)
            except Exception as e:
                print(f"  [!] Error opening tab for r/{sub}: {e}")
                
        # 2. Process each tab
        for handle in new_handles:
            try:
                driver.switch_to.window(handle)
                current_url = driver.current_url
                sub_name, spun_title, spun_body = handle_data[handle]
                print(f"\nActive Subreddit Submit Tab: {current_url} (r/{sub_name})")
                
                success = try_submit_reddit(driver, sub_name, spun_title, spun_body)
                
                if not success:
                    print(f"  [!] Automated submit failed for r/{sub_name}.")
                    print("      Please select a Flair, solve any Captcha, and click 'Post' manually in the browser.")
                    print("      Waiting 15 seconds for manual correction in Chrome if needed...")
                    time.sleep(15)
                else:
                    print("  -> Waiting 3 seconds before closing this tab...")
                    time.sleep(3)
            except Exception as e:
                print(f"  [!] Error on active tab: {e}")
                print("      Waiting 10 seconds to allow manual correction before auto-closing...")
                time.sleep(10)
            finally:
                try:
                    driver.close()
                except Exception:
                    pass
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
        
        if i + batch_size < len(subreddits):
            print("\nBatch finished. Waiting 5 seconds before launching next batch...")
            time.sleep(5)
            
    print("\n" + "="*50)
    print("SUCCESS: Reddit submission automation complete!")
    print("="*50)

if __name__ == "__main__":
    main()
