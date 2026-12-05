# llm-system-setup
Local LLM setup and implementation scripts

## Description

Research project for building LLM architecture for development and operations assistant system.  

## Shared data and storage

Keep canonical knowledge, reusable lab inputs, and retained benchmark records in `shared/data/`. Keep persistent application state in `shared/storage/`. When a lab expects one of these files at a path inside its directory, use a relative symlink to the shared copy.

Generated indexes, logs, and environments are local runtime files. Lab 03’s private memory lives in `shared/storage/user_memory.json` and is ignored by Git.

## Author

Val
