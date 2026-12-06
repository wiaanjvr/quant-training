import numpy as np

def hard_vote(labels):
 a=np.asarray(labels)
 if a.ndim!=2 or not a.size: raise ValueError("label matrix required")
 out=[]
 for column in a.T:
  counts={int(value):int(np.sum(column==value)) for value in set(map(int,column))}
  winner=min(counts,key=lambda x:(-counts[x],x)); out.append(winner)
 return {"labels":out,"models":len(a)}
