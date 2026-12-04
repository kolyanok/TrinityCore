"""Check the exported metadata, observed arithmetic, and privacy allowlist."""
from pathlib import Path
import hashlib,json,re

ROOT=Path(__file__).resolve().parent
raw=(ROOT/'evidence.json').read_text()
d=json.loads(raw)
assert d['build']==71263 and d['spell']['id']==292656
effects=d['spell']['effects']
assert len(effects)==7
assert {e['slot']:e['percentOfMaxDurability']for e in effects}=={4:100,3:90,7:90,6:90,9:90,5:90,8:90}
assert d['spell']['effect']==115 and d['spell']['implicitTarget']==1
assert all(e['triggerSpell']==0 for e in effects)

cases=d['observedCases']
assert [c['label']for c in cases]==['alliance-first','alliance-repeated','horde-first']
assert [c['quest']for c in cases]==[55639,55639,59949]
expected={187690:(40,4),187691:(25,3),187692:(55,0),187693:(18,2),187694:(18,2),187695:(18,2)}
percent_by_item={}
for case in cases:
 go=case['damageSpellGo']
 assert go['spell']==292656 and go['completePayload'] and go['caster']=='player'and go['hitTarget']=='same player'
 assert case['castToItemUpdateMs']==case['itemUpdate']['elapsedMs']-go['elapsedMs']
 assert case['questAccept']['elapsedMs']<go['elapsedMs']
 if case['label']!='alliance-repeated':
  assert {r['item']:(r['maximum'],r['new'])for r in case['itemDeltas']}==expected
 for item in case['itemDeltas']:
  if case['label']=='alliance-first':
   matches=[p for p in {e['percentOfMaxDurability']for e in effects}
    if max(0,item['old']-max(1,int(item['maximum']*(p/100))))==item['new']]
   assert len(matches)==1
   percent_by_item[item['item']]=matches[0]
  percent=percent_by_item[item['item']]
  loss=max(1,int(item['maximum']*(percent/100)))
  assert max(0,min(item['maximum'],item['old']-loss))==item['new']
 assert all(0<=r['new']<=r['maximum']for r in case['itemDeltas'])
assert cases[1]['unchangedAlreadyZeroItem']==187692
assert all(r['new']==0 for r in cases[1]['itemDeltas'])
assert [c['castToItemUpdateMs']for c in cases]==[463,0,328]
for repair in d['repairQuestBoundary']:
 assert repair['initialLogin']['elapsedMs']<repair['questAccept']['elapsedMs']
 assert repair['verificationSpell']==470045 and repair['durabilityLossUpdates']==0
 assert len(repair['initialEquipment'])==6
assert d['dispatcher']['status']=='unknown'
assert d['coverage']['itemDecodeErrors']==d['coverage']['updateFramingErrors']==0

# Known identity-bearing keys are excluded recursively; only hashes remain.
forbidden_keys={'guid','guidKey','itemKey','itemIdentity','ownerRaw','playerName','characterName','account','rawHex','rawPayload','audio','path'}
def privacy(value):
 if isinstance(value,dict):
  assert not(forbidden_keys&set(value))
  for child in value.values():privacy(child)
 elif isinstance(value,list):
  for child in value:privacy(child)
 elif isinstance(value,str):
  assert not re.search(r'/Users/|/home/|[A-Z]:\\|Player-[0-9A-Fa-f-]+|0x[0-9A-Fa-f]{16,}',value)
privacy(d)
report=dict(status='passed',observedCases=3,changedItems=17,db2Effects=7,
 arithmetic='All observed changes match one percentage-of-maximum interpretation, including repeated loss.',
 dispatcher='explicitly unknown',privacy='No identity-bearing keys, full GUIDs, absolute paths or raw assets.',
 evidenceSha256=hashlib.sha256(raw.encode()).hexdigest(),scope='Evidence consistency and privacy checks; not a PR gameplay or compile test.')
(ROOT/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
