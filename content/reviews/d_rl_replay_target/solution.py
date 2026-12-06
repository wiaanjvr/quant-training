def review_target_td(reward, next_max, online, terminal):
    """Concept recall: rl.replay_target."""
    target=float(reward)+(0 if terminal else .99*float(next_max)); return {"target":target,"td":float(online)-target,"squared_td":(float(online)-target)**2}
