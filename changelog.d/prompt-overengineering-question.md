### Changed

- The prompts that propose a plan's steps, write its body, author a step's detail, audit the plan, and implement a step now ask "Are we overengineering this?" before the model finalizes its output. The question sits inside each prompt's existing smallest-proof guidance and adds no response field, section, or document.
