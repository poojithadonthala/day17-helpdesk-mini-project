import re


class ResponseCache:
    def __init__(self):
        self._data = {}

    @staticmethod
    def is_cacheable(question):
        write_actions = (
            "create", "reset", "delete", "update",
            "submit", "approve", "cancel", "modify"
        )
        words = set(re.findall(r"[a-z]+", question.lower()))
        return not any(action in words for action in write_actions)

    @staticmethod
    def _key(question):
        return " ".join(question.lower().split())

    def get(self, question):
        return self._data.get(self._key(question))

    def set(self, question, answer):
        if self.is_cacheable(question):
            self._data[self._key(question)] = answer
