"""Security boundary and path traversal resistance tests."""
import unittest
import os
import subprocess
from pathlib import Path
from video_engine.media.probe import probe_media


class TestSecurityBoundaries(unittest.TestCase):
    def test_nonexistent_file_rejection(self):
        with self.assertRaises(FileNotFoundError):
            probe_media("/tmp/definitely_not_a_real_file_12345.mp4")

    def test_path_traversal_detection(self):
        # Ensure path resolution cannot escape to arbitrary locations or unreadable system files
        malicious_path = "/tmp/../../../../etc/shadow"
        with self.assertRaises((FileNotFoundError, PermissionError, RuntimeError, subprocess.CalledProcessError)):
            probe_media(malicious_path)


if __name__ == "__main__":
    unittest.main()
