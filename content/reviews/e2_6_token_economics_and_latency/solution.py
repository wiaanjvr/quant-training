def estimate_token_cost(requests, input_tokens, output_tokens, input_rate, output_rate):
    values=(requests,input_tokens,output_tokens)
    if any(not isinstance(x,int) or isinstance(x,bool) or x<0 for x in values) or requests==0:
        raise ValueError("non-negative counts and positive requests required")
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or x<0 for x in (input_rate,output_rate)):
        raise ValueError("non-negative USD per million rates required")
    per=(input_tokens*input_rate+output_tokens*output_rate)/1_000_000
    return {"cost_usd":per*requests,"cost_per_request_usd":per,"currency":"USD","input_output_units":"tokens"}
