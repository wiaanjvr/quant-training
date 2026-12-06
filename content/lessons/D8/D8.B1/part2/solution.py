def rebalancing_policy_value(baseline_rewards, agent_rewards, block_count, discount=0.99):
    """Integrated boss assessment: Implementation."""
    if not baseline_rewards or len(baseline_rewards)!=len(agent_rewards) or block_count<1: raise ValueError("reward paths and block count are invalid")
    def ret(xs): return sum((discount**i)*x for i,x in enumerate(xs))
    a=ret(agent_rewards); b=ret(baseline_rewards); raw=[x-y for x,y in zip(agent_rewards,baseline_rewards)]
    return {"agent_return":a,"baseline_return":b,"difference":a-b,"effective_blocks":min(block_count,len(raw)),"agent_wins":sum(v>0 for v in raw)}
