@echo off
echo ======================================================================
2026-07-11T20:13:16+05:30: LAUNCHING AUTO-PROMOTIONS (NON-BLOCKING)
======================================================================
python -u ..\USA_YouTube_Machine\automate_reddit_posts_debugging.py
python -u ..\USA_YouTube_Machine\automate_twitter_replies_debugging.py
python -u ..\USA_YouTube_Machine\automate_facebook_comments_debugging.py
echo ======================================================================
echo PROMOTIONS COMPLETED SUCCESSFULLY
echo ======================================================================
