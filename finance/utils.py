# // filepath: e:\Project2\bms\BMS\finance\utils.py
from .models import ActivityLog

def log_activity(actor, action_type, target, description="", metadata=None):
    try:
        ActivityLog.objects.create(
            actor=actor if getattr(actor, 'is_authenticated', False) else None,
            action_type=action_type,
            target_type=target.__class__.__name__ if target else '',
            target_id=str(getattr(target, 'pk', '') or getattr(target, 'id', '')),
            description=(description or "")[:500],
            metadata=metadata or {}
        )
    except Exception:
        # Do not block main flow if logging fails
        pass