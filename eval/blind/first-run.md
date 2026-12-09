## Blind test: first run, before any change

| Measure | Result |
|---|---|
| Planted AI changes caught | **27 of 38** |
| Severity as the key expects | 25 of 38 |
| Routed to the right people | 24 of 38 |
| Harmless changes | 14 |
| Raised on harmless changes by mistake | **7** |
| Low-priority wording reads on harmless changes (by design) | 1 |

**Missed:**

- V-01 2027-02-08 AIW-01
- V-01 2027-08-30 AIW-06
- V-02 2027-03-08 AIW-01
- V-03 2027-05-10 AIW-01
- V-03 2027-05-10 AIW-07
- V-05 2027-05-10 AIW-07
- V-07 2027-03-22 AIW-01
- V-07 2027-06-30 AIW-06
- V-10 2027-03-01 AIW-01
- V-10 2027-03-01 AIW-07
- V-10 2027-05-17 AIW-01

**Wrong severity:**

- V-02 2027-04-12 AIW-08: expected medium, got high
- V-04 2027-09-20 AIW-09: expected medium, got low

**Wrong routing:**

- V-02 2027-04-12 AIW-08: expected ('dir-finance-ops', []), got ('dir-finance-ops', ['procurement'])
- V-04 2027-09-20 AIW-09: expected ('dir-sales-ops', ['privacy']), got ('dir-sales-ops', [])
- V-08 2027-09-29 AIW-06: expected ('vp-people', []), got ('vp-people', ['tprm'])

**Raised by mistake:**

- V-06 2027-06-21 AIW-05 high (Ireland)
- V-04 2027-07-19 AIW-05 high (USA)
- V-04 2027-03-15 AIW-09 medium (AI wording)
- V-10 2027-07-26 AIW-09 low (AI wording)
- V-05 2027-08-09 AIW-09 low (AI wording)
- V-03 2027-08-16 AIW-09 low (AI wording)
- V-02 2027-11-08 AIW-09 low (AI wording)

**Wording reads:**

- V-08 2027-02-01 AIW-09 low (AI wording)

