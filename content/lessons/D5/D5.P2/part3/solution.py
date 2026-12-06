def regime_decision(event_week,alert_week,false_alarms,max_delay,max_false_alarms):
 if min(event_week,max_delay,max_false_alarms)<0 or false_alarms<0 or (alert_week is not None and alert_week<0): raise ValueError("invalid regime record")
 if alert_week is None or alert_week<event_week: return {"decision":"reject","delay":None,"false_alarms":false_alarms,"limitations":"The detector failed to issue an alert after the event or used hindsight."}
 delay=alert_week-event_week; decision="deploy" if delay<=max_delay and false_alarms<=max_false_alarms else "monitor"
 return {"decision":decision,"delay":delay,"false_alarms":false_alarms,"limitations":"Posterior regimes and alerts are online estimates, not crisis duration or loss forecasts."}
