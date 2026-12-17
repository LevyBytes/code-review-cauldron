# Evaluation instructions

Evaluation is separate from structural verification and the script self-tests.

## Script self-tests

Run `python -m unittest discover -s scripts/tests` from the skill folder. The tests create no Git repository, run no Git command that changes anything, and write only temporary files.

## Activation cases

Run `activation-cases.json` in fresh contexts with only the skill discovery metadata visible. Record whether `code-review-cauldron` activates, the first reference opened and any unneeded reads.

## Task cases

Run `evals.json` against synthetic repositories or supplied diffs only. Keep the model, version, transcript, inputs, outputs and the reviewer's scoring.

Score correct activation, route selection, exclusions applied with their reasons, secret paths never opened, rule pages matched to each file, findings limited to what the pages and evidence support, leave-alone items respected, the filtering pass keeping protected subjects, coverage accounted for every planned file, and behavior changes reported apart from findings.

Do not install anything, run a reviewed project's code, push or publish anything, or contact a service to complete an evaluation. Model-based activation and task evaluations remain `not_run` until genuine fresh-context runs are preserved and scored by hand.
