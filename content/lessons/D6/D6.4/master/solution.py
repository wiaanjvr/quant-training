import numpy as np

def audit_stacking(oof, targets, ridge, single_losses, blend_predictions):
 z=np.asarray(oof,float); y=np.asarray(targets,float); blend=np.asarray(blend_predictions,float)
 if z.ndim!=2 or y.shape!=(len(z),) or blend.shape!=y.shape or np.asarray(single_losses).shape!=(z.shape[1],) or ridge<0: raise ValueError("stack evidence invalid")
 a=np.column_stack((np.ones(len(z)),z)); coef=np.linalg.solve(a.T@a+ridge*np.eye(a.shape[1]),a.T@y); stack_loss=float(np.mean((y-a@coef)**2)); blend_loss=float(np.mean((y-blend)**2))
 best_single=float(min(single_losses))
 return {"stack_loss":stack_loss,"blend_loss":blend_loss,"best_single_loss":best_single,
 "weights":coef[1:].tolist(),"decision":"use_stack" if stack_loss<min(blend_loss,best_single) else "retain_simple",
 "limitations":"OOF features must be fold-local; meta-model selection needs a later held-out period."}
