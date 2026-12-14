# ML evaluation (synthetic data)

Train rows: 4800, test rows: 1200 (144 suspicious).

| | Precision | Recall | F1 |
|---|---|---|---|
| Random Forest | 0.883 | 0.993 | 0.935 |
| Rules only | 0.838 | 0.646 | 0.729 |

Confusion matrix (Random Forest, test set):

| | Predicted normal | Predicted suspicious |
|---|---|---|
| Actually normal | 1037 | 19 (false positives) |
| Actually suspicious | 1 (false negatives) | 143 |

Top features: failed_logins (0.304), bytes_per_connection (0.245), bytes_sent (0.216), connections (0.125), duration (0.057), proto_DNS (0.026)

## False positive example
{'protocol': np.str_('TCP'), 'duration': 32.4, 'bytes_sent': 332398, 'failed_logins': 0, 'connections': 2, 'label': 0, 'score': 0.99}

## False negative example
{'protocol': np.str_('HTTP'), 'duration': 1.1, 'bytes_sent': 11988, 'failed_logins': 3, 'connections': 3, 'label': 1, 'score': 0.37}

Limitations: data is synthetic, so these numbers show the pipeline works, not how the model would perform on real traffic.