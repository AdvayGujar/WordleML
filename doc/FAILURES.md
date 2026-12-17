# Failures

## Manim live Wordle scene froze while opening ranking computed (2026-12-17)

- **Tried:** running the 14,855-word opening entropy ranking in a background thread while
  the OpenGL loop rendered continuously, and blocking guess submission until that ranking
  finished.
- **What happened:** the scene was unresponsive, the top-10 panel never appeared, and
  Enter could trigger a second full entropy computation.
- **Why it failed:** continuous rendering starved the worker thread, the input path
  eagerly called `_current_scores()` (starting another ~19 s full matrix), and the input
  handler did not address a window that was not yet focused.
- **What to do instead:** keep the interactive loop event-driven with an idle sleep,
  activate the window before waiting for keys, compute a single guess's expected bits
  directly from `feedback` (~0.02 s), and preload the opening top 10 with the threaded
  block version (`wordle_manim_logic._parallel_entropy_scores`, ~5 s) without blocking
  gameplay on it.
