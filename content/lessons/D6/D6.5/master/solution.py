import numpy as np

def audit_temporal_blend(blend_first, blend_second, blend_target, test_first, test_second, test_target):
 a=np.asarray(blend_first,float); b=np.asarray(blend_second,float); y=np.asarray(blend_target,float)
 ta=np.asarray(test_first,float); tb=np.asarray(test_second,float); ty=np.asarray(test_target,float)
 if not all(np.isfinite(x).all() for x in (a,b,y,ta,tb,ty)) or a.shape!=b.shape or b.shape!=y.shape or ta.shape!=tb.shape or tb.shape!=ty.shape: raise ValueError("blend and test periods must align")
 delta=a-b; w=float(np.dot(y-b,delta)/np.dot(delta,delta)) if np.dot(delta,delta)>0 else .5; w=min(1,max(0,w))
 pred=w*ta+(1-w)*tb; equal=(ta+tb)/2
 loss=float(np.mean((ty-pred)**2)); eq=float(np.mean((ty-equal)**2))
 return {"weight":w,"test_loss":loss,"equal_weight_loss":eq,"decision":"use_blend" if loss<eq else "retain_equal",
 "limitations":"The blend is fitted only on the earlier clean period; a short window can make the weight unstable."}
