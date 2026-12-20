# Exploratory results summary

## Legacy-model Path A pilot
63 total runs (7 policies × 3 workload configurations × 3 seeds). Across these exploratory rows, Path A averaged 37.33 completed processes, 113.78 work-loss units, 22.33 recovery events, and 18.89 unresolved-deadlock checks. The cap of three produced no termination in these pilot runs; unresolved events are a known consequence when every eligible cycle member has reached the cap. These aggregates are descriptive only and are not confirmatory.

## Expanded simulator smoke experiment
60 rows (10 policies × 3 detection schedules × 2 seeds), using 60 jobs, 3 resource types, 1 instance per type, load parameter 3.0, cycle length 4, and 200 simulation units. Path A and adaptive-runtime score had identical means in several conditions because the same score weights and selected candidates can coincide; this pilot is too small to infer superiority. Periodic detection had lower mean wasted work in this smoke grid than immediate detection for the shown settings, but it also changes recovery frequency and completion outcomes; this is not a general conclusion.

P99 latency values are close to the horizon because many jobs remain unfinished; the metric uses horizon-arrival as a censoring lower bound for unfinished jobs. Interpret with the unfinished fraction and consider survival-analysis reporting for confirmatory work.

The full experiment, preregistered splits, confidence intervals, effect sizes, sensitivity analysis, and real-engine evaluation remain outstanding. See the CSVs for row-level results.
