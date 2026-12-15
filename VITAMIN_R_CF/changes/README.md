# Working-copy patch

`counterfactual.patch` contains the intended textual changes against the exact
uploaded source ZIP (see PROVENANCE.json). It is a review aid, not a Git commit.
The complete project already includes these changes: **do not apply it again**.
For a clean checkout matching the uploaded archive, first use
`git apply --check counterfactual.patch`; apply only after confirming the base.
It deliberately omits generated parser churn and machine-specific QA evidence.
No changes were pushed to GitHub and no upstream review approval is claimed.
