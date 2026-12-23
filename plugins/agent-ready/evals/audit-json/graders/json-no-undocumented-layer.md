---
type: regex
match: contains
---
^(?![\s\S]*(?:"layer":\s*"(?!(?:tests|types|coverage|unit_integration_split|mutation|api_fuzzing|contract|smoke|sast|dependency_scan|secret_scan|schema_lint|accessibility|performance|dast|observability|intent|flow_metrics|dev_env|context|agent_config|codegen)")[^"]*"))[\s\S]*```json[ \t]*\n
