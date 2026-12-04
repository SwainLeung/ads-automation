import importlib.util
import unittest
from datetime import date
from pathlib import Path

SPEC=importlib.util.spec_from_file_location("engine",Path(__file__).parents[1]/"src"/"ads_automation"/"main.py")
engine=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(engine)

REPORTS={"advertised_product":[],"search_term":[],"inventory":[]}

class ConfigGuardTests(unittest.TestCase):
  def setUp(self):
    self.cfg=engine.DEFAULTS.copy()
    self.today=date(2026,5,1)

  def test_plan_rejects_non_positive_budget_cap(self):
    self.cfg["budget_cap"]=0
    with self.assertRaises(ValueError):
      engine.plan(self.cfg,REPORTS,self.today)

  def test_plan_rejects_non_positive_max_daily_actions(self):
    self.cfg["max_daily_actions"]=0
    with self.assertRaises(ValueError):
      engine.plan(self.cfg,REPORTS,self.today)

if __name__=="__main__":
  unittest.main()
