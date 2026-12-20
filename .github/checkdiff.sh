#!/bin/sh
set -e

if ! git diff --quiet HEAD --; then
    echo 'Uncommitted changes detected:'
    git diff HEAD --
    exit 1
fi
