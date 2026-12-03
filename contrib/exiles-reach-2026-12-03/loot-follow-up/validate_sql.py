import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CONTAINER='tc-loot-review-20261203'
def query(sql):
    return subprocess.check_output(['docker','exec','-i',CONTAINER,'mysql','-uroot','--batch','--raw','--skip-column-names','--default-character-set=utf8mb4','world'],input=sql,text=True)

coins=(ROOT/'coins/fix.sql').read_text()
creatures=re.findall(r'```sql\n(.*?)\n```',(ROOT/'creature-issue.md').read_text(),re.S)[-1]+'\n'
(ROOT/'creature-fix.sql').write_text(creatures)
ids='150228,150229,150237,150238,156716,164826,165727,165730'
specs={'creature_template_difficulty':(f'`Entry` IN({ids})','`Entry`,`DifficultyID`'), 'creature_loot_template':('`Entry` IN(156716,164826,165727,165730)','`Entry`,`ItemType`,`Item`')}
cols={t:[line.split('\t')[0] for line in query('SHOW COLUMNS FROM `'+t+'`;').splitlines()] for t in specs}
def snapshot(phase):
    out=''
    for table,(where,order) in specs.items():
        fields=','.join("'%s',`%s`"%(c,c) for c in cols[table])
        out+=f"SELECT JSON_OBJECT('phase','{phase}','table','{table}','row',JSON_OBJECT({fields})) FROM `{table}` WHERE {where} ORDER BY {order};\n"
    return out
sql='START TRANSACTION;\n'+snapshot('before')+coins+creatures+snapshot('after')+coins+creatures+snapshot('repeat')+'ROLLBACK;\n'+snapshot('rollback')
rows=[json.loads(x) for x in query(sql).splitlines()]
data=collections.defaultdict(lambda:collections.defaultdict(list))
for r in rows:data[r['phase']][r['table']].append(r['row'])
assert data['after']==data['repeat']
assert data['before']==data['rollback']
assert data['before']['creature_loot_template']==data['after']['creature_loot_template']
loot=data['before']['creature_loot_template']
assert len(loot)==2 and {r['Entry'] for r in loot}=={164826}
assert {r['Item']:float(r['Chance']) for r in loot}=={771:55,2295:45}
assert all(r['MinCount']==r['MaxCount']==1 and r['GroupId']==1 for r in loot)
gold_before={150229:(2,13),150237:(4,20),150238:(4,20)}
gold_after={150229:1,150237:3,150238:2}
gold_changes=[];boar_changes=[]
before={(r['Entry'],r['DifficultyID']):r for r in data['before']['creature_template_difficulty']}
after={(r['Entry'],r['DifficultyID']):r for r in data['after']['creature_template_difficulty']}
assert before.keys()==after.keys()
for key,b in before.items():
    a=after[key];entry,diff=key
    fields={c for c in b if b[c]!=a[c]}
    if entry in gold_before and diff in (0,1):
        assert (b['GoldMin'],b['GoldMax'])==gold_before[entry]
        assert fields=={'GoldMin'} and a['GoldMin']==gold_after[entry]
        gold_changes.append({'entry':entry,'difficulty':diff,'before':b['GoldMin'],'after':a['GoldMin'],'GoldMax':a['GoldMax']})
    elif entry==156716 and diff in (0,1):
        assert fields=={'LootID'} and b['LootID']==0 and a['LootID']==164826
        boar_changes.append({'entry':entry,'difficulty':diff,'before':b['LootID'],'after':a['LootID']})
    else:assert not fields,key
assert len(gold_changes)==6 and len(boar_changes)==2
report={'passed':True,'upstream':'2ce3ec2216f642850f1aa6c9a7a93c99f07666e9','pristineTdb':'1210.26091','currentMasterUpdates':104,'productionTouched':False,'sqlSha256':{'coins':hashlib.sha256(coins.encode()).hexdigest(),'boar':hashlib.sha256(creatures.encode()).hexdigest()},'coinRows':gold_changes,'boarRows':boar_changes,'existingLootTableRows':loot,'onlyIntendedColumnsChanged':True,'GoldMaxUnchanged':True,'existingLootItemsAndChancesUnchanged':True,'doeAndStagUnchanged':True,'repeatApplicationIdentical':True,'rollbackRestoresBaseline':True,'newGameplayTest':False}
(ROOT/'sql-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':True,'coinRows':len(gold_changes),'boarRows':len(boar_changes),'idempotent':True,'rollbackVerified':True,'productionTouched':False}))
