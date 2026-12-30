# Sign-off checklist

- [ ] Every value is logged with its date and age.
- [ ] A point dated after the decision date raises.
- [ ] `STALE`, `SHORT_HISTORY` and `NO_DATA` are handled as unknown, never as zero.
- [ ] Missing days are reported, not filled.
- [ ] The latest point is left out of its own baseline.
- [ ] No ratio is used on its own to place an order.
- [ ] Error messages and logs contain no API key.
