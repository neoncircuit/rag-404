# Notes — p5-web-documents

- Screenshots (temporary folder, not kept in git): `/tmp/claude-1000/-home-jamestjy-personal-projects-rag-404/c751885a-1633-48a9-8352-7d69a558bb10/scratchpad/webdocs/`, files `night-dark-*.png` and `case-light-*.png` with every file state, `real-answer.png` from the real run.
- Buttons that switch themselves off use `aria-disabled`, because a disabled button loses the keyboard focus.
- The browser tests run with one worker: the fake server has one store and does one job at a time, like the real one.
- Browsers replace half characters in file names by themselves, so `invalid_name` should not happen with a chosen file. The check stays as a safeguard.
