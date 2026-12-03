import collections
import hashlib
import json
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SQL=(ROOT/'full-creature-fix.sql').read_text()
def query(sql):
    return subprocess.check_output(['docker','exec','-i','tc-loot-review-20261203','mysql','-uroot','--batch','--raw','--skip-column-names','world'],input=sql,text=True)
specs={'creature_template_difficulty':('`Entry` IN(150229,150237,150238,156716,164826,165727,165730)','`Entry`,`DifficultyID`'),'creature_loot_template':('`Entry` IN(156716,164826,165727,165730)','`Entry`,`ItemType`,`Item`')}
cols={table:[x.split('\t')[0] for x in query('SHOW COLUMNS FROM `'+table+'`;').splitlines()] for table in specs}
def snapshot(phase):
    text=''
    for table,(where,order) in specs.items():
        fields=','.join("'%s',`%s`"%(c,c) for c in cols[table])
        text+=f"SELECT JSON_OBJECT('phase','{phase}','table','{table}','row',JSON_OBJECT({fields})) FROM `{table}` WHERE {where} ORDER BY {order};\n"
    return text
rows=[json.loads(s) for s in query('START TRANSACTION;\n'+snapshot('before')+SQL+snapshot('after')+SQL+snapshot('repeat')+'ROLLBACK;\n'+snapshot('rollback')).splitlines()]
data=collections.defaultdict(lambda:collections.defaultdict(list))
for r in rows:data[r['phase']][r['table']].append(r['row'])
assert data['before']==data['rollback']
assert data['after']==data['repeat']
before={(r['Entry'],r['DifficultyID']):r for r in data['before']['creature_template_difficulty']}
after={(r['Entry'],r['DifficultyID']):r for r in data['after']['creature_template_difficulty']}
expected={156716:164826,165727:165727,165730:165730};changed=[]
for key,b in before.items():
    a=after[key];fields={c for c in b if b[c]!=a[c]}
    if key[0] in expected and key[1] in (0,1):
        assert fields=={'LootID'} and b['LootID']==0 and a['LootID']==expected[key[0]]
        changed.append({'entry':key[0],'difficulty':key[1],'before':b['LootID'],'after':a['LootID']})
    else:assert not fields,key
assert len(changed)==6
before_loot=data['before']['creature_loot_template'];after_loot=data['after']['creature_loot_template']
assert len(before_loot)==2 and {r['Entry'] for r in before_loot}=={164826}
assert [r for r in after_loot if r['Entry']==164826]==before_loot
new=[r for r in after_loot if r['Entry']!=164826]
assert len(new)==3
assert {(r['Entry'],r['ItemType'],r['Item'],float(r['Chance']),r['GroupId'],r['MinCount'],r['MaxCount']) for r in new}=={(165727,0,5118,100,0,1,1),(165730,0,5118,0,1,1,1),(165730,0,5566,0,1,1,1)}
assert all(r['QuestRequired']==0 and r['LootMode']==1 for r in new)
# Confirm the narrow delete retains an unrelated custom row in the same table.
control="INSERT INTO creature_loot_template (Entry,ItemType,Item,Chance,QuestRequired,LootMode,GroupId,MinCount,MaxCount,Comment) VALUES (165730,0,771,1,0,1,0,1,1,'scratch preservation control');\n"
preserve=query('START TRANSACTION;\n'+control+SQL+"SELECT COUNT(*) FROM creature_loot_template WHERE Entry=165730 AND ItemType=0 AND Item=771 AND Comment='scratch preservation control';\nROLLBACK;")
assert preserve.strip()=='1'
report={'passed':True,'baseRevision':'2ce3ec2216f642850f1aa6c9a7a93c99f07666e9','tdb':'1210.26091','masterUpdates':104,'sqlSha256':hashlib.sha256(SQL.encode()).hexdigest(),'changedDifficultyRows':changed,'newLootRows':new,'existingBoarTable164826Unchanged':True,'moneyAndOtherDifficultyFieldsUnchanged':True,'unrelatedLootRowPreserved':True,'repeatApplicationIdentical':True,'rollbackRestoresBaseline':True,'productionTouched':False,'probabilityScope':'Existing TDB 55/45 for boar; proposed provisional guaranteed doe tooth and equal-choice stag group, not measured Retail chances.','gameplayTestOfThisFullProposal':False}
(ROOT/'full-sql-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'difficultyAssignments':len(changed),'newLootRows':len(new),'idempotent':True,'rollback':True,'unrelatedRowPreserved':True,'productionTouched':False}))
