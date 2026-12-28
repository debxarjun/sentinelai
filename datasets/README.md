# Predictive-maintenance datasets

Place a CSV dataset in this directory before training a model. The Phase 4 training service supports
the AI4I 2020 field names by default:

- `Air temperature [K]`
- `Process temperature [K]`
- `Rotational speed [rpm]`
- `Torque [Nm]`
- `Tool wear [min]`
- `Machine failure` (the default target column)

The dataset is deliberately not included in the repository. Record its origin and licence before
using it in a presentation or deployment. Training writes a versioned evaluation report alongside
the persisted model in `trained_models/`.
