#!/usr/bin/env python3
"""Validate only candidate target conditions on an explicitly isolated MySQL DB.

The two applications run in one InnoDB transaction and are always rolled back
before any result is evaluated. The container must already exist and contain
an up-to-date pristine TrinityCore world database; this script never starts it.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--container", required=True)
    parser.add_argument("--database", default="world")
    parser.add_argument("--sql", type=Path, default=Path(__file__).with_name("candidate-targets.sql"))
    parser.add_argument("--result", type=Path, default=Path(__file__).with_name("sql-validation.json"))
    args = parser.parse_args()
    command = ["docker", "exec", "-i", args.container, "mysql", "-uroot", "--batch", "--raw",
               "--skip-column-names", "--default-character-set=utf8mb4", args.database]

    def query(sql):
        result = subprocess.run(command, input=sql, text=True, capture_output=True)
        if result.returncode:
            raise RuntimeError("Isolated MySQL validation failed: " + result.stderr.strip())
        return [line.split("\t") for line in result.stdout.splitlines()]

    scope = "`SourceTypeOrReferenceId`=17 AND `SourceGroup`=0 AND `SourceId`=0 AND `SourceEntry` IN (297415,305716,325346)"
    engine = query("SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='conditions';")
    if engine != [["InnoDB"]]:
        raise RuntimeError("Validation requires transactional InnoDB conditions table")
    if query(f"SELECT COUNT(*) FROM `conditions` WHERE {scope};") != [["0"]]:
        raise RuntimeError("Expected pristine Source17 baseline of zero rows for all three spells")

    sql = args.sql.read_text()
    fields = ["SourceTypeOrReferenceId", "SourceGroup", "SourceEntry", "SourceId", "ElseGroup",
              "ConditionTypeOrReference", "ConditionTarget", "ConditionValue1", "ConditionValue2",
              "ConditionValue3", "ConditionStringValue1", "NegativeCondition", "ErrorType", "ErrorTextId", "ScriptName"]
    field_sql = ",".join("`" + field + "`" for field in fields)

    def snapshot(label):
        return f"SELECT '{label}',{field_sql} FROM `conditions` WHERE {scope} ORDER BY `SourceEntry`,`ElseGroup`;"

    # No DDL or COMMIT appears in this candidate. On a SQL error, closing this
    # session also rolls back its transaction. Explicit ROLLBACK precedes checks.
    if any(token in sql.upper() for token in ("COMMIT", "ALTER ", "CREATE ", "TRUNCATE ", "DROP ")):
        raise RuntimeError("Candidate must contain only transactional target-condition DML")
    rows = query("START TRANSACTION;\n" + sql + "\n" + snapshot("FIRST") + "\n" + sql + "\n" +
                 snapshot("SECOND") + f"\nROLLBACK;\nSELECT 'AFTER',COUNT(*) FROM `conditions` WHERE {scope};")
    first = [row[1:] for row in rows if row[0] == "FIRST"]
    second = [row[1:] for row in rows if row[0] == "SECOND"]
    after = [row[1:] for row in rows if row[0] == "AFTER"]
    target_groups = [(297415, i, entry) for i, entry in enumerate((156609,156610,156612,166786,166791,166796))]
    target_groups += [(305716,0,156716), (325346,0,156716)]
    expected = [[str(x) for x in (17,0,spell,0,group,51,1,5,entry,0,"",0,0,0,"")]
                for spell, group, entry in target_groups]
    if first != expected or second != expected or after != [["0"]]:
        raise AssertionError("Exact eight target rows, repeat application or rollback assertion failed")
    report = {
        "passed": True,
        "databaseKind": "isolated pristine TDB + current master updates + locale candidate",
        "source17BaselineRows": 0,
        "firstApplicationExactRows": 8,
        "secondApplicationExactRows": 8,
        "idempotent": True,
        "conditionType": 51,
        "typeIdUnit": 5,
        "targetIndex": 1,
        "legacyType31Rows": 0,
        "rollbackBaselineRows": 0,
        "productionTouched": False,
        "candidateSha256": hashlib.sha256(args.sql.read_bytes()).hexdigest(),
    }
    args.result.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, separators=(",", ":")))


if __name__ == "__main__":
    main()
