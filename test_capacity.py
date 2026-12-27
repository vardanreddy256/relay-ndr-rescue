import unittest
from unittest.mock import patch
from tms import throttle,limits,digest

class Capacity(unittest.TestCase):
    def test_interactive_capacity(self):
        key='unit-test-only'
        limits.pop(digest(key),None)
        with patch('tms.time.monotonic',return_value=100), patch('tms.time.sleep',side_effect=TimeoutError):
            for _ in range(22): throttle(key,True)
            with self.assertRaises(TimeoutError): throttle(key,True)
            for _ in range(8): throttle(key)
            with self.assertRaises(TimeoutError): throttle(key)
        with patch('tms.time.monotonic',return_value=161):
            throttle(key,True)
        limits.pop(digest(key),None)
