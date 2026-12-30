"""Build and run an offline Kaggle notebook from the released feature summaries."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from textwrap import dedent

import nbformat as nb
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT/"research"
STUDY = (RESEARCH/"study.py").read_text(encoding="utf-8")
sections = {chunk.splitlines()[0].strip():"\n".join(chunk.splitlines()[1:]).strip()
            for chunk in STUDY.split("# %% ")[1:]}
book = nb.v4.new_notebook()
book.metadata.kernelspec={"display_name":"Python 3","language":"python","name":"python3"}


def cell(value,code=False,hide=False):
    c=(nb.v4.new_code_cell if code else nb.v4.new_markdown_cell)(dedent(value).strip())
    c.id=f"pawpost-{len(book.cells)+1:02d}"
    if hide:
        c.metadata["jupyter"]={"source_hidden":True}
        c.metadata["tags"]=["hide-input"]
    book.cells.append(c)


def embed():
    files={}
    for key in ("quick","detail","edges"):
        data=(RESEARCH/"data"/(key+".csv.gz")).read_bytes()
        files[key]=(hashlib.sha256(data).hexdigest(),base64.b64encode(data).decode())
    parts=["# Compressed, derived observations. No original photos. Run unchanged.","payload = {"]
    for key,(digest,body) in files.items():
        parts.append(f"    '{key}': ('{digest}', (")
        parts.extend("        '"+body[i:i+2048]+"'" for i in range(0,len(body),2048))
        parts.append("    )),")
    parts.append("}")
    cell("\n".join(parts),True,True)


cell("""
# Pawpost • How a better cutout can fund a rescue

