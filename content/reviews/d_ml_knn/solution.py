def review_r_d_ml_knn(query, train, k):
    """Recall K-nearest neighbours with a direct private-wealth example."""
    if not train or not isinstance(k,int) or not 0<k<=len(train): raise ValueError("k")
    q=list(map(float,query)); near=[]
    for x,y in train:
        if len(x)!=len(q): raise ValueError("dimension")
        near.append((sum((float(a)-float(b))**2 for a,b in zip(q,x)),y))
    labels=[v for _,v in sorted(near)[:k]]; return sorted(set(labels),key=lambda x:(-labels.count(x),str(x)))[0]
