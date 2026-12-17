# Risk Management

The system never trades; the human executes. Controls are noise and quality filters:

- `HOLD` is an explicit state and is never delivered.
- Confidence threshold (gatekeeper): TODO (e.g. 75).
- Duplicate suppression: no repeat alert for the same setup within a window (window: TODO).
- Position sizing, stops and take-profit are decided by the human. Consider including suggested levels in alerts (key_levels already provided).
- Malformed or out-of-schema agent output is dropped and logged.
