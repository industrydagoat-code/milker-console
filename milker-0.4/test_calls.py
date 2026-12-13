import unittest,os
from unittest.mock import patch
from test_milker import frame
import alerts
class Calls(unittest.TestCase):
 def test_sequence(self):
  with patch.dict(os.environ,dict(MILKER_ROUTING="calls",MILKER_PRIORITY="1"),clear=True),patch('alerts.routes',return_value={'Telegram':1,'Discord':2}),patch('threading.Thread.start'):
   p=alerts.Push()
   for k in ['BUY','BUY','REVERSAL','EXIT','HOLD']:
    p.submit(dict(kind=k,words=['BTC',k],text=k,a='BTC',ts=10,priority=1))
   for q in p.queues.values():
    self.assertEqual(q.qsize(),3)
    for k in ['BUY','REVERSAL','EXIT']:self.assertIn(k,q.get_nowait()[1])
 def test_round(self):
  f=frame(1750)
  r=[dict(kind='≥$1000',priority=3,a='BTC',evidence=dict(ts=1750,ticker=f['quotes']['BTC']['ticker'],side=0))]
  state={}
  self.assertEqual([x['kind'] for x in alerts.important(state,f,r)],['FINAL','MAJOR'])
  self.assertFalse(alerts.important(state,f,r))
