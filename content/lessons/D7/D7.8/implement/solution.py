import math

def rnn_sequence(values, recurrent_weight, input_weight, bias):
    """Rnn sequence with explicit validation."""
    if not values: raise ValueError("sequence must not be empty")
    if not all(math.isfinite(float(v)) for v in values+([] if isinstance(values,list) else [])):
        raise ValueError("sequence must be finite")
    if not all(math.isfinite(float(v)) for v in (recurrent_weight,input_weight,bias)):
        raise ValueError("state parameters must be finite")
    h=0.0; states=[]
    for x in values:
        h=math.tanh(float(recurrent_weight)*h+float(input_weight)*float(x)+float(bias)); states.append(h)
    return {"states":states,"final":h,"maximum":max(states),"steps":len(states)}
