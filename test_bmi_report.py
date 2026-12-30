import csv
from datetime import datetime
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from flask import Flask

# Importing trackman initializes the application immediately.
config = Path(__file__).resolve().parent / 'config' / 'testing.py'
with patch.dict(os.environ, APP_CONFIG_PATH=str(config)):
    from trackman import db
    from trackman.admin.views import reports_bmi
    from trackman.models import Track, TrackLog


class BMIReportTest(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(SQLALCHEMY_DATABASE_URI='sqlite://',
                               SQLALCHEMY_TRACK_MODIFICATIONS=False,
                               TRACKMAN_NAME='Test station')
        db.init_app(self.app)
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        db.create_all()

    def test_export_orders_plays_within_selected_day(self):
        for title, played in [('Last', '2025-06-02 23:59:59'),
                              ('Before', '2025-06-01 23:59:59'),
                              ('First', '2025-06-02 00:00:00'),
                              ('Second', '2025-06-02 00:00:00'),
                              ('After', '2025-06-03 00:00:00')]:
            play = TrackLog(None, None)
            play.track = Track(title, 'Artist', 'Album', 'Label')
            play.played = datetime.fromisoformat(played)
            db.session.add(play)
        db.session.commit()

        form = {'dtstart': '2025-06-02', 'dtend': '2025-06-02'}
        with self.app.test_request_context(method='POST', data=form):
            body, _ = reports_bmi.__wrapped__()
        rows = csv.reader(io.StringIO(body))
        self.assertEqual([row[2] for row in rows], ['First', 'Second', 'Last'])
