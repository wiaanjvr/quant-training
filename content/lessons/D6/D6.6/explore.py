import numpy as np

losses=np.array([[0.2,0.4],[0.1,0.3]])
costs=np.array([2.,1.])
parameter=0.25
def calculate(penalty):
 if penalty<0: raise ValueError
 return float((losses.mean(axis=0)+penalty*costs).argmin())
result=calculate(parameter)
sensitivity=calculate(0.)
limitation=''
