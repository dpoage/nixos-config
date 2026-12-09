import json
import unittest

from jobrun.codec import DecodeError, decode, encode
from jobrun.events import Cancelled, Exit, Finished, Heartbeat, Retried, Scheduled, Started

SAMPLES = [
    Scheduled("build", 5, 9),
    Started("build", 6, 1),
    Heartbeat("build", 7),
    Finished("build", 8, Exit("code", 0)),
    Finished("build", 8, Exit("signal", 9)),
    Retried("build", 9, 2, "timeout"),
    Cancelled("build", 10),
]


class CodecTests(unittest.TestCase):
    def test_round_trip(self):
        for event in SAMPLES:
            with self.subTest(event=event):
                self.assertEqual(decode(encode(event)), event)

    def test_document_shape(self):
        doc = json.loads(encode(Scheduled("build", 5, 9)))
        self.assertEqual(doc, {"v": 2, "kind": "scheduled", "job": "build", "at": 5, "due": 9})

    def test_compact_sorted_encoding(self):
        self.assertEqual(encode(Heartbeat("a", 1)), '{"at":1,"job":"a","kind":"heartbeat","v":2}')

    def test_finished_nests_exit(self):
        doc = json.loads(encode(Finished("a", 1, Exit("code", 3))))
        self.assertEqual(doc["exit"], {"kind": "code", "value": 3})

    def test_unknown_kind_rejected(self):
        with self.assertRaisesRegex(DecodeError, "unknown kind"):
            decode('{"v":2,"kind":"nope","job":"a","at":1}')

    def test_bad_json_rejected(self):
        with self.assertRaisesRegex(DecodeError, "not JSON"):
            decode("{")

    def test_non_object_rejected(self):
        with self.assertRaisesRegex(DecodeError, "JSON object"):
            decode("[1]")

    def test_version_must_be_supported(self):
        with self.assertRaisesRegex(DecodeError, "unsupported schema version"):
            decode('{"v":1,"kind":"heartbeat","job":"a","at":1}')
        with self.assertRaisesRegex(DecodeError, "unsupported schema version"):
            decode('{"v":true,"kind":"heartbeat","job":"a","at":1}')

    def test_missing_field_is_decode_error(self):
        with self.assertRaisesRegex(DecodeError, "bad scheduled"):
            decode('{"v":2,"kind":"scheduled","job":"a","at":1}')

    def test_invalid_field_is_decode_error(self):
        with self.assertRaises(DecodeError):
            decode('{"v":2,"kind":"started","job":"a","at":1,"attempt":0}')

    def test_decode_error_is_value_error(self):
        self.assertTrue(issubclass(DecodeError, ValueError))

    def test_encode_rejects_non_event(self):
        with self.assertRaises(TypeError):
            encode(object())


if __name__ == "__main__":
    unittest.main()
