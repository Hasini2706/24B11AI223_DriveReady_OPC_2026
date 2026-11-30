import os
import tempfile
import unittest
from tools import PACKAGES, save_booking

class TestTravelAgent(unittest.TestCase):
    def test_packages(self):
        self.assertIn("hyd", PACKAGES)
        self.assertEqual(PACKAGES["hyd"] * 3, 105000)

    def test_save_booking(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            csv_file = os.path.join(tmp_dir, "test_bookings.csv")
            booking = {
                "name": "hasini",
                "destination": "hyd",
                "travelers": 3,
                "date": "25th december",
                "visa": False,
                "total": 105000
            }
            save_booking(booking, path=csv_file)
            self.assertTrue(os.path.exists(csv_file))
            with open(csv_file, "r") as f:
                content = f.read()
            self.assertIn("hasini", content)
            self.assertIn("hyd", content)

if __name__ == "__main__":
    unittest.main()
