---
title: "Scores that climb a little every round = the reviewer knows the last score"
status: approved
approved: 2026-01-01
approved_by: "Example"
kind: lesson
project: shared
tags: [review, ai]
confidence: rule-of-thumb
evidence: ""
created: 2026-01-01
---
# Scores that climb a little every round = the reviewer knows the last score

## Context
An AI reviewer scored several versions of the same design, one after another.

## What happened
Each round scored slightly higher, although the design had barely changed.

## Root cause
Every request named the previous score and listed what had been fixed, which invites a higher number.

## Fix
Start a fresh review with neutral file names, no earlier score and no list of changes.

## Rule
Never tell a reviewer the previous score or what was changed before they have judged the new version.

## Applies when
You ask a person or an AI to score repeated versions of the same work.
