from __future__ import annotations

import argparse, csv, hashlib, json, re, sys, uuid
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

DEFAULTS = {"mode":"DRY_RUN","target_order":78,"target_cvr":.10,"target_ctr":.015,"target_acos":.25,"gross_margin":.35,"cvr_floor":.08,"cvr_boost_threshold":.15,"order_boost_threshold":2,"click_neg_threshold":10,"attribution_lag_days":7,"new_product_grace_days":14,"inv_dos_pause":14,"inv_dos_reduce":21,"inv_snapshot_max_age_days":3,"bid_step_max":.15,"bid_cooldown_days":7,"max_daily_actions":500,"brand_terms":[],"protected_terms":[],"category_min_bid":.10,"default_price":20.,"max_new_per_week":10,"ad_schedule_tz":"America/New_York","off_hour_bid_ratio":.30,"budget_cap":1000.,"account_daily_budget":1000.}
ALIASES = {"impressions":"impression","impression":"impression","clicks":"click","click":"click","spend":"spend","cost":"spend","sales":"sales","attributed_sales_7d":"sales","orders":"order","order":"order","purchases":"order","campaign name":"campaign","campaign":"campaign","campaign id":"campaign_id","ad group id":"ad_group_id","customer search term":"search_term","search term":"search_term","search_term":"search_term","targeting":"targeting","match type":"match_type","match_type":"match_type","advertised sku":"sku","sku":"sku","date":"date","start date":"date","placement":"placement","fba-inventory-level-health-status":"status","status":"status","available":"available","inbound-quantity":"inbound","days-of-supply":"days_of_supply","units-shipped-t30":"units_shipped_t30","price":"price","snapshot_date":"snapshot_date","inventory date":"snapshot_date","daily budget":"budget","budget":"budget","budget utilization":"budget_utilization","budget_utilization":"budget_utilization","bid":"bid","impression share":"impression_share","product launch date":"launch_date"}
NUMERIC = {"impression","click","spend","sales","order","available","inbound","days_of_supply","units_shipped_t30","price","budget","budget_utilization","bid","impression_share"}

def normal(s): return re.sub(r"\s+", " ", (s or "").strip().lower().replace("-", "_"))
def num(v):
    try: return float(str(v or "0").replace("$","").replace(",",""))
    except ValueError: return 0.0
def day(v):
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%Y/%m/%d"):
        try: return datetime.strptime(str(v),fmt).date()
        except ValueError: pass
    raise ValueError(f"unsupported date: {v}")
def safe_ratio(a,b): return a/b if b else 0.0
def metrics(r):
    return {"ctr":safe_ratio(r["impression"],r["click"]) if False else safe_ratio(r["click"],r["impression"]),"cpc":safe_ratio(r["spend"],r["click"]),"cvr":safe_ratio(r["order"],r["click"]),"acos":safe_ratio(r["spend"],r["sales"]),"roas":safe_ratio(r["sales"],r["spend"])}

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows=[]
        for raw in csv.DictReader(f):
            r={}
            for k,v in raw.items(): r[ALIASES.get(normal(k), normal(k))]=v
            for k in NUMERIC:
                if k in r: r[k]=num(r[k]) / (100 if "cents" in path.name.lower() and k in {"spend","sales"} else 1)
            rows.append(r)
        return rows

def aggregate(rows, keys):
    out={}
    for r in rows:
        key=tuple(r.get(k,"") for k in keys)
        a=out.setdefault(key,{k:r.get(k,"") for k in keys}|{"impression":0.,"click":0.,"spend":0.,"sales":0.,"order":0.})
        for x in ("impression","click","spend","sales","order"): a[x]+=num(r.get(x))
    return list(out.values())

