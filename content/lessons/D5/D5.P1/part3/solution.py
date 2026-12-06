def volatility_decision(garch_loss,baseline_loss,materiality,persistence):
 if min(garch_loss,baseline_loss,materiality)<0 or not 0<=persistence<1: raise ValueError("invalid volatility decision")
 improvement=baseline_loss-garch_loss
 decision="deploy" if improvement>=materiality else ("monitor" if improvement>0 else "reject")
 return {"decision":decision,"improvement":improvement,"persistence":float(persistence),"materiality":float(materiality),"limitations":"A locked QLIKE gain does not estimate tail loss, liquidity gaps or future regime persistence."}
