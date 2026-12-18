#!/usr/bin/bash

if command -v helm version >/dev/null 2>&1; then
    helm upgrade --install webapp ./helm/webapp --namespace a2pt9j --create-namespace
else
    echo "Error: Helm is not installed"
fi
