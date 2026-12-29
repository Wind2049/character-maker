"""Offline character dossier compiler and explicitly conditional choice evaluator."""
import argparse
import json
import re
import sys
from pathlib import Path

class ContractError(ValueError):
    pass

def need(ok, msg):
    if not ok:
        raise ContractError(msg)

def fields(obj, names, ctx):
    need(isinstance(obj, dict) and set(obj) == set(names.split()), ctx + ": incorrect fields")

def string(x, ctx):
    need(isinstance(x, str) and bool(x.strip()), ctx + ": expected nonempty text")
    return x

def enum(x, allowed, ctx):
    need(isinstance(x, str) and x in allowed, ctx + ": unsupported value")
    return x

def array(x, ctx):
    need(isinstance(x, list), ctx + ": expected list")
    return x

def strings(x, ctx, required=False):
    array(x, ctx)
    need(not required or bool(x), ctx + ": must not be empty")
    for v in x:
        string(v, ctx)
    need(len(set(x)) == len(x), ctx + ": duplicate entries")
    return x

def ident(x, ctx):
    need(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", x), ctx + ": invalid identifier")
    return x

def indexed(items, ctx):
    result = {}
    for o in array(items, ctx):
        need(isinstance(o, dict), ctx + ": expected objects")
        key = ident(o.get("id"), ctx + ".id")
        need(key not in result, ctx + ": duplicate ID")
        result[key] = o
    return result

def refs(x, index, ctx, required=False):
    strings(x, ctx, required)
    need(set(x) <= set(index), ctx + ": unknown reference")
    return x

def unique_keys(pairs):
    d = {}
    for k, v in pairs:
        need(k not in d, "duplicate JSON key: " + k)
        d[k] = v
    return d

LAYERS = ("work", "script", "creator", "inspiration", "culture", "human-context")
TYPES = {a+b+c+d for a in "IE" for b in "NS" for c in "TF" for d in "JP"}
KINDS = {"declared-fiction-fact", "observed-action", "character-claim", "interpretation", "hypothesis"}
BOARD_ROLES = {"head", "body", "main-art"}
VISUAL_REFERENCE_POLICY = {
    "head": "High-information head references establish facial identity.",
    "body": "Only the combined board's lower full-body row front and both true side views mask the head interior, preserving head silhouette, proportions, body and costume. Independent head-only and body-only reference boards and the combined upper head row are never masked.",
    "rear_view": "Full-body rear view remains completely unmasked: preserve head and hair silhouette, full hair length, hair-bundle endpoints on the body, and back contour.",
    "boundary": "Optional companion-board design guidance; assets and model compliance are not verified by this tool."
}

def validate(data):
    fields(data, "version identity world evidence research stages visual scenario", "brief")
    need(type(data["version"]) is int and data["version"] == 1, "version must be 1")
    identity, world = data["identity"], data["world"]
    fields(identity, "id name version role", "identity")
    ident(identity["id"], "identity.id")
    for k in ("name", "version", "role"): string(identity[k], "identity."+k)
    fields(world, "setting rules limitations", "world")
    string(world["setting"], "world.setting")
    strings(world["rules"], "world.rules", True)
    strings(world["limitations"], "world.limitations", True)
    evidence = indexed(data["evidence"], "evidence")
    need(evidence, "evidence must not be empty")
    for e in evidence.values():
        fields(e, "id layer kind source observation available_at limits", "evidence")
        enum(e["layer"], LAYERS, "evidence.layer")
        enum(e["kind"], KINDS, "evidence.kind")
        for k in ("source","observation","limits"): string(e[k],"evidence."+k)
        need(type(e["available_at"]) is int and e["available_at"] >= 0, "evidence.available_at: expected nonnegative story index")
    research = data["research"]
    need(isinstance(research, dict) and set(research) == set(LAYERS), "research: all six source layers required")
    for layer,row in research.items():
        fields(row, "status evidence gap", "research."+layer)
        enum(row["status"], {"reviewed","limited","not-applicable","unresearched"}, "research.status")
        refs(row["evidence"], evidence,"research.evidence",row["status"]=="reviewed")
        need(all(evidence[x]["layer"]==layer for x in row["evidence"]), "research: evidence layer mismatch")
        string(row["gap"], "research.gap")
    stages = indexed(data["stages"], "stages")
    need(stages, "stages must not be empty")
    last=-1
    for s in stages.values():
        fields(s,"id order summary known values relationships experience personality performance","stage")
        order=s["order"]
        need(type(order) is int and order > last,"stage order must be strictly increasing")
        last=order
        string(s["summary"],"stage.summary")
        known=refs(s["known"],evidence,"stage.known",True)
        need(all(evidence[x]["available_at"]<=order and evidence[x]["kind"] in {"declared-fiction-fact","observed-action","character-claim"} for x in known),
             "stage knowledge: future or interpretive evidence")
        def now(x,ctx,required=True):
            refs(x,evidence,ctx,required)
            need(all(evidence[v]["available_at"]<=order for v in x),ctx+": future evidence")
        vals=indexed(s["values"],"stage.values")
        need(vals,"stage.values required in priority order")
        for v in vals.values():
            fields(v,"id principle formation cost_limit evidence counterexample","value")
            for k in ("principle","formation","cost_limit","counterexample"): string(v[k],"value."+k)
            now(v["evidence"],"value.evidence")
        for x in array(s["relationships"],"relationships"):
            fields(x,"target perspective relation obligation change evidence","relationship")
            for k in ("target","perspective","relation","obligation","change"): string(x[k],"relationship."+k)
            now(x["evidence"],"relationship.evidence")
        for x in array(s["experience"],"experience"):
            fields(x,"event choice cost consequence evidence","experience")
            for k in ("event","choice","cost","consequence"): string(x[k],"experience."+k)
            now(x["evidence"],"experience.evidence")
        p=s["personality"]
        fields(p,"type status driver attention decision evidence limitations","personality")
        enum(p["status"],{"hypothesis","not-assigned"},"personality.status")
        if p["status"]=="hypothesis": enum(p["type"],TYPES,"personality.type")
        else: need(p["type"] is None,"unassigned type must be null")
        for k in ("driver","attention","decision","limitations"): string(p[k],"personality."+k)
        now(p["evidence"],"personality.evidence",p["status"]=="hypothesis")
        perf=s["performance"]
        fields(perf,"ordinary pressure intimacy conflict counterexample","performance")
        for k in perf: string(perf[k],"performance."+k)
    visual=data["visual"]
    forms=indexed(visual,"visual")
    for f in forms.values():
        fields(f,"id stage silhouette face body clothing materials functional_action limitations dimensions boards","form")
        need(f["stage"] in stages,"form.stage: unknown")
        for k in ("silhouette","face","body","clothing","materials","functional_action","limitations"): string(f[k],"form."+k)
        for d in array(f["dimensions"],"form.dimensions"):
            fields(d,"name value unit basis","dimension")
            string(d["name"],"dimension.name"); string(d["unit"],"dimension.unit")
            need(type(d["value"]) in (int,float) and 0 < d["value"] < 1e9,"dimension: invalid positive value")
            enum(d["basis"],{"declared","design-estimate","world-setting"},"dimension.basis")
        seen=set()
        for b in array(f["boards"],"form.boards"):
            fields(b,"role asset status character_version form responsibilities","board")
            role=enum(b["role"],BOARD_ROLES,"board.role")
            need(role not in seen,"duplicate board role")
            seen.add(role)
            ident(b["asset"],"board.asset")
            enum(b["status"],{"declared-confirmed","candidate","missing"},"board.status")
            need(b["character_version"]==identity["version"] and b["form"]==f["id"],"board: version/form mismatch")
            strings(b["responsibilities"],"board.responsibilities",True)
    scen=data["scenario"]
    fields(scen,"id stage situation constraints unknowns options","scenario")
    ident(scen["id"],"scenario.id")
    need(scen["stage"] in stages,"scenario.stage: unknown")
    string(scen["situation"],"scenario.situation")
    constraints=strings(scen["constraints"],"scenario.constraints")
    unknowns=refs(scen["unknowns"],evidence,"scenario.unknowns")
    st=stages[scen["stage"]]
    need(not set(unknowns)&set(st["known"]),"scenario knowledge cannot also be unknown")
    vals={x["id"]:x for x in st["values"]}
    options=indexed(scen["options"],"scenario.options")
    need(len(options)>=2,"scenario: at least two alternatives required")
    for o in options.values():
        fields(o,"id action required_known violates supports sacrifices evidence cost visible_response uncertainty","option")
        for k in ("action","cost","visible_response","uncertainty"): string(o[k],"option."+k)
        refs(o["required_known"],evidence,"option.required_known")
        need(set(o["required_known"]) <= set(st["known"])|set(unknowns),"option premise neither known nor explicit unknown")
        refs(o["violates"],constraints,"option.violates")
        refs(o["supports"],vals,"option.supports")
        refs(o["sacrifices"],vals,"option.sacrifices")
        need(not set(o["supports"]) & set(o["sacrifices"]),"option supports and sacrifices same value")
        refs(o["evidence"],evidence,"option.evidence",True)
        need(all(evidence[e]["available_at"]<=st["order"] for e in o["evidence"]),"option.evidence: future evidence")
    return data

def evaluate(data):
    validate(data)
    sc=data["scenario"]
    stage=next(s for s in data["stages"] if s["id"]==sc["stage"])
    value_order=[v["id"] for v in stage["values"]]
    result=[]
    for o in sc["options"]:
        missing=[x for x in o["required_known"] if x not in stage["known"]]
        state="blocked" if o["violates"] else "conditional" if missing else "eligible"
        vector=[1 if x in o["supports"] else -1 if x in o["sacrifices"] else 0 for x in value_order]
        result.append({**o,"state":state,"unresolved_premises":missing,"declared_value_alignment":vector})
    eligible=[o for o in result if o["state"]=="eligible"]
    best=max((o["declared_value_alignment"] for o in eligible),default=None)
    return {"character_id":data["identity"]["id"],"scenario_id":sc["id"],"stage":sc["stage"],
            "value_priority":value_order,"options":result,
            "leading_candidate_ids":[o["id"] for o in eligible if o["declared_value_alignment"]==best],
            "decision_status":"no_eligible_candidate" if best is None else "tie_needs_review" if sum(o["declared_value_alignment"]==best for o in eligible)>1 else "candidate_needs_review",
            "limitations":"Declared scenario and priorities only; no probability, diagnosis, verified prediction or automatic decision. Unknown premises require review."}

def compile_card(data):
    validate(data)
    visual=[]
    for f in data["visual"]:
        declared={b["role"] for b in f["boards"] if b["status"]=="declared-confirmed"}
        visual.append({**f,"missing_declared_identity_board_roles":sorted({"head","body"}-declared),
                       "image_status":"metadata_only_not_verified"})
    return {"version":1,"character":data["identity"],"world":data["world"],"evidence":data["evidence"],
            "research":data["research"],"stages":data["stages"],"visual_reference_policy":VISUAL_REFERENCE_POLICY.copy(),"visual":visual,"scenario":data["scenario"],
            "behavior_candidates":evaluate(data),"status":"structured_draft_requires_human_review"}

def markdown_card(data):
    """Human-readable companion dossier. Asset IDs remain metadata, never links."""
    card=compile_card(data)
    def clean(x):
        return re.sub(r"([\\`*_[\]{}()#+.!|<>])", r"\\\1", str(x)).replace("\n", " ")
    def item(label,text):
        return f"- **{label}:** {clean(text)}"
    def ids(xs):
        return ", ".join(xs) or "None"
    out=["# "+clean(card["character"]["name"]), "", 
         item("Version",card["character"]["version"]),item("Role",card["character"]["role"]),
         item("Dossier status","Structured draft; images and source claims not independently verified."), "",
         "## World",clean(card["world"]["setting"]),item("Rules",ids(card["world"]["rules"])),
         item("Limits",ids(card["world"]["limitations"]))]
    for st in card["stages"]:
        out += ["","## Stage: "+clean(st["id"]),clean(st["summary"]),item("Story order",st["order"]),item("Known evidence",ids(st["known"])),
                "### Values in declared priority order"]
        for v in st["values"]:
            out += [item(v["id"],v["principle"]),item("Formation",v["formation"]),item("Cost limit",v["cost_limit"]),
                    item("Counterexample",v["counterexample"]),item("Evidence",ids(v["evidence"]))]
        out += ["### Relationships"]
        for r in st["relationships"]:
            out += [item("Direction",r["perspective"]+" → "+r["target"]),item("Relation",r["relation"]),
                    item("Obligation and change",r["obligation"]+" / "+r["change"]),item("Evidence",ids(r["evidence"]))]
        out += ["### Experiences"]
        for e in st["experience"]:
            out += [item("Event",e["event"]),item("Choice / cost / consequence",e["choice"]+" / "+e["cost"]+" / "+e["consequence"]),item("Evidence",ids(e["evidence"]))]
        p=st["personality"]
        out += ["### Personality and performance",item("Type (hypothesis only)",p["type"] or "Unassigned"),
                item("Driver",p["driver"]),item("Attention",p["attention"]),item("Decision",p["decision"]),
                item("Evidence",ids(p["evidence"])),item("Limits",p["limitations"])]
        out += [item(k.title(),v) for k,v in st["performance"].items()]
    out += ["","## Visual forms and reference board metadata"]
    out += [item(k.replace("_"," ").title(),v) for k,v in card["visual_reference_policy"].items()]
    for f in card["visual"]:
        out += ["### "+clean(f["id"]),item("Stage",f["stage"])]
        out += [item(k.replace("_"," ").title(),f[k]) for k in ("silhouette","face","body","clothing","materials","functional_action","limitations")]
        for d in f["dimensions"]:
            out += [item("Dimension",f'{d["name"]}: {d["value"]} {d["unit"]} ({d["basis"]})')]
        for b in f["boards"]:
            out += [item("Board",f'{b["role"]}: {b["asset"]} ({b["status"]}; metadata only) — {ids(b["responsibilities"])}')]
        out += [item("Missing declared identity board roles",ids(f["missing_declared_identity_board_roles"]))]
    sc=card["scenario"]; ev=card["behavior_candidates"]
    out += ["","## Situation and choices",clean(sc["situation"]),item("Constraints",ids(sc["constraints"])),
            item("Unknown premises",ids(sc["unknowns"])),item("Leading candidate(s)",ids(ev["leading_candidate_ids"])),
            item("Status",ev["decision_status"]),item("Review limits",ev["limitations"])]
    for o in ev["options"]:
        out += ["### "+clean(o["id"]),item("State",o["state"]),item("Action",o["action"]),item("Cost",o["cost"]),
                item("Supports",ids(o["supports"])),item("Sacrifices",ids(o["sacrifices"])),
                item("Violates",ids(o["violates"])),item("Unresolved premises",ids(o["unresolved_premises"])),
                item("Visible response",o["visible_response"]),item("Uncertainty",o["uncertainty"]),item("Evidence",ids(o["evidence"]))]
    out += ["","## Evidence and research coverage"]
    for e in card["evidence"]:
        out += [item(e["id"],e["source"]+" / "+e["kind"]+" / Layer: "+e["layer"]+
                     " / Available at story order: "+str(e["available_at"])+" / "+e["observation"]+" / "+e["limits"])]
    for layer,r in card["research"].items():
        out += [item(layer,r["status"]+" / "+ids(r["evidence"])+" / "+r["gap"])]
    return "\n".join(out)+"\n"

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("validate","card","evaluate","markdown"))
    p.add_argument("brief",type=Path)
    args=p.parse_args(argv)
    try:
        need(args.brief.stat().st_size <= 1_000_000,"brief exceeds 1 MB")
        data=json.loads(args.brief.read_text(encoding="utf-8"),object_pairs_hook=unique_keys)
        if args.command=="validate":
            validate(data); print("Valid structural contract.")
        elif args.command=="markdown":
            sys.stdout.write(markdown_card(data))
        else:
            print(json.dumps(compile_card(data) if args.command=="card" else evaluate(data),
                             ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        print("Invalid contract:",e,file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
