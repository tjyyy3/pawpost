"""Assemble the two aligned benchmark tables and a separate paired edge audit."""
import argparse
from pathlib import Path
import gzip

import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


def build(data):
    quick=pd.read_csv(data/"scores.csv")
    fine=pd.read_csv(data/"detail-full.csv")
    audit=pd.read_csv(data/"edge-test-final.csv")
    assert quick.id.is_unique and fine.id.is_unique and audit.id.is_unique
    assert len(quick)==len(fine)==7349 and len(audit)==370
    assert set(quick.id)==set(fine.id)
    assert set(audit.id)<=set(quick.loc[quick.split=="test","id"])
    assert audit.groupby("breed").size().eq(10).all()
    identity=["id","split","breed","species","fingerprint"]
    full=fine.drop(columns=[c for c in fine if c.startswith("detail_")])
    detail=quick[identity].merge(full,on="id",validate="one_to_one")[quick.columns]
    assert ((quick.true_area-detail.true_area).abs() < 1e-6).all()
    detail.to_csv(data/"detail-table.csv",index=False,lineterminator="\n")
    edges=audit.merge(fine[["id","detail_iou","detail_spill","detail_loss","detail_balanced"]],on="id",validate="one_to_one")
    print(edges.filter(regex="(iou|spill|loss|balanced)$").mean().round(5).to_string())
    table=ROOT/"research"/"data"
    table.mkdir(exist_ok=True)
    for name,dataset in [("quick",quick),("detail",detail),("edges",edges)]:
        payload=dataset.to_csv(index=False,lineterminator="\n").encode()
        path=table/(name+".csv.gz")
        path.write_bytes(gzip.compress(payload,mtime=0))
        print(name,len(dataset),path.stat().st_size,"bytes")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,required=True)
    build(p.parse_args().data)
