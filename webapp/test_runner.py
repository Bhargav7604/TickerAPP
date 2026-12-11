"""Test runner that empties every cache before each test, so cached feeds and broker results never leak between tests."""
import unittest

from django.core.cache import caches
from django.test.runner import DiscoverRunner


class CacheClearingResult(unittest.TextTestResult):
    def startTest(self, test):
        for cache in caches.all():
            cache.clear()
        super().startTest(test)


class TestRunner(DiscoverRunner):
    def get_resultclass(self):
        return super().get_resultclass() or CacheClearingResult
