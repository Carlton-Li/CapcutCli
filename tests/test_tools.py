import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import draft_tools as D, srt_tools as S
def draft(segs):
    return {"tracks": [{"type": "text", "flag": 1, "segments": [{"id": str(i), "material_id": str(i), "target_timerange": dict({"duration": n}, **({"start": a} if a else {}))} for i, (a, n, _) in enumerate(segs)]}],
            "materials": {"texts": [{"id": str(i), "words": {"end_time": [e], "text": ["x"]}} for i, (_, _, e) in enumerate(segs)]}}
class T(unittest.TestCase):
    def test_cut_is_filled_to_next(self): self.assertEqual(D.fix(draft([(0, 500000, 4000), (3000000, 1000000, 1000)])), [("0", 500000, 3000000)])
    def test_cut_stops_at_words_end(self): self.assertEqual(D.fix(draft([(0, 500000, 2000), (9000000, 1000000, 1000)]))[0][2], 2000000)
    def test_complete_long_gap_untouched(self): self.assertEqual(D.fix(draft([(0, 1000000, 1000), (3000000, 1000000, 1000)])), [])
    def test_small_gap_closed(self): self.assertEqual(D.fix(draft([(0, 1000000, 1000), (1400000, 1000000, 1000)]))[0][2], 1400000)
    def test_title_track_untouched(self):
        d = draft([(0, 500000, 4000), (3000000, 1000000, 1000)]); d["tracks"][0].pop("flag"); self.assertEqual(D.fix(d), [])
    def test_srt(self):
        c = S.parse("1\n00:00:01,000 --> 00:00:01,200\n甲\n\n2\n00:00:02,000 --> 00:00:03,000\n乙\n".encode()); self.assertEqual(S.fill(c), 1)
        self.assertIn("00:00:01,000 --> 00:00:02,000", S.render(c))
if __name__ == "__main__": unittest.main()
