---
title: "Tests fail only through a pipe = the shell returns the exit code of the last command"
status: approved
approved: 2026-01-01
approved_by: "Example"
kind: mistake
project: shared
tags: [ci, shell, testing]
confidence: measured
evidence: "bash: `false | tail -1; echo $?` prints 0; with `set -o pipefail` it prints 1"
created: 2026-01-01
---
# Tests fail only through a pipe = the shell returns the exit code of the last command

## Context
A build script ran the test command through `tail` to keep the log short.

## What happened
The tests failed, but the script went on and reported success.

## Root cause
In a pipe, bash returns the exit code of the last command by default. `tail` succeeded, so the failure was lost.

## Fix
Put `set -o pipefail` at the top of the script, or save the exit code before shortening the log.

## Rule
Use `set -o pipefail` in every bash script that pipes a check into another command.

## Applies when
A bash script or CI step pipes tests, linters or builds into tail, grep or tee.
