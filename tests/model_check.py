"""Cross-check every held-out probability against the offline JS predictor."""
from pathlib import Path
import argparse
import json
import subprocess
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def run_test(data, predictions, file, quick):
    table=pd.read_csv(data)
    pred=pd.read_csv(predictions).set_index("id")
    test=table.set_index("id").loc[pred.index]
    if len(test)!=3669 or not test.index.is_unique:
        raise ValueError("test count or IDs mismatch")
    name="CHECK_MODEL" if quick else "DETAIL_MODEL"
    source=(ROOT/'web'/file).read_text(encoding="utf-8")
    model=json.loads(source.split("=",1)[1].strip().rstrip(";"))
    script=(ROOT/'web/portrait.js').read_text(encoding='utf-8')
    query="const window={};\n"+source+script+"""
const values=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const predictions=values.map(x=>Portrait.score(x,window."""+name+"""));
process.stdout.write(JSON.stringify(predictions))
"""
    result=subprocess.run(['node','-e',query],input=test[model['features']].to_json(orient='records',double_precision=14),text=True,capture_output=True,check=True)
    js=np.array(json.loads(result.stdout))
    err=np.max(abs(js-pred.risk.to_numpy()))
    flags=(js>=model['threshold']) | (test.coverage<=.008) | (test.coverage>=.985)
    differences=(flags!=pred.review).sum()
    print(name, "test",len(js),"max numeric error",err,"decision mismatches",int(differences))
    assert err<1e-6 and differences==0


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('--data',type=Path,required=True)
    args=parser.parse_args()
    run_test(args.data/'scores.csv',args.data/'results/predictions.csv','quality.js',True)
    run_test(args.data/'detail-table.csv',args.data/'detail-results/predictions.csv','detail-quality.js',False)
