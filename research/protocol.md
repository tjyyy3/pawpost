# Evaluation plan

Freeze before measuring the official test split.

- Input is a single photo mapped to 320 × 320 RGB. Keep the first raw sigmoid saliency output of frozen U²-Net-p. No label, breed or filename enters a predictor.
- Score foreground IoU on known pixels of the Oxford-IIIT Pet trimap. Ignore boundary label 3. Also report the harsher convention that treats it as background. Measure an ellipse baseline. A binary cutoff of 0.5 corresponds to 50% alpha in the card.
- A mask is considered risky for the purpose of this study when known-pixel IoU is below 0.80. This is an engineering proxy. It cannot tell us whether an owner likes a postcard.
- Train a small quality estimator on trainval only. Remove exact image overlaps from development if seen in test. Use five folds grouped by breed for out-of-fold development. Compare a constant rate, raw uncertainty and learned alternatives. Select the learned model with lower out-of-fold Brier loss. Reserve roughly the riskiest 15% for a cutout check using a fixed out-of-fold quantile. No tuning on test.
- Report failure ranking, probability error, automatic coverage and residual error, with results by species. Resample test breeds as groups for paired uncertainty. Check sensitivities, high-confidence misses and unnecessary warnings. Show all drop counts.
- The product never blocks access to the original. Contributions, operating costs and conversion scenarios are separate from mask metrics. No clinical, behavioral, conversion or donation labels are available.
