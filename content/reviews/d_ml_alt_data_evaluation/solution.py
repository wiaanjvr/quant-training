def review_event_alignment(publication, trade, positive_hits, negative_hits):
    """Concept recall: ml.alt_data_evaluation."""
    available=float(publication)<=float(trade); return {"score":int(positive_hits)-int(negative_hits),"tradable":available,"usable":available and publication>=0}
