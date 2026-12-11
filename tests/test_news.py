import tempfile
import unittest
from unittest.mock import Mock, patch
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image
import news

NOW = datetime(2026, 12, 11, 7, 5, tzinfo=timezone.utc)
HOT = dict(title="FTC challenges $2 billion acquisition of Example Company",
           source="FTC", summary="The commission announced a complaint about competition in a national wholesale market.",
           url="https://www.ftc.gov/example", published=NOW - timedelta(hours=3))

class NewsTest(unittest.TestCase):
    def test_direct_instagram_login_and_wrong_account_protection(self):
        with patch.dict("os.environ", {"GITHUB_REPOSITORY": "Ion08/the-business-reveal-autopost",
                                        "INSTAGRAM_ACCESS_TOKEN": "test-only"}):
            _, client = news.load_config()
        self.assertEqual(client.base, "https://graph.instagram.com/v26.0")
        self.assertEqual(news.legacy.GraphAPI("test-only").base, "https://graph.facebook.com/v26.0")
        api = Mock()
        api.request.side_effect = [{"user_id":"123", "username":"thebusinessreveal"},
                                   {"data":[{"quota_usage":0}]}]
        self.assertEqual(news.verify_instagram_account(api), "123")
        api.request.side_effect = None
        api.request.return_value = {"user_id":"123", "username":"another_account"}
        with self.assertRaises(news.legacy.PublishError):
            news.verify_instagram_account(api)

    def test_slot_is_local_and_bounded(self):
        self.assertEqual(news.eligible_slot(NOW), "2026-12-11-09")
        self.assertIsNone(news.eligible_slot(NOW + timedelta(minutes=21)))
        self.assertEqual(news.eligible_slot(datetime(2026, 7, 1, 6, 5, tzinfo=timezone.utc)), "2026-07-01-09")

    def test_skips_promotional_stale_duplicate_and_future_stories(self):
        old = dict(HOT, published=NOW-timedelta(days=4))
        future = dict(HOT, published=NOW+timedelta(days=1))
        promo = dict(HOT, title="Apple launches its new colors", source="Apple Newsroom")
        advisory = dict(HOT, title="Our latest fraud and scams advisory", source="Google")
        for item in (old, future, promo, advisory):
            self.assertIsNone(news.choose([item], NOW, []))
        self.assertIsNone(news.choose([HOT], NOW, [HOT]))
        repeat = dict(HOT, title=HOT["title"]+" today", url=HOT["url"]+"/update")
        self.assertIsNone(news.choose([repeat], NOW, [HOT]))
        self.assertEqual(news.choose([promo, HOT], NOW, [])["hook"], "Who gains leverage?")

    def test_policy_substance_drives_hook(self):
        policy = dict(HOT, source="SEC", title="SEC proposes a rule on off-channel communications")
        self.assertEqual(news.choose([policy], NOW, [])["hook"],
                         "When work chats become a compliance issue")

    def test_parser_rejects_offsite_and_cleans_links(self):
        xml = b"""<rss><channel><item><title>FTC merger enforcement case</title>
        <link>https://www.ftc.gov/item?track=1</link><pubDate>Fri, 11 Dec 2026 04:00:00 GMT</pubDate></item>
        <item><title>FTC business enforcement case</title><link>https://elsewhere.test/item</link>
        <pubDate>Fri, 11 Dec 2026 04:00:00 GMT</pubDate></item></channel></rss>"""
        self.assertEqual([r["url"] for r in news.parse_feed(xml,"FTC","https://www.ftc.gov/feed")],
                         ["https://www.ftc.gov/item"])

    def test_carousel_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = news.render(news.choose([HOT], NOW, []), Path(tmp))
            self.assertEqual(len(paths), 5)
            for p in paths:
                with Image.open(p) as im:
                    self.assertEqual((im.size, im.format), ((1080, 1350), "JPEG"))
