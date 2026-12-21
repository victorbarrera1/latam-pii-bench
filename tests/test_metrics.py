from bench.evaluate import covered, score


def test_partial_mask_is_a_miss():
    gold = {"start": 10, "end": 22}
    assert not covered(gold, [(10, 16, "X")])
    assert covered(gold, [(10, 16, "X"), (16, 22, "Y")])
    assert covered(gold, [(5, 30, "X")])


def test_score_counts_false_alarms_and_negatives():
    doc = {
        "country": "CL",
        "spans": [{"start": 0, "end": 5, "kind": "CL_RUT", "variant": "valid", "keyword": True}],
        "negatives": [{"start": 10, "end": 14, "label": "price"}],
    }
    r = score([doc], [[(0, 5, "CL_RUT"), (10, 12, "X")]])
    assert r["recall"] == 1.0
    assert r["precision"] == 0.5
    assert r["negatives_flagged_rate"] == 1.0
    assert r["false_alarms_per_1000_docs"] == 1000.0
