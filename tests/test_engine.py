import importlib.util, json, tempfile, unittest
from datetime import date
from pathlib import Path

SPEC=importlib.util.spec_from_file_location("engine",Path(__file__).parents[1]/"src"/"ads_automation"/"main.py")
engine=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(engine)

class EngineTests(unittest.TestCase):
  def setUp(self): self.cfg=engine.DEFAULTS.copy(); self.today=date(2026,5,1)
  def test_goal_math(self):
    self.assertEqual(round(78/.10/.015),52000)
  def test_negative_requires_click_spend_and_nonbrand(self):
    rows=[{"date":"2026-04-20","search_term":"cheap","campaign":"c","sku":"s","click":15,"spend":12,"sales":0,"order":0,"impression":1000,"match_type":"BROAD"}]
    reports={"advertised_product":[],"search_term":rows,"inventory":[{"sku":"s","price":5,"snapshot_date":"2026-05-01","status":"2"}]}
    actions,*_=engine.plan(self.cfg,reports,self.today)
    self.assertEqual(actions[0]["rule_id"],"R04")
  def test_brand_negative_is_approval(self):
    self.cfg["brand_terms"]=["ourbrand"]
    reports={"advertised_product":[],"search_term":[{"date":"2026-04-20","search_term":"ourbrand cheap","campaign":"c","sku":"s","click":15,"spend":12,"sales":0,"order":0,"impression":1000,"match_type":"BROAD"}],"inventory":[{"sku":"s","price":5,"snapshot_date":"2026-05-01","status":"2"}]}
    actions,*_=engine.plan(self.cfg,reports,self.today)
    self.assertEqual(actions[0]["status"],"PENDING_APPROVAL")
  def test_stockout_is_p0(self):
    reports={"advertised_product":[],"search_term":[],"inventory":[{"sku":"s","snapshot_date":"2026-05-01","status":"0","available":0}]}
    actions,*_=engine.plan(self.cfg,reports,self.today)
    self.assertEqual((actions[0]["rule_id"],actions[0]["action"]),("R10","PAUSE_ADGROUP"))
  def test_bid_guardrail_clamps(self):
    a=engine.action("R11","P1",{"campaign":"c"},"BID_ADJUST",None,{"delta":.2},{},"x",self.today)
    self.assertEqual(engine.guard(self.cfg,[a])[0]["after"]["delta"],.15)
  def test_weekly_auto_winner_requires_approval(self):
    reports={"advertised_product":[{"date":"2026-04-20","campaign":"auto","sku":"s","impression":1000,"click":100,"spend":50,"sales":300,"order":20}],"search_term":[{"date":"2026-04-20","search_term":"blue widget","campaign":"auto","sku":"s","match_type":"AUTO","impression":1000,"click":20,"spend":10,"sales":50,"order":2}],"inventory":[{"sku":"s","price":20,"snapshot_date":"2026-05-04","status":"2"}]}
    actions,*_=engine.plan(self.cfg,reports,date(2026,5,4))
    self.assertTrue(any(a["rule_id"]=="R06" and a["status"]=="PENDING_APPROVAL" for a in actions))
  def test_validation_rejects_missing_columns(self):
    errors=engine.validate({"advertised_product":[{"date":"2026-04-20"}],"search_term":[{"date":"2026-04-20"}],"inventory":[{"sku":"s"}]})
    self.assertTrue(errors)
  def test_schedule_writes_dry_run_plan(self):
    with tempfile.TemporaryDirectory() as tmp:
      root=Path(tmp); cfg=root/"settings.json"; cfg.write_text(json.dumps(self.cfg)); args=type("A",(),{"config":str(cfg),"output":str(root/"out"),"today":"2026-05-01","event":"scale","campaign":["campaign-a"]})()
      engine.schedule(args)
      result=json.loads((root/"out"/"2026-05-01"/"schedule_scale.json").read_text(encoding="utf-8"))
      self.assertEqual((result[0]["action"],result[0]["after"]["ratio"]),("SCALE_BIDS",.3))

  def test_duplicate_inventory_sku_is_rejected(self):
    base={"date":"2026-05-01","campaign":"c","sku":"s","impression":1,"click":0,"spend":0,"sales":0,"order":0}
    term={k:v for k,v in base.items() if k!="sku"}; term["search_term"]="x"; term["sku"]="s"
    reports={"advertised_product":[base],"search_term":[term],"inventory":[{"sku":"s","status":"2","available":10},{"sku":"s","status":"0","available":0}]}
    errors=engine.validate(reports)
    self.assertTrue(any("duplicate" in e.lower() for e in errors), errors)

if __name__=="__main__": unittest.main()
