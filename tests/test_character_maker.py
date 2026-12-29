import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT/'skills'/'character-maker'
SCRIPT=SKILL/'scripts'/'character_maker.py'
spec=importlib.util.spec_from_file_location('maker',SCRIPT)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
EX=SKILL/'assets'/'floodgate-inspector.json'
BAD=SKILL/'assets'/'invalid-future-knowledge.json'
class TestMaker(unittest.TestCase):
    def setUp(self): self.d=json.loads(EX.read_text())
    def reject(self,reason):
        with self.assertRaisesRegex(m.ContractError,reason): m.validate(self.d)
    def test_validate(self): self.assertEqual(m.validate(self.d),self.d)
    def test_candidate(self):
        r=m.evaluate(self.d)
        self.assertEqual(r['leading_candidate_ids'],['hold'])
        self.assertEqual([x['state'] for x in r['options']],['eligible','blocked','conditional'])
    def test_missing_visuals(self):
        f=m.compile_card(self.d)['visual'][0]
        self.assertEqual(f['missing_declared_identity_board_roles'],['body','head'])
        self.assertEqual(f['image_status'],'metadata_only_not_verified')
    def test_future_knowledge(self):
        self.d['stages'][0]['known'].append('E3');self.reject('future')
    def test_future_option_evidence(self):
        self.d['scenario']['options'][0]['evidence']=['E3'];self.reject('future evidence')
    def test_untracked_premise(self):
        self.d['scenario']['unknowns']=[];self.reject('neither known nor explicit unknown')
    def test_cannot_know_interpretation(self):
        self.d['evidence'][0]['kind']='interpretation';self.reject('interpretive evidence')
    def test_bad_id(self):
        self.d['scenario']['options'][0]['id']='../bad';self.reject('invalid identifier')
    def test_duplicate_role(self):
        self.d['visual'][0]['boards'].append(copy.deepcopy(self.d['visual'][0]['boards'][0]));self.reject('duplicate board role')
    def test_board_version(self):
        self.d['visual'][0]['boards'][0]['character_version']='other';self.reject('version/form mismatch')
    def test_board_status_not_proof(self):
        for b in self.d['visual'][0]['boards']: b['status']='declared-confirmed'
        f=m.compile_card(self.d)['visual'][0]
        self.assertFalse(f['missing_declared_identity_board_roles'])
        self.assertEqual(f['image_status'],'metadata_only_not_verified')
    def test_value_conflict(self):
        self.d['scenario']['options'][0]['sacrifices'].append('safety');self.reject('same value')
    def test_tie_preserved(self):
        o=copy.deepcopy(self.d['scenario']['options'][0]);o['id']='other-hold';self.d['scenario']['options'].append(o)
        self.assertEqual(m.evaluate(self.d)['decision_status'],'tie_needs_review')
        self.assertEqual(m.evaluate(self.d)['leading_candidate_ids'],['hold','other-hold'])
    def test_no_candidate(self):
        self.d['scenario']['options'][0]['violates']=['no-unchecked-opening']
        self.assertEqual(m.evaluate(self.d)['decision_status'],'no_eligible_candidate')
    def test_personality_independent(self):
        before=m.evaluate(self.d)
        p=self.d['stages'][0]['personality'];p['status']='hypothesis';p['type']='ENTP'
        self.assertEqual(m.evaluate(self.d),before)
    def test_unknown_field(self):
        self.d['extra']='unexpected';self.reject('incorrect fields')
    def test_research_wrong_layer(self):
        self.d['research']['culture']['evidence']=['E1'];self.reject('layer mismatch')
    def test_duplicate_json(self):
        with self.assertRaisesRegex(m.ContractError,'duplicate JSON key'):
            json.loads('{"x":1,"x":2}',object_pairs_hook=m.unique_keys)
    def test_rear_view_policy(self):
        p=m.compile_card(self.d)["visual_reference_policy"]
        self.assertIn("completely unmasked",p["rear_view"])
        self.assertIn("hair-bundle endpoints",p["rear_view"])
    def test_mask_scope_in_card_and_markdown_cli(self):
        for mode in ("card", "markdown"):
            proc=subprocess.run([sys.executable,str(SCRIPT),mode,str(EX)],capture_output=True,text=True)
            self.assertEqual(proc.returncode,0)
            self.assertEqual(proc.stderr,"")
            if mode=="card":
                card=json.loads(proc.stdout)
                policy=card["visual_reference_policy"]
                self.assertEqual(card["visual"][0]["image_status"],"metadata_only_not_verified")
                self.assertEqual(set(policy),{"head","body","rear_view","boundary"})
                body=policy["body"]
                rear=policy["rear_view"]
            else:
                body=proc.stdout
                rear=proc.stdout
            self.assertIn("Only the combined board's lower full-body row front and both true side views mask the head interior",body)
            self.assertIn("Independent head-only and body-only reference boards and the combined upper head row are never masked",body)
            self.assertIn("completely unmasked",rear)
            self.assertIn("hair-bundle endpoints",rear)
    def test_mask_scope_in_public_docs(self):
        for path in (ROOT/"README.md",SKILL/"SKILL.md",SKILL/"references"/"contract.md"):
            text=path.read_text()
            self.assertIn("combined board's lower full-body",text)
            self.assertIn("Independent head-only and body-only reference boards and the combined upper head row are never masked",text)
    def test_markdown_card(self):
        out=m.markdown_card(self.d)
        self.assertIn("## Visual forms and reference board metadata",out)
        self.assertIn("**Leading candidate(s):** hold",out)
        self.assertIn("missing; metadata only",out)
        self.assertNotIn("![",out)
        self.assertIn("completely unmasked",out)
    def test_markdown_chronology_visible(self):
        before=m.markdown_card(self.d)
        self.assertIn("## Stage: inspection\n",before)
        self.assertIn("- **Story order:** 2\n",before)
        self.assertIn("Layer: work / Available at story order: 1 /",before)
        changed=copy.deepcopy(self.d)
        changed["evidence"][0]["available_at"]=2
        after=m.markdown_card(changed)
        self.assertIn("Layer: work / Available at story order: 2 /",after)
        self.assertNotEqual(before,after)
        changed=copy.deepcopy(self.d)
        changed["evidence"][2]["available_at"]=100
        self.assertIn("Layer: work / Available at story order: 100 /",m.markdown_card(changed))
        changed=copy.deepcopy(self.d)
        changed["stages"][0]["order"]=4
        self.assertIn("- **Story order:** 4\n",m.markdown_card(changed))
        changed=copy.deepcopy(self.d)
        changed["evidence"][0]["available_at"]=0
        self.assertIn("Layer: work / Available at story order: 0 /",m.markdown_card(changed))

    def test_markdown_evidence_layer_unlinked(self):
        # A declared evidence record need not appear in a research coverage list.
        # Keep both source layers limited and unlinked so the row itself carries provenance.
        evidence=copy.deepcopy(self.d["evidence"][2])
        evidence.update(id="E4",layer="script")
        self.d["evidence"].append(evidence)
        for layer in ("script","creator"):
            self.d["research"][layer].update(status="limited",gap="Coverage pending.")
        before=m.markdown_card(self.d)
        row=next(line for line in before.splitlines() if line.startswith("- **E4:**"))
        self.assertIn("Layer: script / Available at story order: 3 /",row)
        changed=copy.deepcopy(self.d)
        changed["evidence"][-1]["layer"]="creator"
        after=m.markdown_card(changed)
        row=next(line for line in after.splitlines() if line.startswith("- **E4:**"))
        self.assertIn("Layer: creator / Available at story order: 3 /",row)
        self.assertNotEqual(before,after)

    def test_cli(self):
        run=lambda mode,f: subprocess.run([sys.executable,str(SCRIPT),mode,str(f)],capture_output=True,text=True)
        ok=run('card',EX);self.assertEqual(ok.returncode,0)
        self.assertEqual(json.loads(ok.stdout)['status'],'structured_draft_requires_human_review')
        no=run('card',BAD);self.assertEqual(no.returncode,2);self.assertEqual(no.stdout,'')
        self.assertIn('future',no.stderr)
    def test_cli_excessive_json_nesting_returns_contract_error(self):
        with tempfile.TemporaryDirectory() as td:
            brief = Path(td) / 'too-deep.json'
            brief.write_text('[' * 200000 + ']' * 200000)
            for mode in ('validate', 'card', 'evaluate', 'markdown'):
                with self.subTest(mode=mode):
                    run=subprocess.run([sys.executable,str(SCRIPT),mode,str(brief)],capture_output=True,text=True)
                    self.assertEqual(run.returncode,2)
                    self.assertEqual(run.stdout,'')
                    self.assertIn('Invalid contract:',run.stderr)
                    self.assertNotIn('Traceback',run.stderr)
if __name__=='__main__': unittest.main()
