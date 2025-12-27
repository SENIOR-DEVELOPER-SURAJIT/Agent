from agent_starter_pack.rag import store


def test_add_and_search():
    # clear store
    store.passages = []
    store._recompute()
    store.add_document('d1', 'This is a document about cats and dogs. Cats are friendly.')
    store.add_document('d2', 'This document discusses quantum physics and particles.')
    res = store.search('cats', k=3)
    assert len(res) >= 1
    top = res[0][0]
    assert 'cat' in top.text.lower() or 'cats' in top.text.lower()