def validate(reports):
    required={"advertised_product":{"date","campaign","sku","impression","click","spend","sales","order"},"search_term":{"date","campaign","search_term","impression","click","spend","sales","order"},"inventory":{"sku","status","available"}}
    errors=[]
    for name, fields in required.items():
        rows=reports.get(name,[])
        if not rows: errors.append(f"{name}: empty") ; continue
        missing=fields-set().union(*(set(r) for r in rows))
        if missing: errors.append(f"{name}: missing columns {', '.join(sorted(missing))}")
        if name=="inventory":
            seen=set(); duplicates=set()
            for row in rows:
                sku=str(row.get("sku","")).strip()
                if sku and sku in seen: duplicates.add(sku)
                if sku: seen.add(sku)
            if duplicates: errors.append(f"{name}: duplicate sku {', '.join(sorted(duplicates))}")
        for n,r in enumerate(rows,1):
            if r.get("date"):
                try: day(r["date"])
                except ValueError: errors.append(f"{name}: bad date at row {n}")
    return errors

def action(rule, priority, entity, kind, before, after, evidence, rationale, today, approval=False):
    seed="|".join([rule,json.dumps(entity,sort_keys=True,default=str),kind,today.isoformat()])
    return {"action_id":str(uuid.uuid4()),"idempotency_key":"sha256:"+hashlib.sha256(seed.encode()).hexdigest(),"rule_id":rule,"priority":priority,"entity":entity,"action":kind,"before":before,"after":after,"evidence":evidence,"rationale":rationale,"guardrails":{},"mode":"DRY_RUN","status":"PENDING_APPROVAL" if approval else "PENDING_REVIEW"}

def validate_config(cfg):
    for key in ("budget_cap","account_daily_budget","max_daily_actions"):
        if num(cfg.get(key)) <= 0: raise ValueError(f"{key} must be > 0")
    if num(cfg.get("default_price")) < 0: raise ValueError("default_price must be >= 0")

