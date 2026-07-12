import os
import sys
import pyperclip

def get_script_dir():
    """Returns the absolute path of the directory containing this utility file."""
    return os.path.dirname(os.path.abspath(__file__))

def read_config():
    """Reads 00_Current_Video.txt from the current working directory."""
    config = {}
    config_path = "00_Current_Video.txt"
    if not os.path.exists(config_path):
        print(f"Error: {config_path} not found in current directory ({os.getcwd()})!")
        print("Please make sure you run the batch script from the correct video folder.")
        sys.exit(1)
        
    with open(config_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, val = line.split("=", 1)
                config[key.strip()] = val.strip()
    return config

def load_list_file(filename):
    """Loads a list file from the common USA_YouTube_Machine directory."""
    script_dir = get_script_dir()
    filepath = os.path.join(script_dir, filename)
    if not os.path.exists(filepath):
        print(f"Warning: {filename} not found in common folder ({script_dir})!")
        return []
        
    items = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            items.append(line)
    return items

def write_list_file(filename, verified_items):
    """Writes verified items back to the list file in the common folder, preserving comments."""
    script_dir = get_script_dir()
    filepath = os.path.join(script_dir, filename)
    if not os.path.exists(filepath):
        print(f"Error: {filename} not found in common folder!")
        return
        
    with open(filepath, "r", encoding="utf-8") as f:
        original_lines = f.readlines()
        
    new_lines = []
    for line in original_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            new_lines.append(line)
        else:
            if stripped in verified_items:
                new_lines.append(line)
            else:
                print(f"Removing dead/inactive entry from list: {stripped}")
                
    with open(filepath, "w", encoding="utf-8") as f:
        f.writelines(new_lines)

def copy_to_clipboard(text):
    """Copies text to clipboard using pyperclip."""
    pyperclip.copy(text)

def open_url_in_chrome_profile(url):
    """Opens a URL in Google Chrome using a dedicated local profile folder."""
    import subprocess
    import webbrowser
    
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")
    ]
    
    chrome_path = None
    for path in chrome_paths:
        if os.path.exists(path):
            chrome_path = path
            break
            
    script_dir = get_script_dir()
    profile_path = os.path.join(script_dir, "chrome_session_profile_v2")
    if not os.path.exists(profile_path):
        os.makedirs(profile_path)
        
    if chrome_path:
        try:
            subprocess.Popen([chrome_path, f"--user-data-dir={profile_path}", url])
            return True
        except Exception as e:
            print(f"Error launching Chrome profile: {e}")
            
    # Fallback to system default browser
    webbrowser.open(url)
    return False

def spin_comment(text):
    """Spins comments using a synonym-swapping list and standard {option1|option2} spintax."""
    import random
    import re
    # Dynamic Synonym Swapping
    synonyms = {
        "US Department of War": ["U.S. Department of War", "The Pentagon", "Declassified files", "Official military reports"],
        "just unsealed": ["just unsealed", "just declassified", "recently released", "finally unsealed"],
        "Pacific": ["Pacific", "ocean", "intercept zone", "west coast"],
        "mapped out": ["mapped out", "visualized", "reconstructed", "plotted"],
        "telemetry logs": ["telemetry logs", "flight logs", "radar data", "telemetry records"],
        "wild": ["wild", "insane", "completely real", "mind-blowing"],
        "visually here": ["visually here", "in this visual guide", "in this short clip"]
    }
    for word, replacements in synonyms.items():
        if word in text:
            text = text.replace(word, random.choice(replacements), 1)
            
    # Parse general Spintax {option1|option2}
    pattern = re.compile(r'\{([^{}]+)\}')
    while True:
        match = pattern.search(text)
        if not match:
            break
        options = match.group(1).split('|')
        text = text.replace(match.group(0), random.choice(options), 1)
        
    return text

def safe_clipboard_paste(driver, element, text):
    """Safely copies and pastes text using a lock file to prevent parallel clipboard conflicts."""
    import time
    from selenium.webdriver.common.keys import Keys
    
    script_dir = get_script_dir()
    lock_file = os.path.join(script_dir, "clipboard.lock")
    
    # Wait for the clipboard to be free (up to 5 seconds)
    acquired = False
    for _ in range(50):
        if not os.path.exists(lock_file):
            try:
                with open(lock_file, "w") as f:
                    f.write("locked")
                acquired = True
                break
            except Exception:
                pass
        time.sleep(0.1)
        
    try:
        # Write to clipboard
        pyperclip.copy(text)
        time.sleep(0.1)
        # Paste into element
        element.send_keys(Keys.CONTROL + "v")
        time.sleep(0.3)
    finally:
        # Release the lock
        if acquired and os.path.exists(lock_file):
            try:
                os.remove(lock_file)
            except Exception:
                pass

def get_stealth_driver(port=9222):
    """
    Connects to a running Chrome instance on the given debugging port.
    Uses the persistent profile folder so all logins (Gmail, Facebook, Reddit, Twitter) are preserved.
    Suppresses the 'Chrome is controlled by automated test software' banner completely.
    Makes Selenium appear as a real human browser to websites.
    """
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    print(f"Connecting to your running Chrome browser on port {port}...")

    chrome_options = Options()

    # Connect to the already-running Chrome with your persistent login session
    chrome_options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
    # Suppress DevTools listening message
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--silent")
    # Disable features that sites use to detect bots
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")

    try:
        driver = webdriver.Chrome(options=chrome_options)

        # --- STEALTH: JS injection to mask navigator.webdriver flag ---
        # This makes document.querySelector checks by anti-bot systems return 'undefined'
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                window.chrome = { runtime: {} };
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """
        })

        print("  [OK] Connected! Running in stealth mode (no automation banner).")
        return driver

    except Exception as e:
        print(f"\nError: Could not connect to Chrome on port {port}.")
        print("Please ensure Chrome is running in remote debugging mode. Launch it with:")
        print(f'  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"')
        print(f'  --remote-debugging-port={port}')
        print(f'  --user-data-dir="f:\\mahesh perosnal work\\Youtube\\USA_YouTube_Machine\\chrome_session_profile_v2"')
        print(f"Details: {e}")
        import sys
        sys.exit(1)
