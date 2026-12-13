import unittest, tempfile
from pathlib import Path
from engine import *
class Tests(unittest.TestCase):
 def test_boundary(self): self.assertEqual(round_boundary(900),1800)
 def test_rollback(self): self.assertTrue(rollback_blocked([(100,70),(120,54)],120,54))
 def test_old_rollback(self): self.assertFalse(rollback_blocked([(1,70)],120,54))
 def test_no_unsupported_buy(self):
  q=Quote("test","up",40,39,300,120)
  self.assertEqual(safety_decision(q,[],0,9,12),"OBSERVE_INSUFFICIENT_EVIDENCE")
 def test_hold(self): self.assertTrue(hold_position(95))
 def test_ledger_persists(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"ledger.db"
   a=Ledger(p)
   for _ in range(4): self.assertTrue(a.reserve_paper_buy("A"))
   a.db.close()
   b=Ledger(p)
   self.assertEqual(b.count("A"),4)
   self.assertFalse(b.reserve_paper_buy("A"))
   b.db.close()
 def test_challenge(self): self.assertEqual(challenge_state(realized_cents=200,reserved_cents=100)["available_cents"],1100)
if __name__=="__main__": unittest.main()
