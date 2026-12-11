from custom_components.roomwise.origin import OwnContexts, by_hand, classify


def test_origin():
    own = OwnContexts()
    own.add("c1", "stairs")
    assert classify("c1", None, None, own) == "roomwise"
    assert classify("c2", None, "user-1", own) == "app"
    assert classify("c3", "parent", None, own) == "automation"
    assert classify("c4", None, None, own) == "device"
    assert [by_hand(k) for k in ("roomwise", "app", "automation", "device")] == [False, True, True, True]


def test_switch_context_counts_by_hand():
    own = OwnContexts()
    own.add("c9", "kitchen_switch", by_hand=True)
    assert classify("c9", None, None, own) == "device" and own.owner("c9") == "kitchen_switch"


def test_own_contexts_forget_oldest():
    own = OwnContexts(keep=2)
    own.add("a", "x")
    own.add("b", "x")
    own.add("c", "x")
    assert own.owner("a") is None and own.owner("c") == "x"


def test_owner_of_none():
    assert OwnContexts().owner(None) is None
