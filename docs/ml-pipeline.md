# ML Pipeline

1. **Ingest and profile**: load AI4I/NASA datasets and label provenance; reject schema drift.
2. **Prepare**: split by time or machine to prevent leakage, impute training-only statistics, encode categorical features, and scale numerical values where required.
3. **Engineer features**: rolling mean, variance, gradients, operating regime, and sensor ratios. Store a reproducible feature specification.
4. **Train**: compare Random Forest and gradient boosting models with cross-validation. Isolation Forest is separately trained on known-normal telemetry windows.
5. **Evaluate**: report precision, recall, F1, ROC-AUC, PR-AUC, calibration, confusion matrix, and threshold trade-offs. Accuracy is supplemental only.
6. **Persist**: save artifact, feature spec, threshold, dataset fingerprint, model version, and evaluation report together.
7. **Serve and monitor**: validate incoming feature shape, emit probability plus uncertainty/calibration context, monitor drift, and retrain only via an auditable job.

Failure probability means model-estimated risk under the training definition and horizon; it never states that a failure will occur or implies a guaranteed remaining useful life.
