# Model Evaluation Report

The application creates the actual model evaluation report only after `POST /api/v1/ml/train`
successfully trains against a supplied dataset. The generated JSON is saved as
`trained_models/failure_classifier_report.json` and captures:

- model version and UTC training time;
- source dataset filename and SHA-256 fingerprint;
- target and feature specification;
- total and positive sample counts;
- precision, recall, F1, ROC-AUC, average precision, and confusion matrix.

This repository intentionally does not include fabricated model results. Use the generated report in
your presentation after recording the dataset source, version, licence, and the decision threshold.
