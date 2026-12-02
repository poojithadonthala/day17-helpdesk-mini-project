from response_cache import ResponseCache


def test_cache_stores_and_retrieves_answer():
    cache = ResponseCache()
    cache.set("What is the probation period?", "Six months")
    assert cache.get("What is the probation period?") == "Six months"


def test_cache_ignores_case_and_extra_spaces():
    cache = ResponseCache()
    cache.set("What is the probation period?", "Six months")
    assert cache.get("  WHAT IS THE PROBATION PERIOD?  ") == "Six months"


def test_write_action_is_not_cacheable():
    assert ResponseCache.is_cacheable(
        "Create a support ticket for student01"
    ) is False


def test_read_question_is_cacheable():
    assert ResponseCache.is_cacheable(
        "What is the probation period?"
    ) is True
