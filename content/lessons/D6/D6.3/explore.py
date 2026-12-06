import numpy as np

probabilities=np.array([[.8,.2],[.2,.8],[.6,.4]])
parameter=0.3
def calculate(threshold):
 if not 0<=threshold<=1: raise ValueError
 p=probabilities.mean(axis=0); return {'mean':p.tolist(),'label':int(p[0]>=threshold)}
result=calculate(parameter)
sensitivity=calculate(.7)
limitation=''
