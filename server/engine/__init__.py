"""Settlement engine + game bible (Week 2).

Design contract (from docs/框架定稿):
- Pure, deterministic functions only. No AI, no randomness inside settle();
  event-card draws happen OUTSIDE and are passed in.
- All coefficients come from the game bible (config table), never hard-coded.

    settle(state, allocation, event, bible) -> new_state, report
"""