def plan(cfg, reports, today):
    validate_config(cfg)
    cutoff=today-timedelta(days=int(cfg["attribution_lag_days"])); start=cutoff-timedelta(days=30)
    alerts=[]; actions=[]
    def usable(rows): return [r for r in rows if r.get("date") and start <= day(r["date"]) <= cutoff]
    ap, st, pl = usable(reports.get("advertised_product",[])), usable(reports.get("search_term",[])), usable(reports.get("placement",[]))
    inv={r.get("sku"):r for r in reports.get("inventory",[]) if r.get("sku")}
    # R10 P0 stock fuse, only fresh inventory snapshots.
    for sku,r in inv.items():
        snap=day(r.get("snapshot_date",today.isoformat()))
        if (today-snap).days > cfg["inv_snapshot_max_age_days"]: alerts.append(f"Inventory stale for {sku}; no automatic pause"); continue
        status=str(r.get("status","")).lower(); dos=num(r.get("days_of_supply")) or safe_ratio(num(r.get("available")),safe_ratio(num(r.get("units_shipped_t30")),30))
        if status in {"0","out of stock","out_of_stock"} or (status in {"1","low inventory","low_inventory"} and dos < cfg["inv_dos_pause"]):
            actions.append(action("R10","P0",{"level":"sku","sku":sku},"PAUSE_ADGROUP",None,{"paused":True},{"dos":dos,"status":status},"库存熔断",today))
        elif status in {"1","low inventory","low_inventory"} and dos < cfg["inv_dos_reduce"]:
            actions.append(action("R10","P0",{"level":"sku","sku":sku},"BID_ADJUST",None,{"delta":-.30},{"dos":dos,"status":status},"低库存，降低出价",today))
    # R04 term negatives with brand/ASIN protection.
    for r in aggregate(st,["search_term","campaign","ad_group_id","match_type","sku"]):
        term=str(r.get("search_term","")).strip(); m=metrics(r); price=num(inv.get(r.get("sku"),{}).get("price")) or cfg["default_price"]
        target_cpc=cfg["target_acos"]*price*max(m["cvr"],cfg["target_cvr"])
        if re.fullmatch(r"B0[A-Z0-9]{8}",term.upper()): continue
        protected=any(x.lower() in term.lower() for x in cfg["brand_terms"]+cfg["protected_terms"])
        if r["click"] > cfg["click_neg_threshold"] and not r["order"] and r["spend"] >= 10*target_cpc:
            actions.append(action("R04","P1",{"level":"search_term","campaign":r.get("campaign"),"ad_group_id":r.get("ad_group_id"),"term":term,"sku":r.get("sku")},"NEGATIVE_PHRASE" if len(term.split())==1 or str(r.get("match_type","")).upper()=="PHRASE" else "NEGATIVE_EXACT",None,{"negative_keyword":term},{**r,"target_cpc":target_cpc},"点击超阈值且无归因订单",today,protected))
            if protected: actions[-1]["guardrails"]["GD-10"]="REJECT: protected brand/term"
    # R01/R02: weekly calibration and daily observation only. Neither changes a listing.
    total=aggregate(ap,[])[0] if ap else {"impression":0,"click":0,"order":0,"spend":0,"sales":0}
    total_m=metrics(total)
    if today.weekday()==0 and total["impression"]:
        for field, actual, target in (("CTR",total_m["ctr"],cfg["target_ctr"]),("CVR",total_m["cvr"],cfg["target_cvr"])):
            if target and abs(actual-target)/target>.20: alerts.append(f"R01 {field} target drift: actual={actual:.2%}, target={target:.2%}; approval required to recalibrate")
    target_impress=cfg["target_order"]/cfg["target_cvr"]/cfg["target_ctr"]
    if total["impression"] < target_impress*.80: alerts.append("R02 low impressions: inspect budget exhaustion, bid competitiveness, and match coverage")
    if total["impression"] and total_m["ctr"] < cfg["target_ctr"]*.70: alerts.append("R02 low CTR: listing / price review required; no automated listing change")
    # Campaign rules R03/R05 and targeting R11.
    for r in aggregate(ap,["campaign","sku"]):
        m=metrics(r); entity={"level":"campaign","campaign":r.get("campaign"),"sku":r.get("sku")}
        if r["click"]>=20 and m["cvr"]<cfg["cvr_floor"]:
            kind="PAUSE_TARGETING" if m["cvr"]<cfg["cvr_floor"]*.6 else "BID_ADJUST"; after={"paused":True} if kind.startswith("PAUSE") else {"delta":-.20}
            actions.append(action("R03","P1",entity,kind,None,after,{**r,**m},"CVR低于下限",today))
        if m["cvr"]>cfg["cvr_boost_threshold"] and r["order"]>cfg["order_boost_threshold"] and num(r.get("budget")):
            actions.append(action("R05","P2",entity,"BUDGET_SET",r.get("budget"),{"value":min(num(r["budget"])*1.1,cfg["budget_cap"])},{**r,**m},"高CVR且已消耗预算",today))
    for r in aggregate(st,["targeting","campaign","ad_group_id","sku"]):
        m=metrics(r); share=num(r.get("impression_share")); delta=None
        if r["click"]>=15:
            if m["acos"]>cfg["target_acos"]*1.3: delta=-.15 if m["cvr"]<cfg["target_cvr"] else -.05
            elif m["acos"]<cfg["target_acos"]*.8 and share < .5: delta=.10
        if delta is not None: actions.append(action("R11","P1" if delta<0 else "P2",{"level":"targeting","targeting":r.get("targeting"),"campaign":r.get("campaign"),"ad_group_id":r.get("ad_group_id"),"sku":r.get("sku")},"BID_ADJUST",r.get("bid"),{"delta":delta},{**r,**m,"impression_share":share},"14/30天效率矩阵",today))
    # R12 only with acceptable date coverage.
    pl_days={day(r["date"]) for r in pl if r.get("date")}; expected=max((cutoff-start).days+1,1)
    if len(pl_days)/expected < .9: alerts.append("Placement missing >10% dates; R12 skipped")
    else:
        for r in aggregate(pl,["campaign","placement"]):
            m=metrics(r); delta=-.20 if m["acos"]>cfg["target_acos"]*1.4 and r["click"]>30 else (.15 if m["acos"]<cfg["target_acos"]*.7 and r["click"]>30 else None)
            if delta is not None: actions.append(action("R12","P2",{"level":"placement","campaign":r.get("campaign"),"placement":r.get("placement")},"PLACEMENT_BID_ADJ",None,{"delta":delta},{**r,**m},"广告位效率调整",today))
    # R06-R08: Monday-only, AUTO winners are proposed as isolated structures and always require approval.
    if today.weekday()==0:
        exact={str(r.get("targeting","")).lower() for r in st if str(r.get("match_type","")).upper()=="EXACT"}
        candidates=[]
        for r in aggregate(st,["search_term","campaign","sku","match_type"]):
            term=str(r.get("search_term","")).strip(); m=metrics(r)
            if str(r.get("match_type","")).upper()=="AUTO" and term and r["order"]>=1 and m["cvr"]>=cfg["target_cvr"] and term.lower() not in exact and not re.fullmatch(r"B0[A-Z0-9]{8}",term.upper()): candidates.append((r,m))
        for r,m in candidates[:int(cfg["max_new_per_week"])]:
            entity={"level":"search_term","campaign":r.get("campaign"),"term":r["search_term"],"sku":r.get("sku")}; bid=min(m["cpc"]*1.15,cfg["gross_margin"]*cfg["default_price"]*max(m["cvr"],cfg["target_cvr"]))
            actions.append(action("R06","P3",entity,"CREATE_EXACT_ADGROUP",None,{"campaign":"[收割]"+str(r.get("campaign","")),"keyword":r["search_term"],"match":"EXACT","bid":bid},{**r,**m},"AUTO 出单词收割；需人工审批",today,True))
            actions.append(action("R07","P3",entity,"CREATE_PHRASE_ADGROUP",None,{"campaign":"[拓词]"+str(r.get("campaign","")),"keyword":r["search_term"],"match":"PHRASE","bid":bid*.85},{**r,**m},"收割词拓词；需人工审批",today,True))
            for mt in ("EXACT","PHRASE","BROAD"):
                actions.append(action("R08","P3",entity,"CREATE_LEAKAGE_ADGROUP",None,{"campaign":"[捡漏]"+str(r["search_term"]),"keyword":r["search_term"],"match":mt,"bid":max(.10,cfg["category_min_bid"]),"daily_budget":5},{**r,**m},"低预算捡漏；需人工审批",today,True))
    return actions, alerts, cutoff, start

