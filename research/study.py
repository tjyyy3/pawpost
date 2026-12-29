"""Training and evaluation shared by the browser export and the Kaggle notebook."""
# %% Setup
from pathlib import Path
import json

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 271
FLOOR = .80
REVIEW_SHARE = .15
FEATURES = [
    "coverage", "prob_mass", "peak", "ambiguity", "soft_band", "faint_band",
    "interior_error", "exterior_error", "edge_share", "center_mass", "offset",
    "vertical", "box_w", "box_h", "box_fill", "contour", "complexity", "aspect",
]


# %% Audit
def audit(frame):
    assert frame.id.is_unique and len(frame) == 7349
    assert frame["split"].value_counts().to_dict() == {"trainval":3680,"test":3669}
    assert frame.breed.nunique() == 37
    assert np.isfinite(frame[FEATURES+["mask_iou","strict_iou","ellipse_iou"]]).all().all()
    print("Official counts")
    print(pd.crosstab(frame["split"], frame["species"], margins=True))
    held = frame.loc[frame.split == "test"].copy().reset_index(drop=True)
    fit = frame.loc[frame.split == "trainval"].copy()
    overlap = fit.fingerprint.isin(held.fingerprint)
    print("Exact input overlaps removed from development:", int(overlap.sum()))
    fit = fit.loc[~overlap].reset_index(drop=True)
    assert set(fit.fingerprint).isdisjoint(held.fingerprint)
    for part in (fit, held):
        part["bad"] = (part.mask_iou < FLOOR).astype(int)
    return fit, held


# %% Cross-fitting
def evaluate_scores(labels, prob):
    return {
        "Brier": float(brier_score_loss(labels, prob)),
        "ROC_AUC": float(roc_auc_score(labels, prob)),
        "AP": float(average_precision_score(labels, prob)),
    }


def develop(fit):
    data = fit[FEATURES].to_numpy()
    y = fit.bad.to_numpy()
    folds = list(GroupKFold(n_splits=5).split(data, y, groups=fit.breed))
    candidates = {
        "Logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, C=.5)),
        "Small trees": GradientBoostingClassifier(n_estimators=75, max_depth=2, learning_rate=.065,
                                                  min_samples_leaf=28, random_state=SEED),
    }
    oof = {}
    for name, estimator in candidates.items():
        prob = np.empty(len(fit))
        for tr, val in folds:
            assert not set(fit.breed.iloc[tr]).intersection(fit.breed.iloc[val])
            fitted = clone(estimator).fit(data[tr], y[tr])
            prob[val] = fitted.predict_proba(data[val])[:,1]
        oof[name] = prob
    scores = {name:evaluate_scores(y, prob) for name, prob in oof.items()}
    print("Breed-grouped development predictions")
    print(pd.DataFrame(scores).T.round(4))
    selected = min(scores, key=lambda k: scores[k]["Brier"])
    threshold = float(np.quantile(oof[selected], 1-REVIEW_SHARE))
    estimator = candidates[selected].fit(data, y)
    print("Locked model:", selected, "| review cutoff:", round(threshold, 5))
    return estimator, selected, threshold, scores


# %% Export
def export_model(model, selected, threshold):
    artifact = {"features": FEATURES, "name": selected, "threshold": threshold}
    if selected == "Logistic":
        scaler, head = model.steps[0][1], model.steps[1][1]
        artifact.update(mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),
                        weights=head.coef_[0].tolist(),intercept=float(head.intercept_[0]))
    else:
        prior = model.init_.class_prior_[1]
        trees = []
        for tree in model.estimators_[:,0]:
            t = tree.tree_
            nodes = []
            for node, key in enumerate(t.feature):
                if t.children_left[node] == t.children_right[node]:
                    nodes.append([float(t.value[node,0,0])])
                else:
                    nodes.append([int(key),float(t.threshold[node]),int(t.children_left[node]),int(t.children_right[node])])
            trees.append(nodes)
        artifact.update(intercept=float(np.log(prior/(1-prior))), rate=model.learning_rate, trees=trees)
    return artifact


def portable(x, spec):
    if "weights" in spec:
        logits = spec["intercept"] + ((x-spec["mean"])/spec["scale"]) @ spec["weights"]
    else:
        x = x.astype(np.float32)
        logits = np.full(len(x),spec["intercept"])
        for tree in spec["trees"]:
            def add(node, index):
                values = tree[node]
                if len(values) == 1:
                    logits[index] += spec["rate"]*values[0]
                    return
                key, threshold, left, right = values
                go_left = x[index,key].astype(np.float64) <= threshold
                add(left,index[go_left])
                add(right,index[~go_left])
            add(0,np.arange(len(x)))
    return 1/(1+np.exp(-logits))


# %% Evaluation
def test_run(fit, held, estimator, artifact):
    x = held[FEATURES].to_numpy()
    y = held.bad.to_numpy()
    prob = estimator.predict_proba(x)[:,1]
    exported = portable(x,json.loads(json.dumps(artifact)))
    assert np.allclose(prob,exported,rtol=0,atol=1e-10)
    held["risk"] = prob
    held["flag"] = prob >= artifact["threshold"]
    # An almost empty or full foreground is always shown as a framed photograph.
    held["unusable"] = (held.coverage <= .008) | (held.coverage >= .985)
    held["review"] = held.flag | held.unusable
    stats = {
        "Development prior":evaluate_scores(y, np.full(len(held),fit.bad.mean())),
        "Raw pixel ambiguity":evaluate_scores(y, held.ambiguity),
        "Pawpost":evaluate_scores(y,prob),
    }
    print("Held-out risk ranking and probability errors")
    print(pd.DataFrame(stats).T.round(4))
    print("Raw ambiguity is a heuristic ranker, not a calibrated probability.")
    return stats


