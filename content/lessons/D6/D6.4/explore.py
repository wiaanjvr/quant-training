import numpy as np

oof=np.array([[.1,.2],[.8,.6],[.3,.4]])
parameter=0.5
def calculate(scale):
 if not 0<=scale<=1: raise ValueError
 return (oof[:,0]*scale+oof[:,1]*(1-scale)).tolist()
result=calculate(parameter)
sensitivity=calculate(0.)
limitation=''
