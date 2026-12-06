import numpy as np

blend_period=np.array([[.8,.2],[.2,.8]])
parameter=0.0
def calculate(weight):
 if not 0<=weight<=1: raise ValueError
 return (blend_period[:,0]*weight+blend_period[:,1]*(1-weight)).tolist()
result=calculate(parameter)
sensitivity=calculate(1.0)
limitation=''
