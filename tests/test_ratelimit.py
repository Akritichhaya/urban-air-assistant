from app.ratelimit import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_blocks_after_limit_then_recovers():
    clock = FakeClock()
    rl = RateLimiter(limit=2, window=10, clock=clock)
    assert rl.allow("a") and rl.allow("a") and not rl.allow("a")
    clock.now = 11
    assert rl.allow("a")


def test_clients_are_independent():
    rl = RateLimiter(limit=1, window=10)
    assert rl.allow("a") and rl.allow("b") and not rl.allow("a")


def test_memory_is_bounded():
    clock = FakeClock()
    rl = RateLimiter(limit=1, window=10, max_clients=5, clock=clock)
    for i in range(5):
        rl.allow(f"ip{i}")
    clock.now = 100
    rl.allow("new")
    assert rl.tracked_clients <= 2
