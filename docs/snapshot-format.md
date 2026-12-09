# What a capture looks like

One file per vendor per capture: `snapshots/<vendor-id>/<YYYY-MM-DD>.yaml`, named for the day it was captured.
A capture records what the vendor publishes about itself: its subprocessor list, its AI features, its terms,
its assurance report, and the text of those pages. Every field is required. A missing field, a wrong type or an
unknown value is refused, never treated as safe.

```yaml
vendor: V-01                     # must match the folder name and the register
captured: 2026-11-16             # must match the file name
source: Fictional trust page and subprocessor list, captured weekly   # optional, free text
subprocessors:                   # everyone the vendor says processes your data on its behalf
  - name: Tessellate AI
    purpose: Speech-to-text and summarization
    location: United States
    effective: 2026-12-31        # the day it starts processing data
ai_features:                     # every AI feature the vendor offers
  - name: Call summaries
    default: 'off'               # 'on' or 'off', in quotes (YAML reads a bare on/off as true/false)
    customer_content: true       # does it use your content?
    model_provider: in-house     # 'in-house' or the provider's name
terms:
  ai_training: never             # never | opt_in | opt_out | always (training on customer data)
  retention_days: 60
  locations: [Canada]            # where customer data may be processed
assurance:
  soc2_period_end: 2026-08-31    # end of the period the latest SOC 2 Type II report covers
  soc2_opinion: unqualified      # unqualified | qualified
  carved_out: [Northwind Cloud]  # subservice organizations the report leaves out
text:                            # the vendor's own words, by page; any page names
  terms: We do not use customer data to train AI models. We retain customer content for 60 days.
  ai_faq: Administrators choose which AI features are switched on.
```

The vendor register (`vendors/register.yaml`) records each vendor's tier, the data it holds, its business and
technical owners (roles from `owners.yaml`), and its contract: notice period for new subprocessors, right to object,
what it says about AI training on your data (`prohibited`, `opt_in_only` or `allowed`), maximum retention,
allowed locations and renewal date.

In production a capture would come from the vendor's trust center, subprocessor page or change notices (many
vendors publish RSS feeds or email notices), or from a third-party risk platform. Here every capture is fictional.
