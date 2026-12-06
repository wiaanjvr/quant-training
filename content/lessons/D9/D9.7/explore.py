import re

def sentiment_alignment(texts, publication_hours, price_hours, positive, negative):
    """Sentiment alignment with explicit validation."""
    if not texts or len(texts)!=len(publication_hours) or len(texts)!=len(price_hours): raise ValueError("event columns must be equal and non-empty")
    pos=set(positive); neg=set(negative); rows=[]
    for text,pub,trade in zip(texts,publication_hours,price_hours):
        words=re.findall(r"[a-z]+",text.lower()); hits_p=sum(w in pos for w in words); hits_n=sum(w in neg for w in words)
        rows.append({"score":(hits_p-hits_n)/(1+len(words)),"tradable":float(pub)<=float(trade)})
    return {"rows":rows,"mean_score":sum(r['score'] for r in rows)/len(rows),"tradable_count":sum(r['tradable'] for r in rows),"events":len(rows)}

example_args = (['Profit rose', 'Loss widened'], [18, 7], [9, 9], ['profit'], ['loss'])

print("Demo loaded. The function runs, but no experiment variables have been created.")
