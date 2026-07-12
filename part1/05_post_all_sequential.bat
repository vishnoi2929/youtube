@echo off
title USA YouTube Machine - Sequential Automation Launcher
echo ======================================================================
echo          USA YOUTUBE MACHINE - SEQUENTIAL AUTOMATION LAUNCHER
echo ======================================================================
echo.
echo This runner will launch Reddit, Twitter(X), and Facebook automations
echo sequentially (one after another) in your open Chrome remote debugging window.
echo.
echo CRITICAL: Ensure you have Google Chrome open in Remote Debugging mode!
echo.
pause

echo.
echo ======================================================================
echo [STAGE 1/3] LAUNCHING REDDIT SUBMISSIONS AUTOMATION
echo ======================================================================
python -u ..\USA_YouTube_Machine\automate_reddit_posts_debugging.py

echo.
echo ======================================================================
echo [STAGE 2/3] LAUNCHING TWITTER/X REPLIES AUTOMATION
echo ======================================================================
python -u ..\USA_YouTube_Machine\automate_twitter_replies_debugging.py

echo.
echo ======================================================================
echo [STAGE 3/3] LAUNCHING FACEBOOK COMMENTS AUTOMATION
echo ======================================================================
python -u ..\USA_YouTube_Machine\automate_facebook_comments_debugging.py

echo.
echo ======================================================================
echo SUCCESS: All promotion stages have completed sequentially!
echo ======================================================================
echo.
pause
