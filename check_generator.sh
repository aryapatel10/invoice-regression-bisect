#!/bin/bash
# The data generator lives in environment/ (to build the image) and tests/ (so the verifier
# can rebuild pristine ground truth). The two copies must stay identical.
for env in environment/gen_*.py; do
  cmp -s "$env" "tests/${env#environment/}" || { echo "out of sync: $env"; exit 1; }
done
echo "generator copies in sync"
