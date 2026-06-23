import os
import sys
import subprocess
import logging
import hmac
import hashlib
import json
import time
import requests
from celery import shared_task
from django.conf import settings
from companies.models import FactMlScores
from accounts.models import PartnerProfile

logger = logging.getLogger(__name__)

@shared_task
def run_ml_scoring_pipeline():
    """
    Celery task that automates the ML scoring engine.
    It:
      1. Records existing scores.
      2. Executes the Jupyter ML engine scripts to regenerate scores.
      3. Compares old vs. new scores.
      4. Dispatches webhook tasks for any changed company scores.
    """
    logger.info("Starting ML scoring pipeline run...")
    
    # 1. Capture old scores
    old_scores = {}
    try:
        latest_old_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
        old_scores = {score.symbol_id: score.overall_score for score in latest_old_scores}
    except Exception as e:
        logger.error(f"Error fetching current ML scores before pipeline run: {e}")
        
    # 2. Run ML Notebook execution script via subprocess
    # ROOT_DIR is c:\Nifty 100 project (3 directories up from ml_engine/tasks.py)
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    script_path = os.path.join(root_dir, 'notebooks', 'run_ml_engines.py')
    
    # Determine python executable in venv
    if sys.platform.startswith('win'):
        python_exec = os.path.join(root_dir, 'venv', 'Scripts', 'python.exe')
    else:
        python_exec = os.path.join(root_dir, 'venv', 'bin', 'python')
        
    if not os.path.exists(python_exec):
        python_exec = sys.executable  # Fallback to current environment python
        
    logger.info(f"Running ML engine script at {script_path} using {python_exec}...")
    
    try:
        result = subprocess.run(
            [python_exec, script_path],
            cwd=root_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=1800  # 30 minutes timeout
        )
        if result.returncode != 0:
            logger.error(f"ML engine script failed with exit code {result.returncode}.\nStderr: {result.stderr}")
            return f"ML Engine Error: {result.stderr}"
        logger.info("ML engine notebooks executed successfully.")
        
    except subprocess.TimeoutExpired:
        logger.error("ML engine script run timed out after 30 minutes.")
        return "ML Engine Error: Timeout"
    except Exception as e:
        logger.error(f"Failed to execute ML engine script: {e}")
        return f"ML Engine Error: {e}"
        
    # 3. Capture new scores
    new_scores = {}
    try:
        latest_new_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
        new_scores = {score.symbol_id: score.overall_score for score in latest_new_scores}
    except Exception as e:
        logger.error(f"Error fetching new ML scores after pipeline run: {e}")
        return "Scoring completed but failed to fetch new scores to check for updates."
        
    # 4. Compare and dispatch alerts
    update_count = 0
    for symbol, new_score in new_scores.items():
        old_score = old_scores.get(symbol)
        
        # If score changed or a new company was scored
        if old_score is None or float(old_score) != float(new_score):
            old_val = float(old_score) if old_score is not None else None
            new_val = float(new_score)
            
            logger.info(f"Score changed for {symbol}: {old_val} -> {new_val}. Triggering webhook dispatch...")
            dispatch_webhook_alert.delay(symbol, old_val, new_val)
            update_count += 1
            
    logger.info(f"ML scoring pipeline complete. Triggered webhook alerts for {update_count} companies.")
    return f"Pipeline execution success. Webhooks queued: {update_count}"


@shared_task
def dispatch_webhook_alert(symbol, old_score, new_score):
    """
    Celery task that dispatches a signed webhook alert to all active partners.
    """
    logger.info(f"Dispatching score update alert for {symbol} ({old_score} -> {new_score})...")
    
    partners = PartnerProfile.objects.filter(is_active=True, webhook_url__isnull=False)
    if not partners.exists():
        logger.info("No active partners with configured webhook URLs found. Skipping dispatch.")
        return "No webhooks configured."
        
    payload = {
        "event": "company_score_updated",
        "symbol": symbol,
        "old_score": old_score,
        "new_score": new_score,
        "timestamp": int(time.time())
    }
    
    payload_str = json.dumps(payload, sort_keys=True)
    success_count = 0
    failure_count = 0
    
    for partner in partners:
        url = partner.webhook_url
        secret = partner.webhook_secret or ""
        
        # Compute signature
        signature = hmac.new(
            secret.encode('utf-8'),
            payload_str.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Signature": signature,
            "User-Agent": "Bluestock-Webhook-Dispatcher/1.0"
        }
        
        try:
            logger.info(f"Sending webhook to {partner.company_name} at {url}...")
            response = requests.post(url, data=payload_str, headers=headers, timeout=10)
            if response.status_code in [200, 201, 202, 204]:
                logger.info(f"Webhook delivered successfully to {partner.company_name} (Status: {response.status_code})")
                success_count += 1
            else:
                logger.error(f"Webhook delivery failed for {partner.company_name} (Status: {response.status_code}, Response: {response.text})")
                failure_count += 1
        except Exception as e:
            logger.error(f"Exception during webhook delivery for {partner.company_name}: {e}")
            failure_count += 1
            
    return f"Webhook run complete. Successes: {success_count}, Failures: {failure_count}"