def summary(part):
    review = part.review
    failures = part.bad.astype(bool)
    caught = int((review & failures).sum())
    return {
        "n":len(part), "ellipse":float(part.ellipse_iou.mean()), "iou":float(part.mask_iou.mean()),
        "strict":float(part.strict_iou.mean()), "ambiguous_pixels":float(part.unknown.mean()),
        "failure_rate":float(failures.mean()), "failures":int(failures.sum()),
        "coverage":float((~review).mean()), "reviewed":int(review.sum()),
        "caught":caught, "missed":int(failures.sum())-caught, "false_alerts":int(review.sum())-caught,
        "fallbacks":int(part.unusable.sum()),
        "review_precision":caught/max(int(review.sum()),1),
        "failure_recall":caught/max(int(failures.sum()),1),
        "auto_failure":float(failures[~review].mean()),
        "auto_iou":float(part.mask_iou[~review].mean()),
    }


def analyze(held):
    results = {name:summary(rows) for name,rows in [("all",held),*held.groupby("species")]}
    print("One observation per image. Review includes the empty/full-mask fallback.")
    print(pd.DataFrame(results).round(4))
    print("Failure examples. These identifiers reference the original public benchmark.")
    columns = ["id","mask_iou","risk","coverage","unknown"]
    print("Unflagged failures with lowest IoU")
    print(held.loc[(held.bad==1)&~held.review].nsmallest(4,"mask_iou")[columns].round(3).to_string(index=False))
    print("Good masks that triggered a warning")
    print(held.loc[(held.bad==0)&held.review].nlargest(4,"risk")[columns].round(3).to_string(index=False))
    print("Risk label sensitivity, using the same frozen scores")
    for threshold in [.70,.80,.90]:
        print(f"IoU < {threshold:.2f} | prevalence {(held.mask_iou<threshold).mean():.3f}"
              f" | auto subset {(held.loc[~held.review,'mask_iou']<threshold).mean():.3f}")
    return results


# %% Paired intervals
def uncertainty(held, n=2000):
    """Bootstrap whole breed groups, preserving pairs when comparing decisions."""
    values = held.assign(auto=~held.review, bad_auto=held.bad*(~held.review))
    numeric = ["mask_iou","ellipse_iou","bad","bad_auto","auto"]
    grouped = values.groupby("breed")[numeric].sum().assign(size=values.groupby("breed").size())
    rng = np.random.default_rng(SEED)
    draws = rng.integers(len(grouped),size=(n,len(grouped)))
    totals = grouped.to_numpy(dtype=float)[draws].sum(axis=1)
    mask, ellipse, bad, bad_auto, auto, size = totals.T
    stats = {"mean_iou":mask/size, "paired_gain":(mask-ellipse)/size,
             "risk_difference":bad/size-bad_auto/auto}
    ci = {k:np.quantile(v,[.025,.975]).tolist() for k,v in stats.items()}
    print("95% breed-clustered bootstrap intervals")
    print(pd.DataFrame(ci,index=["lower","upper"]).round(4).T)
    return ci


# %% Browser delivery
def save_artifacts(out, artifact, result, metrics, oof, intervals, mode="quick"):
    out.mkdir(parents=True,exist_ok=True)
    r = result["all"]
    label = "Quick" if mode=="quick" else "Fine fur"
    artifact["evidence"] = (
        f"{label} averaged {r['iou']:.1%} overlap (IoU) across {r['n']:,} Oxford-IIIT Pet test photos "
        f"on labelled pixels, versus {r['ellipse']:.1%} for a simple oval. "
        f"The check flagged {r['caught']} of {r['failures']} masks below 80% IoU. "
        f"It missed {r['missed']}. These are photo tests, not fundraising results."
    )
    payload = json.dumps(artifact,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    prefix = "window.CHECK_MODEL=" if mode=="quick" else "window.DETAIL_MODEL="
    (out/"quality.js").write_text(prefix+payload+";\n",encoding="utf-8")
    report = dict(n=7349,test=result,metrics=metrics,model=artifact["name"],
                  threshold=artifact["threshold"],development=oof,intervals=intervals)
    (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(artifact["evidence"])
    print("Serialized predictor bytes:",len(payload.encode()))


# %% Local runner
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("table",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--mode",choices=["quick","detail"],default="quick")
    config = parser.parse_args()
    fit, held = audit(pd.read_csv(config.table))
    estimator, selected, threshold, oof = develop(fit)
    artifact = export_model(estimator, selected, threshold)
    metrics = test_run(fit,held,estimator,artifact)
    results = analyze(held)
    ci = uncertainty(held)
    save_artifacts(config.out,artifact,results,metrics,oof,ci,config.mode)
    held[["id","risk","review"]].to_csv(config.out/"predictions.csv",index=False)
