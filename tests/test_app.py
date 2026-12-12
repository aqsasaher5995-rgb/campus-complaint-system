"""Test cases for CampusPulse CUI (CSE-494).

Run from the project folder:   python -m unittest tests.test_app -v
Uses a temporary database, so the real complaints.db is never touched.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database  # noqa: E402

# Point the app at a throw-away database BEFORE app.py is imported
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
database.DB_PATH = _tmp.name

import app as campus  # noqa: E402


def login(client, identifier, password, role):
    return client.post("/login", data={"identifier": identifier,
                                       "password": password,
                                       "login_as": role},
                       follow_redirects=True)


class CampusPulseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        campus.app.config["TESTING"] = True
        cls.student = campus.app.test_client()
        cls.admin = campus.app.test_client()
        cls.student.post("/register", data={
            "full_name": "Test Student", "reg_no": "CUI/FA23-BSE-001/SWL",
            "email": "student@test.com", "password": "secret1"})

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass

    def test_tc1_valid_complaint_is_saved_as_pending(self):
        """TC1: a student submits a valid complaint; it appears as Pending."""
        login(self.student, "student@test.com", "secret1", "student")
        r = self.student.post("/student/complaints", data={
            "category": "Classroom", "title": "Projector not working",
            "location": "Block B - Room 104",
            "description": "The projector does not turn on at all."},
            follow_redirects=True)
        self.assertIn(b"Complaint submitted", r.data)
        self.assertIn(b"Projector not working", r.data)
        self.assertIn(b"Pending", r.data)

    def test_tc2_admin_updates_status_and_student_sees_it(self):
        """TC2: admin changes the status; the student sees the new status."""
        login(self.student, "student@test.com", "secret1", "student")
        self.student.post("/student/complaints", data={
            "category": "Electricity", "title": "Light is broken",
            "location": "Lab 2", "description": "Tube light flickers badly."})
        login(self.admin, "admin@cuisahiwal.edu.pk", "admin123", "admin")
        r = self.admin.post("/admin/complaints/1/status",
                            data={"status": "Resolved"}, follow_redirects=True)
        self.assertIn(b"updated to Resolved", r.data)
        r = self.student.get("/student")
        self.assertIn(b"Resolved", r.data)

    def test_tc3_negative_student_cannot_open_admin_page(self):
        """TC3 (negative): a student opening /admin is refused."""
        login(self.student, "student@test.com", "secret1", "student")
        r = self.student.get("/admin", follow_redirects=True)
        self.assertIn(b"not allowed", r.data)
        self.assertNotIn(b"Admin Dashboard", r.data)

    def test_tc4_negative_short_description_is_rejected(self):
        """TC4 (negative): a description under 10 characters is not saved."""
        login(self.student, "student@test.com", "secret1", "student")
        r = self.student.post("/student/complaints", data={
            "category": "Furniture", "title": "Broken chair",
            "location": "Room 5", "description": "short"},
            follow_redirects=True)
        self.assertIn(b"at least 10 characters", r.data)
        self.assertNotIn(b"Broken chair", r.data)

    def test_tc5_negative_wrong_password_is_rejected(self):
        """TC5 (negative): login with a wrong password fails."""
        c = campus.app.test_client()
        r = login(c, "student@test.com", "wrongpass", "student")
        self.assertIn(b"Incorrect password", r.data)

    def test_tc6_negative_short_password_registration_is_rejected(self):
        """TC6 (negative): registration with a 3-character password fails."""
        c = campus.app.test_client()
        r = c.post("/register", data={
            "full_name": "X", "reg_no": "CUI/FA23-BSE-999/SWL",
            "email": "x@test.com", "password": "abc"})
        self.assertIn(b"at least 6 characters", r.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)