def guard(cfg, actions):
    priority={"P0":0,"P1":1,"P2":2,"P3":3}; kept=[]; counts=defaultdict(int)
    for a in sorted(actions,key=lambda x:(priority[x["priority"]],x["entity"].get("campaign","") )):
        delta=num(a["after"].get("delta")) if isinstance(a.get("after"),dict) else 0
        if a["action"] in {"BID_ADJUST","PLACEMENT_BID_ADJ"} and abs(delta)>cfg["bid_step_max"]:
            a["after"]["delta"]=(1 if delta>0 else -1)*cfg["bid_step_max"]; a["guardrails"]["GD-1"]="TRUNCATE"
        campaign=a["entity"].get("campaign",a["entity"].get("sku","")); counts[campaign]+=1
        if counts[campaign]>2:
            a["status"]="REJECTED"; a["guardrails"]["GD-3"]="REJECT"
            kept.append(a)  # Retain blocked actions for audit / Operation Dashboard; they never enter execution stages.
            continue
        if len(kept)>=cfg["max_daily_actions"]: break
        kept.append(a)
    return kept

def run(args):
    cfg=DEFAULTS|json.loads(Path(args.config).read_text(encoding="utf-8")); cfg["mode"]=args.mode or cfg["mode"]
    if cfg["mode"]=="LIVE": raise SystemExit("LIVE is disabled until an audited Amazon Ads API executor is configured.")
    root=Path(args.input); reports={n:read_csv(root/f"{n}.csv") for n in ("advertised_product","search_term","placement","inventory") if (root/f"{n}.csv").exists()}
    missing={"advertised_product","search_term","inventory"}-reports.keys()
    if missing: raise SystemExit(f"Missing required CSV: {', '.join(sorted(missing))}")
    errors=validate(reports)
    if errors: raise SystemExit("Input validation failed:\n- "+"\n- ".join(errors))
    today=day(args.today); planned,alerts,cutoff,start=plan(cfg,reports,today); actions=guard(cfg,planned)
    out=Path(args.output)/today.isoformat(); out.mkdir(parents=True,exist_ok=True)
    for a in actions: a["mode"]=cfg["mode"]
    (out/"actions.json").write_text(json.dumps(actions,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    (out/"audit.jsonl").write_text("".join(json.dumps(a,ensure_ascii=False,default=str)+"\n" for a in actions),encoding="utf-8")
    validation={"today":str(today),"as_of_date":str(cutoff),"window":f"{start}..{cutoff}","report_rows":{k:len(v) for k,v in reports.items()},"alerts":alerts}
    (out/"validation.json").write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding="utf-8")
    by=defaultdict(int)
    for a in actions: by[a["rule_id"]]+=1
    report=["---","version: \"1.0.0\"",f"last_modified: \"{today}\"","cycle: \"per-run\"","owner: \"ads-automation\"","---","",f"# SP Ads daily plan - {today}","",f"- Data window: {start} to {cutoff} (T-7 attribution cutoff)",f"- Mode: {cfg['mode']}",f"- Actions after guardrails: {len(actions)}",f"- By rule: {dict(by)}","", "## Alerts", *(f"- {x}" for x in alerts or ["None"])]
    (out/"daily_report.md").write_text("\n".join(report)+"\n",encoding="utf-8")
    print(json.dumps({"output":str(out),"actions":len(actions),"alerts":alerts},ensure_ascii=False))

def schedule(args):
    cfg=DEFAULTS|json.loads(Path(args.config).read_text(encoding="utf-8"))
    if cfg["mode"]=="LIVE": raise SystemExit("LIVE is disabled until an audited Amazon Ads API executor is configured.")
    today=day(args.today); ratio=1.0 if args.event=="restore" else cfg["off_hour_bid_ratio"]
    kind="RESTORE_BIDS" if args.event=="restore" else "SCALE_BIDS"
    actions=[action("R09","P2",{"level":"campaign","campaign":campaign},kind,None,{"ratio":ratio,"timezone":cfg["ad_schedule_tz"]},{"scheduled_event":args.event},"分时投放出价切换（仅计划）",today) for campaign in args.campaign]
    out=Path(args.output)/today.isoformat(); out.mkdir(parents=True,exist_ok=True)
    target=out/f"schedule_{args.event}.json"; target.write_text(json.dumps(actions,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"output":str(target),"actions":len(actions),"mode":cfg["mode"]},ensure_ascii=False))

if __name__=="__main__":
    p=argparse.ArgumentParser(); sp=p.add_subparsers(dest="cmd",required=True)
    r=sp.add_parser("run"); r.add_argument("--input",required=True); r.add_argument("--output",required=True); r.add_argument("--config",required=True); r.add_argument("--today",required=True); r.add_argument("--mode",choices=["DRY_RUN","SHADOW","LIVE"]); r.set_defaults(func=run)
    s=sp.add_parser("schedule"); s.add_argument("--config",required=True); s.add_argument("--output",required=True); s.add_argument("--today",required=True); s.add_argument("--event",choices=["restore","scale"],required=True); s.add_argument("--campaign",action="append",required=True); s.set_defaults(func=schedule)
    ns=p.parse_args(); ns.func(ns)
