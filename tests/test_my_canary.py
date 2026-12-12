from lab.canary import StickyRouter


def test_sticky_session_does_not_flip_when_percent_increases():
    router = StickyRouter(salt="test-salt")
    sid = next(f"sess-{i}" for i in range(1000) if 5 <= router.bucket(f"sess-{i}") < 25)

    router.set_percent(5)
    assert router.assign(sid) == "stable"

    # Tăng tỉ lệ canary 5% -> 25% -> 50%: session đang mở không được đổi cohort
    router.set_percent(25)
    assert router.assign(sid) == "stable"

    router.set_percent(50)
    assert router.assign(sid) == "stable"


def test_abort_routes_new_sessions_to_stable_and_drains_existing_canary():
    router = StickyRouter(salt="test-salt")
    router.set_percent(50)

    canary_sids = []
    stable_sids = []
    for i in range(20):
        sid = f"sess-{i}"
        if router.assign(sid) == "canary":
            canary_sids.append(sid)
        else:
            stable_sids.append(sid)

    assert canary_sids, "Expected at least one canary session at 50%"

    draining = router.abort()
    assert router.aborted is True
    assert router.canary_percent == 0
    assert draining == sorted(canary_sids)

    # Session canary đang mở vẫn giữ nguyên để drain có kiểm soát
    for sid in canary_sids:
        assert router.assign(sid) == "canary"

    # Session mới luôn đi stable sau khi abort
    assert router.assign("new-session-after-abort") == "stable"
