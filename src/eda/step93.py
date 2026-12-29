def same_board(saved, fresh):
    """Only rebind a saved PCB after the caller has verified the active board name."""
    if not fresh.get('view59'):
        return False
    if all(saved.get(k) == fresh.get(k) for k in ('view59','links57','groups61','head')):
        return True
    if not saved.get('tag87'):
        return False

    def signature(record):
        view = record['view59']
        pads = {ref: [p[:-1] if len(p)==9 and p[-1] is None else p for p in group]
                for ref, group in view['pads'].items()}
        sides = sorted((v['ref'], v['side']) for v in record['links57'])
        def label(s):
            words = s.split()
            return words[1:] if len(words)>1 and words[0]==words[1] else words
        bom = sorted((label(g['label']), sorted(g['refs']), g['qty'], g['valid']) for g in record['groups61'])
        if not (pads and sides and bom and view['border'] and view['layers']):
            raise ValueError('Incomplete PCB snapshot')
        return view['border'], view['layers'], pads, sides, bom

    return signature(saved) == signature(fresh)
