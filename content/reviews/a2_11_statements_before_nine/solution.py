from concurrent.futures import ThreadPoolExecutor


def render_statements(client_ids, render, max_workers=4):
    """Render every client's statement on a thread pool.

    Returns client id -> statement text in the order of client_ids, with None where rendering failed.
    """
    statements = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [(client_id, pool.submit(render, client_id)) for client_id in client_ids]
        for client_id, future in futures:
            try:
                statements[client_id] = future.result()
            except RuntimeError:
                statements[client_id] = None
    return statements