[Try a card](https://tjyyy3.github.io/pawpost/) · [Run the shelter demo](https://tjyyy3.github.io/pawpost/?fund=vet&qty=6&unit=4500&id=CARE-01&place=penang) · [Source and full image pipeline](https://github.com/tjyyy3/pawpost)

A pet owner chooses an illustrated Malaysian destination, adds a message, and simulates a gift to download a two-sided keepsake. A rescue can build an invitation for a specific expense. The studio estimates card fees, keeps photos on the owner's device, and can switch from a fast outline to a higher-quality matte.

**Two questions.** How often does fine matting prevent a poor cutout? Can we identify risky outlines early enough to offer a manual correction? We also test a separate financial scenario. All gifts, budgets and payment records are simulations.

**Run all with a CPU and internet disabled.** This notebook reads frozen image-level measurements in the first hidden code cell, refits both quality models, checks their portable implementations, plots the held-out results and computes net proceeds. It needs NumPy, pandas, scikit-learn, Matplotlib and IPython. It does not train the two pretrained segmentation networks or download private data.
""")
cell("""
## 1 · What is measured

We processed the official [Oxford-IIIT Pet](https://www.robots.ox.ac.uk/~vgg/data/pets/) splits (Parkhi, Vedaldi, Zisserman & Jawahar, CVPR 2012). The public archives contain extra files outside the split lists. The evaluation uses exactly the 3,680 development and 3,669 test entries, covering 37 breeds.

- **Quick.** Frozen [U²-Net-p](https://github.com/xuebinqin/U-2-Net) in ONNX from [rembg](https://github.com/danielgatis/rembg), 320 × 320. Raw foreground probability is measured before the studio's RGB refinement.
- **Fine fur.** [BiRefNet Lite Matting](https://huggingface.co/ZhengPeng7/BiRefNet_lite-matting) at 512 × 512 with half-precision stored weights and float32 inference. Its continuous alpha is resampled to the same 320 × 320 evaluation grid. The comparison does not claim to exclude overlap in external model pretraining.
- **Baseline.** A fixed central oval. The main score is the mean of image-wise intersection over union (IoU) after thresholding at 0.5. Foreground is label 1, background label 2, and label 3 is unclassified. We separately measure sensitivity to counting every unclassified pixel as background.
- **Data lineage.** The hidden cell contains the same compressed tables as [research/data](https://github.com/tjyyy3/pawpost/tree/main/research/data). [Extract](https://github.com/tjyyy3/pawpost/blob/main/research/extract.py), [detail evaluation](https://github.com/tjyyy3/pawpost/blob/main/research/test_detail.py) and [browser audit](https://github.com/tjyyy3/pawpost/blob/main/tests/edges.py) regenerate the raw measurements. Models do not consume filenames, breed, species, ground-truth features or the input fingerprint.

No PetFinder application was queried. Bundled AI-generated pets are outside the benchmark.
""")
embed()
cell(sections["Setup"]+"""

import gzip, hashlib, io, base64
from IPython.display import display, Image as FigureImage
from matplotlib.figure import Figure

def load_table(name):
    digest, encoded = payload[name]
    data = base64.b64decode(encoded)
    assert hashlib.sha256(data).hexdigest() == digest
    return pd.read_csv(io.BytesIO(gzip.decompress(data)))

frames = {name:load_table(name) for name in ['quick','detail']}
edges = load_table('edges')
assert frames['quick'].id.equals(frames['detail'].id)
assert len(edges)==370 and edges.id.is_unique
print("Verified three table digests and aligned image IDs.")
""",True)
cell(sections["Audit"]+"""

sets = {}
for mode,frame in frames.items():
    print(mode)
    sets[mode] = audit(frame)
    for name,part in zip(['development','test'], sets[mode]):
        usable = part.true_area > 0
        print(name, 'zero-foreground references', int((~usable).sum()),
              '| IoU including them', round(part.mask_iou.mean(),4),
              '| without them', round(part.loc[usable,'mask_iou'].mean(),4))
assert edges.id.isin(sets['quick'][1].id).all()
""",True)
cell("""
The exact-input check finds no duplicates across the two splits. It cannot detect all near-duplicates. Seven examples in each split have no known foreground on the resized reference grid. We retained them with the predefined IoU convention, even when the model found an animal. The sensitivity calculation above quantifies this annotation issue.

## 2 · Learn when to suggest checking the edges

A low-quality outline means known-pixel IoU below 0.80. This threshold is a visual engineering proxy, not a measured owner preference. The estimator sees 18 mask geometry and confidence features. We compare regularized logistic regression and shallow boosted trees using out-of-fold Brier loss. Development folds hold out entire breeds. We keep model settings the same for both paths and never fit on the official test rows.

The review threshold is the 85th percentile of out-of-fold development scores. This is a workload choice, so the fraction flagged on new data can differ. Extremely empty or full masks also trigger a fallback. The product always offers framing and touch-up tools.
""")
cell(sections["Cross-fitting"]+"\n\n"+sections["Export"],True)
cell("""
models = {}
for mode,(fit,_) in sets.items():
    print(mode)
    estimator, selected, threshold, oof = develop(fit)
    models[mode] = (estimator, export_model(estimator,selected,threshold),oof)
""",True)
cell("""
## 3 · Evaluate on 3,669 held-out photos

A lower Brier score is better. Higher ROC AUC and average precision indicate better ranking of risky masks. The comparison with raw pixel ambiguity is a ranking baseline. It has not been calibrated as an image-level probability. The unflagged group is selected, so its lower error rate is not evidence that the warning caused a correction.
""")
cell("\n\n".join(sections[key] for key in ["Evaluation","Paired intervals","Browser delivery"]),True)
cell("""
destination=Path('pawpost-results')
reports={}
for mode,(fit,held) in sets.items():
    print('\\n',mode.upper())
    estimator,artifact,oof=models[mode]
    metrics=test_run(fit,held,estimator,artifact)
    report=analyze(held)
    ci=uncertainty(held)
    reports[mode]=report
    save_artifacts(destination/mode,artifact,report,metrics,oof,ci,mode)

q=sets['quick'][1]
f=sets['detail'][1]
assert q.id.equals(f.id)
change = pd.crosstab(q.bad.rename('Quick below 0.80'), f.bad.rename('Fine below 0.80'))
print('Transitions at 0.80 IoU')
display(change)
pairs=pd.DataFrame({'gain':f.mask_iou-q.mask_iou,'breed':q.breed}).groupby('breed')['gain'].agg(['sum','size'])
rng=np.random.default_rng(SEED)
draws=rng.integers(len(pairs),size=(2000,len(pairs)))
sums=pairs.to_numpy()[draws].sum(axis=1)
print('Paired change, percentage points',round(100*(f.mask_iou-q.mask_iou).mean(),2),
      '95% breed-clustered interval',np.round(100*np.quantile(sums[:,0]/sums[:,1],[.025,.975]),2))
""",True)
cell("""
Fine fur rescues 631 below-threshold cases and creates 107 new ones. On this dataset its gain is larger for cats. This is why the studio lets the owner compare both versions. The warning model still misses difficult cases, including a confidently segmented wrong foreground. The two models' fallback conditions and the estimated probabilities can be inspected in [the studio](https://github.com/tjyyy3/pawpost/blob/main/web/portrait.js). Browser resizing, decoder and floating point differences can change marginal decisions.

Results depend on the unknown boundary label. Calling it background penalizes even correct translucent hairs. Excluding it can hide visible halos. Neither convention measures perceived image quality.
""")
cell("""
ink,green,red,gray='#18334e','#087867','#bb4034','#d5ddd9'
def show(fig, name):
    sink=io.BytesIO()
    fig.savefig(sink,format='png',dpi=140,facecolor=fig.get_facecolor(),bbox_inches='tight')
    (destination/name).write_bytes(sink.getvalue())
    display(FigureImage(data=sink.getvalue(),width=1000))

fig=Figure(figsize=(11.5,4.4),facecolor='#fffdf6',layout='constrained')
left,right=fig.subplots(1,2)
for ax in (left,right):
    ax.set_facecolor('#fffdf6')
    ax.spines[:].set_visible(False)
    ax.tick_params(axis='both',length=0,pad=6,colors=ink)
    ax.grid(axis='x',color='#e8e8df')
    ax.set_axisbelow(True)
labels=['Fixed oval','Quick','Fine fur']
values=[q.ellipse_iou.mean(),q.mask_iou.mean(),f.mask_iou.mean()]
left.barh(labels,values,color=[gray,red,green],height=.54)
for j,v in enumerate(values):
    left.text(v-.025,j,f'{v:.1%}',weight='bold',ha='right',va='center',color=ink if j==0 else 'white')
left.set(xlim=(0,1.02),xlabel='Mean IoU on known pixels')
left.set_title('Subject overlap',loc='left',color=ink,fontweight='bold',pad=14)
right.plot([0,1],[0,1],linestyle='--',color='#819188',label='Ideal calibration')
for label,test,colour in [('Quick',q,red),('Fine fur',f,green)]:
    bins=pd.qcut(test.risk,q=10,duplicates='drop')
    tab=test.groupby(bins,observed=True)[['risk','bad']].mean()
    right.plot(tab.risk,tab.bad,'o-',label=label,color=colour)
right.set(xlim=(-.02,1),ylim=(-.02,1),xlabel='Predicted risk by test decile',ylabel='Observed fraction below 0.80')
right.legend(frameon=False,loc='upper left')
right.set_title('When to ask for a second look',loc='left',color=ink,fontweight='bold',pad=14)
show(fig,'quality.png')
""",True)
cell("""
## What if only warned owners choose Fine fur?

This follow-up uses the original, frozen Quick review rule. We added this question after seeing the aggregate test results. It is a descriptive policy replay on the same images, with no new model fitting or threshold search. The app suggests looking at the edges and leaves the 92 MB download optional. No one has measured whether an owner accepts the suggestion.

For each photo with a Quick warning, assume the user requests Fine. If its foreground coverage falls outside the usable range, the studio keeps the initial version. The random baseline is the expected result of requesting Fine independently at the same average rate. The last row includes the fallback, so it can differ from raw Fine. The computation uses one cold upload per image. A retained Quick score remains a mask score even if the interface shows the original frame.
""")
cell("""
# Reuse the existing review threshold. Retain the first mask when a Fine result is unusable.
assert q.id.equals(f.id)
quick_iou=q.mask_iou.to_numpy()
fine_iou=f.mask_iou.to_numpy()
offered=q.review.to_numpy(dtype=bool)
usable=~f.unusable.to_numpy(dtype=bool)
adopt=offered & usable
guided=np.where(adopt,fine_iou,quick_iou)
# This is an analysis of reference masks. The original frame is never scored as a cutout.
policy_metrics={}
for label,requests in [('Quick only',np.zeros(len(q))),('Random at the same rate',np.full(len(q),offered.mean())),
                       ('On a Quick warning',offered.astype(float)),('Always request Fine',np.ones(len(q)))]:
    mixed=requests*usable
    policy_metrics[label]=[100*requests.mean(), 100*np.mean(quick_iou+mixed*(fine_iou-quick_iou)),
        np.sum((quick_iou<.8)+mixed*((fine_iou<.8).astype(int)-(quick_iou<.8).astype(int))),
        np.sum(mixed*(quick_iou<.8)*(fine_iou>=.8)),np.sum(mixed*(quick_iou>=.8)*(fine_iou<.8)),
        requests.mean()*92.1]
policies=pd.DataFrame.from_dict(policy_metrics,orient='index',columns=['Request %','Mean IoU %','Under 0.80','Recovered','New misses','Extra MB / cold upload'])
display(policies.round(2))
policies.to_csv(destination/'request-policy.csv')
print('Warning offers',offered.sum(),'usable results',adopt.sum(),'unchanged after invalid Fine',sum(offered & ~usable))
assert np.allclose(guided[~adopt],quick_iou[~adopt])
assert np.isclose(policies.loc['On a Quick warning','Mean IoU %'],100*guided.mean())
effect=(guided-quick_iou)-offered.mean()*usable*(fine_iou-quick_iou)
stats=pd.DataFrame({'value':effect,'breed':q.breed}).groupby('breed').value.agg(['sum','size']).to_numpy()
bootstrap=np.random.default_rng(271).integers(len(stats),size=(2000,len(stats)))
samples=stats[bootstrap].sum(axis=1)
print('Guided minus random, pp at fixed reference share',round(effect.mean()*100,2),
      '95% breed cluster interval',np.round(np.quantile(100*samples[:,0]/samples[:,1],[.025,.975]),2))
""",True)
cell("""
The 494 warning cases yield 489 usable Fine masks. Under full acceptance, the mean reaches 91.33% compared with 88.08% at the same random request rate. The conditional rule recovers 305 poor outlines and creates 13 new ones. With a cold cache, Fine adds about 12.4 MB per new photo on average under this scenario. The bootstrap interval groups by breed and holds the reference request share fixed. Unknown hair pixels, user choices, device failures and framing preferences are outside the simulation.
""")
cell("""
## 4 · The visible edge matters

We fixed the quick RGB-guidance settings on 148 development photos (four per breed) after inspecting rough fur against the postcard sky. This part of the analysis followed the first product review. We chose each subset by sorting a fixed hash of the image ID within breed. The paired audit below takes ten test images per breed, 370 in total.

For each image, count only known pixels within 2% of the shorter image side of the unclassified trimap band. **Spill** is mean alpha on known background. **Loss** is mean missing alpha on known foreground. The balanced error averages these two means, then averages images equally. Lower is better. The plain and guided quick alpha maps use the same frozen model output. The fine path uses its own network. We exclude no images from this audit.

This is an edge proxy. It cannot grade the true colours of translucent hair. Our browser [foreground reconstruction](https://github.com/tjyyy3/pawpost/blob/main/web/foreground.js) adapts [Fast Multi-Level Foreground Estimation](https://arxiv.org/abs/2006.14970) to reduce colour contamination. A visual check is still important.
""")
cell("""
assert not edges.isna().any().any()
comparison = pd.DataFrame({
    title:[edges[key+'_'+m].mean() for m in ['iou','spill','loss','balanced']]
    for title,key in [('Plain quick','plain'),('Guided quick','guided'),('Fine fur','detail')]
},index=['IoU','Background spill','Foreground loss','Balanced error'])
display(comparison.round(4))
print('Fine fur reduces balanced error on',
      int((edges.detail_balanced<edges.guided_balanced).sum()), 'of',len(edges),'photos.')
""",True)
cell("""
Fine fur loses less foreground on average while keeping a little more background. The net balance improves but neither path wins every image. The main grid result and the edge subset are separate estimates. The app uses a faster browser rasterizer and the numerical comparison does not validate exact human preferences or pretraining independence.
""")
cell("""
## 5 · Would the gift survive the costs?

In the proposed pilot the participating rescue owns its hosted checkout. A successful domestic card payment is modelled at [3% + RM 1](https://stripe.com/en-my/pricing). A RM 15 payment therefore yields RM 13.55 before other expenses. Pawpost takes no fee. Checkout, fund identity and any disbursement are simulated here.

We model 1,000 active visitors in a month, each making at most one gift. The default 2% scenario is an assumption. There are no observed conversion data. The [GitHub Pages demo](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) does not process transactions. A live pilot needs a suitable static host and a separate payment provider. [Static asset requests on Cloudflare Pages](https://developers.cloudflare.com/pages/functions/pricing/) are one possible zero server-inference-cost deployment. Labour, device electricity, acquisition, refunds and taxes are excluded from the first scenario table.
""")
cell("""
def processor(sen):
    return 100+(3*sen+50)//100

def net(sen):
    return sen-processor(sen)

def minimum_gross(target_sen):
    amount=(100*(target_sen+100)+96)//97
    while net(amount-1)>=target_sen:
        amount-=1
    return amount

assert net(1500)==1355 and minimum_gross(4500)==4742
def scenario(gifts, gift_sen=1500, host_rm=0, refunds=0):
    # An original processing fee is retained even on a full refund in this stress test.
    gross=gifts*gift_sen
    fees=gifts*processor(gift_sen)
    return [gifts, gift_sen/100, gross/100, fees/100, refunds*gift_sen/100,
            host_rm, (gross-fees-refunds*gift_sen)/100-host_rm]

scenarios=pd.DataFrame([scenario(k) for k in (0,5,10,20,50)]+
                        [scenario(20,500),scenario(20,3000),scenario(20,1500,50,2)],
     columns=['Gifts / 1000','Gift RM','Gross','Fees','Refunds','Hosting','Net RM'])
display(scenarios.round(2))
assert scenarios.loc[3,'Net RM']==271
print('RM 50 in fixed monthly hosting would require',
      int(np.ceil(5000/net(1500))), 'settled gifts of RM 15 to break even.')
print('Amount to cover one RM 45 unit after our example fees:',minimum_gross(4500)/100)
""",True)
cell("""
## How many smaller gifts would match the reference month?

A free front provides something worth keeping even at zero spend. The demo gift adds both high-resolution sides, a lock-screen wallpaper and a portrait stamp. Any amount from RM 5 has the same benefits. The question is how much more often a smaller gift would have to be chosen to match twenty gifts of RM 15. This comparison holds visitor count, fixed costs and refund rates constant at 1,000, RM 0 and zero respectively.
""")
cell("""
target_sen=20*net(1500)
fee_rows=[]
for amount in [500,1000,1500,3000]:
    count=(target_sen+net(amount)-1)//net(amount)
    fee_rows.append([amount/100,100*processor(amount)/amount,net(amount)/100,
                     count,count/10,net(amount)*count/100])
thresholds=pd.DataFrame(fee_rows,columns=['Gift RM','Fee %','Net RM','Gifts to match','Conversion %','Net at threshold RM'])
display(thresholds.round(2))
assert thresholds['Gifts to match'].tolist()==[71,32,20,10]
print('Vet checkup example, fraction covered by RM 15:',round(net(1500)/4500,3))
assert minimum_gross(4500)==4742 and net(4741)<4500 and net(4742)==4500
""",True)
cell("""
RM 5 is an accessible choice and loses 23% to example fees. Matching the reference proceeds needs 71 of 1,000 visitors at that amount. A larger suggested gift can reduce conversion. These thresholds do not tell us which asking price will work. They explain why the demo retains RM 15 as an editable example and shows the net amount next to the unit cost.
""")
cell("""
There is no remote inference service. The device performs the computation. The initial studio with six thumbnails transfers about 1.7 MB in decoded assets. Full scenes load when selected. Assume 1,000 cold starts, one more destination each, 500 new uploads and 100 Fine requests. That gives about 19.3 GB of decoded assets. Standard HTTP compression may reduce network bytes. Actual transfer depends on caching, compression and repeats. Downloads of finished PNGs come from local memory. The app does not send the image, message or CSV.

**A rescue-facing check.** The sample drive targets six visits at RM 45 each. Two unique settled gifts of RM 15 and RM 30 contribute RM 41.65 after fees. An extra refund retains RM 1.15 in this conservative model. A duplicate, pending event and off-drive payment add no credit. The remaining gap is RM 229.50. This is a local rehearsal using [anonymous event rows](https://github.com/tjyyy3/pawpost/blob/main/submission/sample-drive.csv). Only a trusted processor can establish that money was received.
""")
cell("""
def monthly_gb(visitors=1000,uploads=500,fine=100,extra_scenes=1):
    # Rounded decimal MB of the three independently loaded asset groups.
    return ((1.7+.39*extra_scenes)*visitors + 16.0*uploads + 92.1*fine)/1000
print('Illustrative uncompressed transfer, GB:',round(monthly_gb(),2))
print('Stress case, every visitor tries all six destinations and both engines, GB:',round(monthly_gb(1000,1000,1000,5),2))
reported=net(1500)+net(3000)-processor(500)
print('Sample net and remaining gap, RM:',reported/100,(6*4500-reported)/100)
assert reported==4050
""",True)
cell("""
## 6 · What would change our mind?

Test two arms with the same verified partner, cause, payment options and acquisition channel. Randomize consenting visitors to a standard appeal or to the appeal with a free postcard and optional gift set. Count everyone assigned, including people who leave with just the free image. The primary outcome would be net settled MYR per assigned visitor over 30 days, after refunds, fees and hosting. Track time to download, opt-outs, cases needing a correction and repeat exposure. Only verified settlements count. The pilot needs rescue-controlled checkout, signed processor events, deduplication by payment ID and a review of chargebacks. A click, trial download or local CSV cannot verify a donation. Stop on erroneous routing or unexpected photo transmission.

High mask overlap alone says nothing about willingness to pay. Until this experiment runs, the economic results remain scenarios. The model checks only flag possible mask problems. They do not authenticate shelters or infer an animal’s needs.

**Artifacts.** Each model writes a JavaScript predictor and a metrics file below `pawpost-results`. The [verification test](https://github.com/tjyyy3/pawpost/blob/main/tests/model_check.py) compares the production JavaScript evaluator with every held-out score from the corresponding trained estimator.
""")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--work",type=Path,required=True)
    work=p.parse_args().work.resolve()
    work.mkdir(parents=True,exist_ok=True)
    nb.validate(book)
    client=NotebookClient(book,timeout=480,kernel_name="python3",record_timing=False,
                          resources={"metadata":{"path":str(work)}})
    client.execute()
    for c in book.cells:
        if c.cell_type=='code':
            assert c.execution_count is not None
            assert not any(o.output_type=='error' for o in c.outputs)
    for mode,file in [("quick","quality.js"),("detail","detail-quality.js")]:
        exported=(work/"pawpost-results"/mode/"quality.js").read_text(encoding='utf8')
        public=(ROOT/"web"/file).read_text(encoding='utf8')
        assert exported==public,mode
    nb.validate(book)
    path=ROOT/"submission"/"Pawpost.ipynb"
    nb.write(book,path)
    print(len(book.cells),"cells. Both files match the site.",path.name,path.stat().st_size)
