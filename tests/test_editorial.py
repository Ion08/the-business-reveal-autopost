import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import editorial_publish as p

class EditorialTest(unittest.TestCase):
    def test_slots_and_delays(self):
        for slot, hour in enumerate(p.SLOTS):
            self.assertEqual(p.due(datetime.datetime(2026,12,12,hour,35,tzinfo=p.TZ)),slot)
            self.assertEqual(p.due(datetime.datetime(2026,12,12,hour+1,15,tzinfo=p.TZ)),slot)
            self.assertIsNone(p.due(datetime.datetime(2026,12,12,hour+1,16,tzinfo=p.TZ)))
    def test_empty_queue(self):
        self.assertEqual(p.validate("2040-01-01"),[])
    def test_unknown_publication_never_retried(self):
        with tempfile.TemporaryDirectory() as base:
            f=Path(base)/"state.json"
            f.write_text(json.dumps({"2026-12-12/0":{"status":"attempting"}}))
            with patch.object(p,"STATE",f), patch.object(p,"req") as meta:
                with self.assertRaisesRegex(ValueError,"Unresolved"):
                    p.publish("2026-12-12",{"slot":0},"a"*40)
                meta.assert_not_called()
    def test_wrong_account_blocks(self):
        with patch.object(p,"req",return_value={"user_id":p.IG,"username":"wrong"}) as meta:
            with self.assertRaisesRegex(ValueError,"expected account"):
                p.account()
            self.assertEqual(meta.call_count,1)

if __name__ == "__main__":
    unittest.main()
