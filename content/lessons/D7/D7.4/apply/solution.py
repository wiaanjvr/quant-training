import torch

def torch_linear_step(inputs, targets, weights, bias, learning_rate=0.1):
    """Torch linear step with explicit validation."""
    if not inputs or len(inputs) != len(targets) or len(inputs[0]) != len(weights):
        raise ValueError("inputs, targets and weights have incompatible shapes")
    x=torch.tensor(inputs,dtype=torch.float32); y=torch.tensor(targets,dtype=torch.float32)
    w=torch.tensor(weights,dtype=torch.float32,requires_grad=True)
    b=torch.tensor(float(bias),dtype=torch.float32,requires_grad=True)
    prediction=x @ w + b
    initial_loss=torch.mean((prediction-y)**2)
    initial_loss.backward()
    with torch.no_grad():
        w -= learning_rate*w.grad; b -= learning_rate*b.grad
    final=x @ (w) + b
    return {"initial_loss":float(initial_loss.detach()),"weights":[float(v) for v in w],"bias":float(b),"predictions":[float(v) for v in final]}
