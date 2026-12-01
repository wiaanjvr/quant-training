def last_change(store, commit_id, path):
    """The newest commit, walking back from commit_id, that changed the file at path; None if none did.

    Returns a dict with the keys "id", "author", "date" and "message".
    """
    while commit_id is not None:
        record = store[commit_id]
        parent_id = record["parents"][0] if record["parents"] else None
        parent_files = store[parent_id]["files"] if parent_id is not None else {}
        # .get gives None for an absent file, so adding and deleting both count as changes
        if record["files"].get(path) != parent_files.get(path):
            return {"id": commit_id, "author": record["author"], "date": record["date"], "message": record["message"]}
        commit_id = parent_id
    return None
