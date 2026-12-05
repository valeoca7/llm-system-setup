# Project instructions

## Shared files

- Keep permanent lab files and knowledge records under `shared/`. Use `shared/data/` for canonical knowledge, reusable lab inputs, and retained results. Use `shared/storage/` for persistent application state.
- When a lab expects a shared file inside its own directory, add a relative symlink at the path the lab expects. Edit the canonical file in `shared/`.
- Keep private application state out of Git. Generated indexes, logs, and virtual environments can stay in their lab directories.
