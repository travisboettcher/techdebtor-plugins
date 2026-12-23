---
type: regex
match: contains
---
^(?![\s\S]*(?:"stage":(?!\s*[0-3]\b)|"localisation":\s*"(?!(?:high|mid|low|n/a)")))(?=[\s\S]*"stages":\s*\[)(?=[\s\S]*"localisation":)[\s\S]*```json[ \t]*\n
